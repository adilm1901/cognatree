import json
import logging
from typing import Dict, Any, List
from dcv.database import db_conn
from dcv.phonetics import parse_ipa_sequence

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

EDGE_MAPPING = {
    "inh": "VERTICAL_EDGE",
    "bor": "LATERAL_EDGE",
    "der": "MORPHOLOGICAL_EDGE",
    "cog": "PARITY_LINK"
}

def generate_uid(lang_code: str, word: str) -> str:
    """Creates a deterministic Unique ID for the graph node."""
    return f"{lang_code}::{word}"

def extract_node_and_edges(entry: Dict[str, Any]) -> tuple[Dict, List[Dict]]:
    """
    Parses a Kaikki JSON object. 
    Returns a tuple containing the target node data and a list of its deterministic edges.
    Applies sequential chaining logic to `inh` templates to form diachronic trees.
    """
    target_word = entry.get("word")
    target_lang = entry.get("lang_code")
    if not target_word or not target_lang:
        return None, []
    
    target_uid = generate_uid(target_lang, target_word)
    
    # Extract Phonetics and map to FeVeT features
    sounds = entry.get("sounds", [])
    ipa = next((s.get("ipa") for s in sounds if "ipa" in s), None)
    feature_vectors = parse_ipa_sequence(ipa) if ipa else []
    
    target_node = {
        "uid": target_uid,
        "word": target_word,
        "lang_code": target_lang,
        "ipa": ipa,
        "ipa_features": json.dumps(feature_vectors)
    }
    
    edges = []
    templates = entry.get("etymology_templates", [])
    
    # Track the active descendant specifically for VERTICAL chaining (Tree Model)
    active_descendant_uid = target_uid
    
    for idx, tpl in enumerate(templates):
        tpl_name = tpl.get("name")
        args = tpl.get("args", {})
        
        edge_type = EDGE_MAPPING.get(tpl_name)
        if not edge_type:
            continue
            
        # Handle the Wiktionary template argument structure
        if tpl_name == "cog":
            source_lang = args.get("1")
            source_word = args.get("2")
        else:
            source_lang = args.get("2")
            source_word = args.get("3")
            
        # If Wiktionary uses a hyphen, it means the spelling is identical to the target
        if source_word == "-":
            source_word = target_word
            
        # Drop if the word is missing or uses other invalid placeholders
        if not source_lang or not source_word or source_word in ["", "?", "*"]:
            continue
            
        source_uid = generate_uid(source_lang, source_word)
        
        # ==========================================
        # THE SEQUENTIAL CHAINING LOGIC
        # ==========================================
        if tpl_name == "inh":
            # Link this ancestor to the ACTIVE descendant in the chain
            current_target_uid = active_descendant_uid
            
            # Update the active descendant for the NEXT 'inh' template in the array
            # This turns the flat array into a chronological sequence
            active_descendant_uid = source_uid
        else:
            # Borrowings, derivations, and cognates link directly to the main dictionary word
            current_target_uid = target_uid
            
        edges.append({
            "source_uid": source_uid,
            "source_word": source_word,
            "source_lang": source_lang,
            "target_uid": current_target_uid, # Uses the dynamic target based on edge type
            "edge_type": edge_type,
            "template_json": json.dumps(tpl),
            "audit_index": idx
        })
        
    return target_node, edges

def process_batch(tx, nodes: List[Dict], edges: List[Dict]):
    """Executes a bulk Cypher transaction to merge nodes and edges into Neo4j."""
    # 1. Bulk Merge Target Nodes
    tx.run("""
        UNWIND $nodes AS n
        MERGE (node:WordNode {uid: n.uid})
        ON CREATE SET node.word = n.word, node.lang_code = n.lang_code, 
                      node.ipa = n.ipa, node.ipa_features = n.ipa_features
        ON MATCH SET node.ipa = coalesce(node.ipa, n.ipa),
                     node.ipa_features = coalesce(node.ipa_features, n.ipa_features)
    """, nodes=nodes)

    # 2. Bulk Merge Source Nodes
    tx.run("""
        UNWIND $edges AS e
        MERGE (node:WordNode {uid: e.source_uid})
        ON CREATE SET node.word = e.source_word, node.lang_code = e.source_lang
    """, edges=edges)

    # 3. Bulk Merge Edges
    for edge_type in EDGE_MAPPING.values():
        specific_edges = [e for e in edges if e["edge_type"] == edge_type]
        if specific_edges:
            query = f"""
                UNWIND $edges AS e
                MATCH (src:WordNode {{uid: e.source_uid}})
                MATCH (tgt:WordNode {{uid: e.target_uid}})
                MERGE (src)-[r:{edge_type}]->(tgt)
                ON CREATE SET r.template_json = e.template_json, r.audit_index = e.audit_index
            """
            tx.run(query, edges=specific_edges)

def ingest_jsonl(filepath: str, batch_size: int = 2000):
    """Reads a Kaikki JSONL file line-by-line and ingests it into Neo4j in batches."""
    db_conn.initialize_schema()
    logger.info(f"Starting batched ingestion for {filepath}...")
    
    nodes_batch = []
    edges_batch = []
    processed_lines = 0
    
    with open(filepath, 'r', encoding='utf-8') as f:
        for line in f:
            if not line.strip():
                continue
                
            entry = json.loads(line)
            target_node, node_edges = extract_node_and_edges(entry)
            
            if target_node:
                nodes_batch.append(target_node)
                edges_batch.extend(node_edges)
            
            processed_lines += 1
            
            if processed_lines % batch_size == 0:
                db_conn.execute_transaction(process_batch, nodes_batch, edges_batch)
                logger.info(f"Processed {processed_lines} lines...")
                nodes_batch.clear()
                edges_batch.clear()
        
        if nodes_batch:
            db_conn.execute_transaction(process_batch, nodes_batch, edges_batch)
            logger.info(f"Finished parsing. Total lines processed: {processed_lines}")
import os
import glob
import json
import logging
import hashlib
from typing import Dict, Any, List, Tuple

logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
logger = logging.getLogger(__name__)

EDGE_MAPPING = {
    "inh": "VERTICAL_EDGE",
    "bor": "LATERAL_EDGE",
    "der": "MORPHOLOGICAL_EDGE",
    "cog": "PARITY_LINK"
}

def process_kaikki_entry(entry: Dict[str, Any]) -> Tuple[List[Dict], List[Dict]]:
    target_word = entry.get("word")
    target_lang = entry.get("lang_code")
    pos = entry.get("pos", "")
    
    # Base filter: Drop proper nouns and invalid data
    if not target_word or not target_lang or pos in ["name", "proper_noun", "character", "symbol", "numeral"]:
        return [], []
        
    templates = entry.get("etymology_templates", [])
    
    # Create a hash of the etymology history
    if templates:
        templates_str = json.dumps(templates, sort_keys=True)
        ety_hash = hashlib.md5(templates_str.encode()).hexdigest()[:6] # 6-character hash
    else:
        ety_hash = "isolated"
        
    target_uid = f"{target_lang}::{target_word}::{ety_hash}"
    
    target_nodes = []
    edges = []
    
    definition = entry.get("senses", [{}])[0].get("glosses", [""])[0] if entry.get("senses") else ""
    ipa = next((s.get("ipa") for s in entry.get("sounds", []) if "ipa" in s), None)

    # 1. Create the unique etymology node
    target_nodes.append({
        "uid": target_uid,
        "word": target_word,
        "lang_code": target_lang,
        "ipa": ipa,
        "pos": pos,
        "definition": definition
    })
    
    # 2. Process historical templates directly from this node
    active_descendant_uid = target_uid 
    
    for idx, tpl in enumerate(templates):
        tpl_name = tpl.get("name")
        args = tpl.get("args", {})
        edge_type = EDGE_MAPPING.get(tpl_name)
        if not edge_type: continue
            
        source_lang = args.get("1") if tpl_name == "cog" else args.get("2")
        source_word = args.get("2") if tpl_name == "cog" else args.get("3")
            
        if source_word == "-": source_word = target_word
        if not source_lang or not source_word or source_word in ["", "?", "*"]: continue
            
        source_uid = f"{source_lang}::{source_word}"
        
        if tpl_name in ["inh", "der"]:
            current_target_uid = active_descendant_uid
            active_descendant_uid = source_uid
        else:
            current_target_uid = target_uid
            
        edges.append({
            "source_uid": source_uid,
            "source_word": source_word,
            "source_lang": source_lang,
            "target_uid": current_target_uid,
            "edge_type": edge_type,
            "template_json": json.dumps(tpl),
            "audit_index": idx
        })

    if not edges:
        return [], []

    return target_nodes, edges

def process_all_files(raw_dir: str, processed_dir: str):
    os.makedirs(processed_dir, exist_ok=True)
    kaikki_files = glob.glob(os.path.join(raw_dir, "kaikki.org-dictionary-*.jsonl"))
    
    if not kaikki_files:
        logger.error(f"No files found in {raw_dir}")
        return

    for filepath in kaikki_files:
        basename = os.path.basename(filepath)
        lang_name = basename.replace("kaikki.org-dictionary-", "").replace(".jsonl", "")
        output_filepath = os.path.join(processed_dir, f"processed_{lang_name}.jsonl")
        
        total_nodes = 0
        
        with open(filepath, 'r', encoding='utf-8') as infile, \
             open(output_filepath, 'w', encoding='utf-8') as outfile:
             
            for line in infile:
                if not line.strip(): continue
                entry = json.loads(line)
                
                nodes, edges = process_kaikki_entry(entry)
                
                if nodes and edges:
                    staged_payload = {
                        "nodes": nodes,
                        "edges": edges
                    }
                    outfile.write(json.dumps(staged_payload) + "\n")
                    total_nodes += len(nodes)
                    
        logger.info(f"Completed {lang_name} | Valid Senses Extracted: {total_nodes}")

if __name__ == "__main__":
    RAW_DIR = "data/raw"
    PROCESSED_DIR = "data/processed"
    process_all_files(RAW_DIR, PROCESSED_DIR)
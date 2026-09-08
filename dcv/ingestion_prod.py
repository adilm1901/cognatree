import os
import glob
import json
import logging
from neo4j import GraphDatabase
from dotenv import load_dotenv
from dcv.phonetics import ipa_sequence_to_json

load_dotenv()

logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
logger = logging.getLogger(__name__)

NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "cognatree123")
PROCESSED_DIR = "data/processed_prod"
BATCH_SIZE = 5000

class GraphIngester:
    def __init__(self, uri, user, password):
        self.driver = GraphDatabase.driver(uri, auth=(user, password))

    def close(self):
        self.driver.close()

    def process_batch(self, nodes_batch, edges_batch):
        with self.driver.session() as session:
            # 1. Bulk merge nodes
            if nodes_batch:
                session.run("""
                    UNWIND $nodes AS n
                    MERGE (node:WordNode {uid: n.uid})
                    ON CREATE SET 
                        node.word = n.word, 
                        node.lang_code = n.lang_code, 
                        node.ipa = n.ipa,
                        node.ipa_features = n.ipa_features,
                        node.pos_list = [n.pos],
                        node.def_list = [n.definition]
                    ON MATCH SET 
                        node.pos_list = CASE WHEN NOT n.pos IN node.pos_list THEN node.pos_list + n.pos ELSE node.pos_list END,
                        node.def_list = CASE WHEN NOT n.definition IN node.def_list THEN node.def_list + n.definition ELSE node.def_list END
                """, nodes=nodes_batch)

            # 2. Bulk merge edges
            if edges_batch:
                session.run("""
                    UNWIND $edges AS e
                    MERGE (source:WordNode {uid: e.source_uid})
                    ON CREATE SET source.word = e.source_word, source.lang_code = e.source_lang
                    
                    MERGE (target:WordNode {uid: e.target_uid})
                    
                    WITH source, target, e
                    CALL apoc.create.relationship(source, e.edge_type, {
                        template_json: e.template_json,
                        audit_index: e.audit_index
                    }, target) YIELD rel
                    RETURN count(rel)
                """, edges=edges_batch)

def run_bulk_ingestion():
    files = glob.glob(os.path.join(PROCESSED_DIR, "processed_*.jsonl"))
    if not files:
        logger.error(f"No processed files found in {PROCESSED_DIR}")
        return

    ingester = GraphIngester(NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD)
    logger.info(f"Connected to {NEO4J_URI}. Starting ingestion into AuraDB...")

    total_nodes_inserted = 0
    total_edges_inserted = 0

    try:
        for filepath in files:
            logger.info(f"Ingesting: {os.path.basename(filepath)}")

            nodes_batch = []
            edges_batch = []

            with open(filepath, 'r', encoding='utf-8') as f:
                for line in f:
                    if not line.strip():
                        continue

                    data = json.loads(line)

                    # Enrich nodes with ipa_features before batching
                    nodes = data.get("nodes", [])
                    for node in nodes:
                        ipa = node.get("ipa")
                        node["ipa_features"] = ipa_sequence_to_json(ipa) if ipa else None

                    nodes_batch.extend(nodes)
                    edges_batch.extend(data.get("edges", []))

                    if len(nodes_batch) >= BATCH_SIZE or len(edges_batch) >= BATCH_SIZE:
                        ingester.process_batch(nodes_batch, edges_batch)
                        total_nodes_inserted += len(nodes_batch)
                        total_edges_inserted += len(edges_batch)
                        nodes_batch = []
                        edges_batch = []

            if nodes_batch or edges_batch:
                ingester.process_batch(nodes_batch, edges_batch)
                total_nodes_inserted += len(nodes_batch)
                total_edges_inserted += len(edges_batch)

            logger.info(f"Finished {os.path.basename(filepath)}.")

    except Exception as e:
        logger.error(f"Ingestion failed: {e}")
    finally:
        ingester.close()
        logger.info("========== INGESTION COMPLETE ==========")
        logger.info(f"Total Nodes Processed: {total_nodes_inserted}")
        logger.info(f"Total Edges Processed: {total_edges_inserted}")

if __name__ == "__main__":
    run_bulk_ingestion()
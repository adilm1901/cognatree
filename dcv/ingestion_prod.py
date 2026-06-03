import os
import glob
import json
import logging
from typing import Dict, Any, List
from dotenv import load_dotenv
from neo4j import GraphDatabase

# Load the credentials from your local .env file
load_dotenv()

logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
logger = logging.getLogger(__name__)

# AuraDB connection configuration settings
NEO4J_URI = os.getenv("NEO4J_URI")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD")
# Fallback username mapping to handle either default configurations seamlessly
NEO4J_USER = os.getenv("NEO4J_USER") or os.getenv("NEO4J_USERNAME") or "neo4j"

BATCH_SIZE = 2000  # Streamlined transactional chunking limits for high-latency connections

class AuraDBIngester:
    def __init__(self):
        if not NEO4J_URI or not NEO4J_PASSWORD:
            raise ValueError("Missing cloud credentials! Verify NEO4J_URI and NEO4J_PASSWORD are set in your .env file.")
        
        logger.info(f"Establishing encrypted handshakes with remote instance: {NEO4J_URI}...")
        self.driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))

    def close(self):
        self.driver.close()

    def initialize_constraints(self):
        """Enforces schema uniqueness constraints before cloud payload execution."""
        query = "CREATE CONSTRAINT word_node_uid IF NOT EXISTS FOR (n:WordNode) REQUIRE n.uid IS UNIQUE;"
        with self.driver.session() as session:
            session.run(query)
        logger.info("Cloud uniqueness indexes verified successfully.")

    def execute_batch_nodes(self, session, batch: List[Dict[str, Any]]):
        """Merges sense nodes matching properties exactly from cleaner_prod.py."""
        query = """
        UNWIND $batch AS rows
        MERGE (n:WordNode {uid: rows.uid})
        ON CREATE SET n.word = rows.word,
                      n.lang_code = rows.lang_code,
                      n.ipa = rows.ipa,
                      n.pos = rows.pos,
                      n.definition = rows.definition
        ON MATCH SET  n.ipa = coalesce(n.ipa, rows.ipa),
                      n.definition = coalesce(n.definition, rows.definition),
                      n.pos = coalesce(n.pos, rows.pos)
        """
        session.run(query, batch=batch)

    def execute_batch_edges(self, session, batch: List[Dict[str, Any]], edge_type: str):
        """Maps structural paths safely between fully materialized text elements."""
        # Provision skeleton nodes on-the-fly for any unindexed ancestor records
        nodes_query = """
        UNWIND $batch AS rows
        MERGE (src:WordNode {uid: rows.source_uid})
        ON CREATE SET src.word = rows.source_word, src.lang_code = rows.source_lang
        MERGE (tgt:WordNode {uid: rows.target_uid})
        """
        session.run(nodes_query, batch=batch)

        # Wire directed semantic routes
        edge_query = f"""
        UNWIND $batch AS rows
        MATCH (src:WordNode {{uid: rows.source_uid}})
        MATCH (tgt:WordNode {{uid: rows.target_uid}})
        MERGE (src)-[r:{edge_type}]->(tgt)
        ON CREATE SET r.template_json = rows.template_json, r.audit_index = rows.audit_index
        """
        session.run(edge_query, batch=batch)

    def ingest_production_directory(self, processed_dir: str):
        """Iterates through and flushes localized JSONL buffers to AuraDB over the web."""
        self.initialize_constraints()
        
        search_pattern = os.path.join(processed_dir, "processed_*.jsonl")
        production_files = glob.glob(search_pattern)
        
        if not production_files:
            logger.error(f"No processed files discovered inside directory path: {processed_dir}")
            return

        logger.info(f"Discovered {len(production_files)} compiled data subsets. Directing cloud transaction pipelines...")

        with self.driver.session() as session:
            for filepath in production_files:
                logger.info(f"Streaming data records from: {os.path.basename(filepath)}")
                
                node_batch = []
                edge_batches = {
                    "VERTICAL_EDGE": [],
                    "LATERAL_EDGE": []
                }

                with open(filepath, 'r', encoding='utf-8') as f:
                    for line in f:
                        if not line.strip():
                            continue
                        
                        payload = json.loads(line)
                        node_batch.extend(payload.get("nodes", []))
                        
                        for edge in payload.get("edges", []):
                            e_type = edge.get("edge_type")
                            if e_type in edge_batches:
                                edge_batches[e_type].append(edge)

                        # Check batch limits for entities
                        if len(node_batch) >= BATCH_SIZE:
                            session.execute_write(self.execute_batch_nodes, node_batch)
                            node_batch = []

                        # Check batch limits for active link relationships
                        for e_type, e_list in edge_batches.items():
                            if len(e_list) >= BATCH_SIZE:
                                session.execute_write(self.execute_batch_edges, e_list, e_type)
                                edge_batches[e_type] = []

                # Clean up residual remainders for the active file
                if node_batch:
                    session.execute_write(self.execute_batch_nodes, node_batch)
                for e_type, e_list in edge_batches.items():
                    if e_list:
                        session.execute_write(self.execute_batch_edges, e_list, e_type)

                logger.info(f"Database sync complete for: {os.path.basename(filepath)}")

if __name__ == "__main__":
    PROD_DIR = "data/processed_prod"
    try:
        ingester = AuraDBIngester()
        ingester.ingest_production_directory(PROD_DIR)
        ingester.close()
        logger.info("========== CLOUD INGESTION COMPLETE: COGNATREE IS ONLINE ==========")
    except Exception as error:
        logger.error(f"Cloud Ingestion critical error: {error}")
        
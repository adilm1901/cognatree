import pytest
import json
from dcv.ingestion import ingest_jsonl
from dcv.database import db_conn

def test_mock_kaikki_ingestion():
    """
    Integration test: Verifies that parsing the mock Kaikki file 
    creates the correct nodes and relationship types in Neo4j.
    """
    # 1. Clean the database before testing
    db_conn.query("MATCH (n) DETACH DELETE n")
    
    # 2. Run Ingestion
    ingest_jsonl("data/raw/mock_kaikki.jsonl")
    
    # 3. Verify Nodes
    nodes = db_conn.query("MATCH (n:WordNode) RETURN count(n) as count")
    assert nodes[0]["count"] >= 4, "Should create nodes for en::sun, enm::sonne, ang::sunne, and nl::zon"
    
    # 4. Verify Edge Audits
    edges = db_conn.query("""
        MATCH (src)-[r:VERTICAL_EDGE]->(tgt {uid: 'en::sun'}) 
        RETURN src.uid as source, r.template_json as audit
    """)
    assert len(edges) > 0, "Missing VERTICAL_EDGE for inherited word"
    
    # Check that the raw JSON template is stored in the edge for auditability
    assert "inh" in edges[0]["audit"]

    print("\n✅ Ingestion Test Passed: Graph built successfully.")

# Add this beneath your existing test_mock_kaikki_ingestion function
def test_ingestion_stores_phonetic_features():
    """
    Verifies that the ingestion pipeline successfully parses IPA strings 
    and stores the FeVeT articulatory vectors on the Neo4j node.
    """
    # 1. Clean and Re-ingest
    db_conn.query("MATCH (n) DETACH DELETE n")
    ingest_jsonl("data/raw/mock_kaikki.jsonl")
    
    # 2. Query the specific node for the word "sun"
    result = db_conn.query("MATCH (n:WordNode {uid: 'en::sun'}) RETURN n.ipa AS ipa, n.ipa_features AS features")
    
    assert len(result) == 1, "Node en::sun not found"
    
    node_data = result[0]
    assert node_data["ipa"] == "/sʌn/"
    
    # 3. Verify the physiological vectors were saved as JSON
    features = json.loads(node_data["features"])
    
    # FIX: It should be exactly 3 because we strip the '/' slashes!
    assert len(features) == 3, "Expected 3 vectors for s, ʌ, n"
    
    # The first character is 's' (at index 0)
    assert features[0]["type"] == "consonant"
    assert features[0]["manner"] == "fricative"
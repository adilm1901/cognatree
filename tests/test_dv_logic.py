import pytest
from dcv.database import db_conn
# We will write this service in Micro-Task 3
from dcv.logic import compare_words

@pytest.fixture(scope="module", autouse=True)
def setup_mock_graph():
    """
    Populates the Neo4j database with a mock diachronic ancestry chain 
    before the tests run, and cleans it up afterward.
    """
    # 1. Clean Slate
    db_conn.query("MATCH (n) DETACH DELETE n")
    
    # 2. Build the Mock Graph (en::sun -> enm::sonne -> ang::sunne)
    # Using the exact EDGE_MAPPING rules from BLOCK_8
    mock_query = """
    MERGE (en:WordNode {uid: 'en::sun', word: 'sun', lang_code: 'en'})
    MERGE (enm:WordNode {uid: 'enm::sonne', word: 'sonne', lang_code: 'enm'})
    MERGE (ang:WordNode {uid: 'ang::sunne', word: 'sunne', lang_code: 'ang'})
    MERGE (nl:WordNode {uid: 'nl::zon', word: 'zon', lang_code: 'nl'})
    
    // Create Vertical Inheritance Edges
    MERGE (enm)-[r1:VERTICAL_EDGE {audit_index: 0, template_json: '{"name": "inh", "args": {"1": "en", "2": "enm", "3": "sonne"}}'}]->(en)
    MERGE (ang)-[r2:VERTICAL_EDGE {audit_index: 0, template_json: '{"name": "inh", "args": {"1": "enm", "2": "ang", "3": "sunne"}}'}]->(enm)
    """
    db_conn.query(mock_query)
    
    yield # Let the tests run
    
    # 3. Teardown
    db_conn.query("MATCH (n) DETACH DELETE n")

def test_compare_words_finds_vertical_ancestor():
    """
    Validates that the DV engine can trace the VERTICAL_EDGE graph up to a shared ancestor,
    and returns the strict API contract required for the frontend.
    """
    # Action
    response = compare_words("en::sun", "enm::sonne")
    
    # Assert Strict API Contract (BLOCK_1)
    assert response["is_cognate"] is True
    assert "common_ancestors" in response
    assert len(response["common_ancestors"]) > 0
    
    # Verify the specific ancestor
    ancestor = response["common_ancestors"][0]
    assert ancestor["uid"] == "enm::sonne"
    
    # Verify Auditability Trail (Crucial for Epistemological Framework BLOCK_5)
    assert "audit_trail" in ancestor, "Response is missing the Wiktionary audit trail"
    assert "template_json" in ancestor["audit_trail"][0], "Audit trail lacks the JSON template payload"

def test_compare_words_no_link():
    """
    Validates that words without a deterministic path return a clean negative response.
    """
    response = compare_words("en::sun", "nl::zon")
    assert response["is_cognate"] is False
    assert len(response["common_ancestors"]) == 0
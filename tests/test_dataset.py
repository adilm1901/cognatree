import pytest
import json
from pci.models.dataset import CognateClusterDataset
from dcv.database import db_conn

@pytest.fixture(scope="module", autouse=True)
def setup_mock_cluster():
    """
    Injects a mock cognate cluster into Neo4j with pre-parsed physiological vectors
    to test the PyTorch Dataset loader.
    """
    db_conn.query("MATCH (n) DETACH DELETE n")
    
    # Mock physiological feature array for /sʌn/
    mock_features = json.dumps([
        {"type": "consonant", "manner": "fricative", "place": "alveolar", "voicing": "voiceless"},
        {"type": "vowel", "height": "open-mid", "backness": "back", "roundedness": "unrounded"},
        {"type": "consonant", "manner": "nasal", "place": "alveolar", "voicing": "voiced"}
    ])
    
    # Create a small Germanic cluster
    query = """
    MERGE (en:WordNode {uid: 'en::sun', word: 'sun', lang_code: 'en', ipa_features: $features})
    MERGE (ang:WordNode {uid: 'ang::sunne', word: 'sunne', lang_code: 'ang', ipa_features: $features})
    MERGE (nl:WordNode {uid: 'nl::zon', word: 'zon', lang_code: 'nl', ipa_features: $features})
    
    MERGE (ang)-[:VERTICAL_EDGE]->(en)
    MERGE (en)-[:PARITY_LINK]->(nl)
    """
    db_conn.query(query, {"features": mock_features})
    
    yield
    
    db_conn.query("MATCH (n) DETACH DELETE n")


def test_dataset_initialization_and_length():
    """
    Validates that the Dataset successfully queries Neo4j and groups connected
    nodes into discrete training clusters.
    """
    dataset = CognateClusterDataset()
    
    # We expect 1 cluster containing our 3 connected Germanic words
    assert len(dataset) == 1, f"Expected 1 cluster, found {len(dataset)}"


def test_dataset_item_retrieval():
    """
    Validates that retrieving an item from the Dataset returns the properly 
    formatted physiological feature arrays required by the FeVeT Encoder.
    """
    dataset = CognateClusterDataset()
    cluster_features = dataset[0]
    
    # The cluster should contain the feature arrays for the 3 words
    assert len(cluster_features) == 3
    
    # Check the first word's first phoneme (should be the 's' fricative)
    first_word_features = cluster_features[0]
    assert first_word_features[0]["manner"] == "fricative"
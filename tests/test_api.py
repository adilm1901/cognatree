from fastapi.testclient import TestClient
from unittest.mock import patch
# Assuming your FastAPI instance is imported as 'app'
# from main import app 

# client = TestClient(app)

@patch('dcv.queries.get_lowest_common_ancestor')
def test_compare_endpoint_returns_standardized_graph_json(mock_lca):
    """
    TDD: Verifies the /api/compare endpoint transforms the raw Cypher edges 
    into a standardized JSON graph structure (nodes and links) for React.
    """
    # Mock the database returning a single shared edge
    mock_lca.return_value = [{
        "source_id": "ine-pro::*bher-", "source_word": "*bher-", "source_lang": "ine-pro",
        "target_id": "ang::beran", "target_word": "beran", "target_lang": "ang",
        "edge_type": "VERTICAL_EDGE", "template_json": "{}"
    }]
    
    response = client.get("/api/compare/en/bear/ang/beran")
    
    assert response.status_code == 200
    data = response.json()
    assert "nodes" in data and "links" in data
    assert len(data["nodes"]) == 2  # The source and the target
    assert len(data["links"]) == 1
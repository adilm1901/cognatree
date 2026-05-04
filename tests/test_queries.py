import pytest
from unittest.mock import MagicMock

def test_lca_query_returns_merged_paths():
    """
    TDD: Verifies the Lowest Common Ancestor query returns an array of edges 
    representing both legs of the diachronic chain.
    """
    # 1. Mock the Neo4j Transaction
    mock_tx = MagicMock()
    mock_tx.run.return_value = [
        {"source_id": "gem-pro::*brothar", "target_id": "ang::brothor", "edge_type": "VERTICAL_EDGE"},
        {"source_id": "la::frater", "target_id": "fro::frere", "edge_type": "VERTICAL_EDGE"}
    ]
    
    # 2. Execute the function (to be implemented)
    from dcv.queries import get_lowest_common_ancestor
    result = get_lowest_common_ancestor(mock_tx, "en::brother", "fr::frere")
    
    # 3. Assertions
    assert len(result) == 2
    assert result[0]["source_id"] == "gem-pro::*brothar"
    assert result[1]["edge_type"] == "VERTICAL_EDGE"
    mock_tx.run.assert_called_once()
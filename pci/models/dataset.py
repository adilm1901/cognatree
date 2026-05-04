import json
import logging
from typing import List, Dict, Any
from torch.utils.data import Dataset
from dcv.database import db_conn

logger = logging.getLogger(__name__)

class CognateClusterDataset(Dataset):
    """
    PyTorch Dataset for loading Multiple Sequence Alignments (MSA) from Neo4j.
    Extracts distinct Connected Components to feed into the Cognate Transformer.
    """
    def __init__(self):
        super().__init__()
        self.clusters = self._build_clusters_from_graph()
        
    def _build_clusters_from_graph(self) -> List[List[List[Dict[str, Any]]]]:
        """
        Queries Neo4j for all cognate edges and uses a traversal algorithm 
        to isolate distinct etymological families.
        """
        # Query all bidirectional edges to map the network topology
        query = """
        MATCH (n:WordNode)-[:VERTICAL_EDGE|LATERAL_EDGE|PARITY_LINK]-(m:WordNode)
        RETURN n.uid AS n_uid, n.ipa_features AS n_feat,
               m.uid AS m_uid, m.ipa_features AS m_feat
        """
        records = db_conn.query(query)
        
        adj_list = {}
        node_features = {}
        
        # 1. Build Adjacency List and Feature Map
        for rec in records:
            u, v = rec["n_uid"], rec["m_uid"]
            u_feat, v_feat = rec["n_feat"], rec["m_feat"]
            
            if u not in adj_list:
                adj_list[u] = []
                node_features[u] = u_feat
            if v not in adj_list:
                adj_list[v] = []
                node_features[v] = v_feat
                
            adj_list[u].append(v)
            adj_list[v].append(u)
            
        extracted_clusters = []
        visited = set()
        
        # 2. Extract Connected Components (True Diachronic Families)
        for node in adj_list:
            if node not in visited:
                component_features = []
                stack = [node]
                
                # Depth-First Search to gather the entire cluster
                while stack:
                    curr = stack.pop()
                    if curr not in visited:
                        visited.add(curr)
                        
                        feat_str = node_features.get(curr)
                        if feat_str:
                            try:
                                component_features.append(json.loads(feat_str))
                            except Exception as e:
                                logger.warning(f"Failed to parse JSON for {curr}: {e}")
                                
                        # Queue up relatives
                        for neighbor in adj_list.get(curr, []):
                            if neighbor not in visited:
                                stack.append(neighbor)
                                
                # Only add if it forms a valid MSA cluster (>1 word)
                if len(component_features) > 1:
                    extracted_clusters.append(component_features)
                    
        return extracted_clusters

    def __len__(self) -> int:
        return len(self.clusters)

    def __getitem__(self, idx: int) -> List[List[Dict[str, Any]]]:
        """Returns a single distinct cluster formatted for the FeVeTEncoder."""
        return self.clusters[idx]
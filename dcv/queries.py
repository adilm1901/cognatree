from typing import List, Dict, Any

def get_lowest_common_ancestor(tx, uid1: str, uid2: str) -> List[Dict[str, Any]]:
    """
    Executes a Cypher query to find the Lowest Common Ancestor (LCA) of two diachronic chains.
    
    Etymological Rationale:
    By tracing VERTICAL_EDGE and MORPHOLOGICAL_EDGE paths upwards from two separate
    words simultaneously, the query finds the first node where the histories intersect
    (e.g., a shared Proto-Indo-European root). It sorts by the combined path length 
    to guarantee it returns the most recent common ancestor, not a deeper, older one.
    """
    query = """
    // 1. Traverse ascending paths from both origin nodes
    MATCH path1 = (w1:WordNode {uid: $uid1})-[:VERTICAL_EDGE|MORPHOLOGICAL_EDGE*0..10]->(ancestor:WordNode)
    MATCH path2 = (w2:WordNode {uid: $uid2})-[:VERTICAL_EDGE|MORPHOLOGICAL_EDGE*0..10]->(ancestor)
    
    // 2. Identify the mathematical LCA by calculating combined traversal distance
    WITH ancestor, path1, path2, (length(path1) + length(path2)) AS total_distance
    ORDER BY total_distance ASC
    LIMIT 1
    
    // 3. Unpack both paths into a single flattened array of distinct edges
    WITH [rel IN relationships(path1) | rel] + [rel IN relationships(path2) | rel] AS all_edges
    UNWIND all_edges AS rel
    WITH startNode(rel) AS src, endNode(rel) AS tgt, rel
    
    // 4. Return the deterministic payload containing Wiktionary source audits
    RETURN DISTINCT
        src.uid AS source_id, src.word AS source_word, src.lang_code AS source_lang,
        tgt.uid AS target_id, tgt.word AS target_word, tgt.lang_code AS target_lang,
        type(rel) AS edge_type, rel.template_json AS template_json
    """
    
    result = tx.run(query, uid1=uid1, uid2=uid2)
    return [record.data() for record in result]
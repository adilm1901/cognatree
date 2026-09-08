from typing import List, Dict, Any

def get_lowest_common_ancestor(tx, lang1: str, word1: str, lang2: str, word2: str):
    query = """
    // 1. Find Origin Nodes using Case-Insensitive Matching
    MATCH (w1:WordNode) WHERE w1.lang_code = $lang1 AND toLower(w1.word) = toLower($word1)
    MATCH (w2:WordNode) WHERE w2.lang_code = $lang2 AND toLower(w2.word) = toLower($word2)
    
    // 2. Traverse UPWARDS using INBOUND edges (<-) to match your graph topology
    MATCH path1 = (w1)<-[:VERTICAL_EDGE|MORPHOLOGICAL_EDGE*0..15]-(ancestor:WordNode)
    MATCH path2 = (w2)<-[:VERTICAL_EDGE|MORPHOLOGICAL_EDGE*0..15]-(ancestor)
    
    // 3. Identify the LCA by combined minimum distance
    WITH ancestor, path1, path2, (length(path1) + length(path2)) AS total_distance
    ORDER BY total_distance ASC
    LIMIT 1
    
    // 4. Flatten the paths into distinct edges for React
    WITH [rel IN relationships(path1) | rel] + [rel IN relationships(path2) | rel] AS all_edges
    UNWIND all_edges AS rel
    WITH startNode(rel) AS src, endNode(rel) AS tgt, rel
    
    RETURN DISTINCT
        src.uid AS source_id, src.word AS source_word, src.lang_code AS source_lang,
        tgt.uid AS target_id, tgt.word AS target_word, tgt.lang_code AS target_lang,
        type(rel) AS edge_type, rel.template_json AS template_json
    """
    
    result = tx.run(query, lang1=lang1, word1=word1, lang2=lang2, word2=word2)
    return [record.data() for record in result]

def get_word_senses(tx, lang: str, word: str):
    """
    Retrieves all sense-disambiguated nodes for a specific spelling.
    Returns the full UID, the POS array, and the definition array.
    """
    query = """
    MATCH (w:WordNode) 
    WHERE w.lang_code = $lang AND toLower(w.word) = toLower($word)
    RETURN w.uid AS uid, w.word AS word, w.lang_code AS lang, 
           w.pos_list AS pos_list, w.def_list AS def_list
    """
    result = tx.run(query, lang=lang, word=word)
    return [record.data() for record in result]

def get_lca_by_uid(tx, uid1: str, uid2: str) -> List[Dict[str, Any]]:
    """
    Finds the Lowest Common Ancestor (LCA) using exact, disambiguated UIDs.
    Traverses both VERTICAL and MORPHOLOGICAL edges to bridge diachronic chains.
    """
    query = """
    // 1. Find Origin Nodes using strict UIDs (bypassing the need for case/text matching)
    MATCH (w1:WordNode {uid: $uid1})
    MATCH (w2:WordNode {uid: $uid2})
    
    // 2. Traverse UPWARDS using INBOUND edges (<-) to match your graph topology
    MATCH path1 = (w1)<-[:VERTICAL_EDGE|MORPHOLOGICAL_EDGE*0..15]-(ancestor:WordNode)
    MATCH path2 = (w2)<-[:VERTICAL_EDGE|MORPHOLOGICAL_EDGE*0..15]-(ancestor)
    
    // 3. Identify the LCA by combined minimum distance
    WITH ancestor, path1, path2, (length(path1) + length(path2)) AS total_distance
    ORDER BY total_distance ASC
    LIMIT 1
    
    // 4. Flatten the paths into distinct edges for React
    WITH [rel IN relationships(path1) | rel] + [rel IN relationships(path2) | rel] AS all_edges
    UNWIND all_edges AS rel
    WITH startNode(rel) AS src, endNode(rel) AS tgt, rel
    
    // 5. Return the deterministic payload containing Wiktionary source audits
    RETURN DISTINCT
        src.uid AS source_id, src.word AS source_word, src.lang_code AS source_lang,
        tgt.uid AS target_id, tgt.word AS target_word, tgt.lang_code AS target_lang,
        type(rel) AS edge_type, rel.template_json AS template_json
    """
    
    result = tx.run(query, uid1=uid1, uid2=uid2)
    return [record.data() for record in result]

def get_ancestry_by_uid(tx, uid: str) -> List[Dict[str, Any]]:
    """
    Retrieves the complete diachronic ancestry chain for one exact, sense-disambiguated UID.
    Edges are returned ancestor -> descendant so the existing React tree renderer can display
    the chain from oldest attested/source form down to the requested word sense.
    """
    query = """
    // 1. Find the exact starting node using its disambiguated UID
    MATCH (start:WordNode {uid: $uid})

    // 2. Traverse INBOUND edges (ancestor -> descendant in graph storage)
    MATCH path = (start)<-[:VERTICAL_EDGE|LATERAL_EDGE|MORPHOLOGICAL_EDGE*1..20]-(ancestor:WordNode)

    // 3. Unpack the ancestry paths into individual auditable relationships
    UNWIND relationships(path) AS rel
    WITH rel, startNode(rel) AS src, endNode(rel) AS tgt

    RETURN DISTINCT
        src.uid AS source_id, src.word AS source_word, src.lang_code AS source_lang,
        tgt.uid AS target_id, tgt.word AS target_word, tgt.lang_code AS target_lang,
        type(rel) AS edge_type, rel.template_json AS template_json
    """
    result = tx.run(query, uid=uid)
    return [record.data() for record in result]

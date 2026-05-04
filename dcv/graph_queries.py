import logging
from typing import List, Dict, Any
from dcv.database import db_conn

logger = logging.getLogger(__name__)

def find_common_ancestors(uid1: str, uid2: str) -> List[Dict[str, Any]]:
    """
    Executes a Cypher query to find intersecting diachronic ancestries.
    
    Etymological Rationale:
    We traverse backwards (<-) along VERTICAL_EDGE (inheritance) and 
    LATERAL_EDGE (borrowing) up to 10 hops deep. The *0..10 ensures that 
    if Word A is the direct ancestor of Word B, they intersect at Word A (0 hops).
    """
    
    query = """
    MATCH p1 = (w1:WordNode {uid: $uid1})<-[:VERTICAL_EDGE|LATERAL_EDGE*0..10]-(ancestor:WordNode)
    MATCH p2 = (w2:WordNode {uid: $uid2})<-[:VERTICAL_EDGE|LATERAL_EDGE*0..10]-(ancestor)
    
    // We only want true intersections, not comparing the exact same word to itself
    WHERE w1.uid <> w2.uid
    
    RETURN ancestor.uid AS uid,
           ancestor.word AS word,
           ancestor.lang_code AS lang_code,
           [r IN relationships(p1) | {template_json: r.template_json, audit_index: r.audit_index}] AS audit_trail_1,
           [r IN relationships(p2) | {template_json: r.template_json, audit_index: r.audit_index}] AS audit_trail_2
    """
    
    records = db_conn.query(query, {"uid1": uid1, "uid2": uid2})
    
    # Convert Neo4j records to standard Python dictionaries
    return [dict(record) for record in records] if records else []
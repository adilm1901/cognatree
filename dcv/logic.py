import json
import logging
from dcv.graph_queries import find_common_ancestors

logger = logging.getLogger(__name__)

def compare_words(uid1: str, uid2: str) -> dict:
    """
    Executes the deterministic Documented Cognate Verification (DCV) pipeline.
    Replaces the raw scraping engine with a secure Graph DB intersection algorithm.
    """
    
    # 1. Query the Graph Engine
    records = find_common_ancestors(uid1, uid2)
    
    common = []
    seen_uids = set()
    
    # 2. Format the Strict API Contract for the Frontend
    for rec in records:
        ancestor_uid = rec["uid"]
        
        # Deduplicate 
        if ancestor_uid in seen_uids:
            continue
        seen_uids.add(ancestor_uid)
        
        # Combine the audit trails from both paths
        combined_audit = rec["audit_trail_1"] + rec["audit_trail_2"]
        
        # Parse the JSON string payloads
        for step in combined_audit:
            if "template_json" in step and isinstance(step["template_json"], str):
                try:
                    step["parsed_template"] = json.loads(step["template_json"])
                except Exception as e:
                    logger.warning(f"Failed to parse audit template: {e}")
                    
        common.append({
            "uid": ancestor_uid,
            "word": rec["word"],
            "lang_code": rec["lang_code"],
            "audit_trail": combined_audit
        })
        
    # THE FIX: Sort ancestors so the closest one (shortest audit trail) is always first
    common.sort(key=lambda x: len(x["audit_trail"]))
        
    return {
        "word1_uid": uid1,
        "word2_uid": uid2,
        "is_cognate": len(common) > 0,
        "common_ancestors": common,
    }
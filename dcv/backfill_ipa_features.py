"""
Backfill script — adds ipa_features to existing Neo4j nodes that have an ipa
string but no ipa_features property. Runs against whatever NEO4J_URI is in .env
(defaults to local). Safe to re-run: skips nodes that already have ipa_features.
"""
import logging
from dotenv import load_dotenv

load_dotenv()

from dcv.database import db_conn
from dcv.phonetics import ipa_sequence_to_json

logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
logger = logging.getLogger(__name__)

BATCH_SIZE = 500


def fetch_batch(skip: int):
    """Fetch a batch of nodes that have ipa but no ipa_features."""
    query = """
    MATCH (n:WordNode)
    WHERE n.ipa IS NOT NULL AND n.ipa_features IS NULL
    RETURN n.uid AS uid, n.ipa AS ipa
    SKIP $skip LIMIT $limit
    """
    return db_conn.query(query, {"skip": skip, "limit": BATCH_SIZE})


def write_batch(updates: list):
    """Write ipa_features back to a batch of nodes."""
    query = """
    UNWIND $updates AS u
    MATCH (n:WordNode {uid: u.uid})
    SET n.ipa_features = u.ipa_features
    """
    db_conn.query(query, {"updates": updates})


def run_backfill():
    logger.info("Starting ipa_features backfill...")

    total_updated = 0
    total_skipped = 0
    skip = 0

    while True:
        records = fetch_batch(skip)
        if not records:
            break

        updates = []
        for rec in records:
            features_json = ipa_sequence_to_json(rec["ipa"])
            if features_json:
                updates.append({"uid": rec["uid"], "ipa_features": features_json})
            else:
                total_skipped += 1

        if updates:
            write_batch(updates)
            total_updated += len(updates)

        skip += BATCH_SIZE
        logger.info(f"Processed {skip} nodes | Updated: {total_updated} | Skipped (no parseable IPA): {total_skipped}")

    logger.info("========== BACKFILL COMPLETE ==========")
    logger.info(f"Total nodes updated: {total_updated}")
    logger.info(f"Total nodes skipped: {total_skipped}")


if __name__ == "__main__":
    run_backfill()
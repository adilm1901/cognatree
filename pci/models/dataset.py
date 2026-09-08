import json
import logging
from typing import List, Dict, Any, Tuple
from torch.utils.data import Dataset
from dcv.database import db_conn

logger = logging.getLogger(__name__)


class CognateClusterDataset(Dataset):
    """
    PyTorch Dataset for cognate pair training.

    Queries Neo4j for all word pairs connected by VERTICAL_EDGE or LATERAL_EDGE
    where both nodes have IPA feature data. Each item is a (source, target) pair
    of articulatory feature sequences for training the FeVeT encoder and CP model.

    Loads lazily — only UIDs are stored in memory at init, features fetched per batch.
    """

    def __init__(self, max_pairs: int = None):
        super().__init__()
        self.pairs = self._load_pairs(max_pairs)
        logger.info(f"Dataset ready: {len(self.pairs)} cognate pairs loaded.")

    def _load_pairs(self, max_pairs: int = None) -> List[Tuple[str, str]]:
        """
        Queries Neo4j for all directed edges where both endpoints have ipa_features.
        Returns a list of (source_uid, target_uid) tuples.
        """
        query = """
        MATCH (src:WordNode)-[:VERTICAL_EDGE|LATERAL_EDGE]->(tgt:WordNode)
        WHERE src.ipa_features IS NOT NULL AND tgt.ipa_features IS NOT NULL
        RETURN src.uid AS src_uid, tgt.uid AS tgt_uid
        """
        if max_pairs:
            query += f" LIMIT {max_pairs}"

        records = db_conn.query(query)
        if not records:
            logger.warning("No cognate pairs found with ipa_features. Has ingestion_prod run?")
            return []

        return [(r["src_uid"], r["tgt_uid"]) for r in records]

    def _fetch_features(self, uid: str) -> List[Dict[str, Any]]:
        """Fetches the ipa_features JSON string for a single node and parses it."""
        query = """
        MATCH (n:WordNode {uid: $uid})
        RETURN n.ipa_features AS features
        """
        records = db_conn.query(query, {"uid": uid})
        if not records or not records[0]["features"]:
            return []
        try:
            return json.loads(records[0]["features"])
        except Exception as e:
            logger.warning(f"Failed to parse ipa_features for {uid}: {e}")
            return []

    def __len__(self) -> int:
        return len(self.pairs)

    def __getitem__(self, idx: int) -> Tuple[List[Dict], List[Dict]]:
        """
        Returns a (source_features, target_features) tuple.
        Each is a list of articulatory feature dicts, one per phoneme.
        """
        src_uid, tgt_uid = self.pairs[idx]
        src_features = self._fetch_features(src_uid)
        tgt_features = self._fetch_features(tgt_uid)
        return src_features, tgt_features


class CognateClusterDatasetCached(Dataset):
    """
    Fully in-memory version of CognateClusterDataset.
    Suitable for smaller datasets or when fast iteration is needed.
    Loads all feature pairs at init — slower startup, faster training.
    """

    def __init__(self, max_pairs: int = None):
        super().__init__()
        self.pairs = self._load_all(max_pairs)
        logger.info(f"Cached dataset ready: {len(self.pairs)} cognate pairs.")

    def _load_all(self, max_pairs: int = None) -> List[Tuple[List[Dict], List[Dict]]]:
        query = """
        MATCH (src:WordNode)-[:VERTICAL_EDGE|LATERAL_EDGE]->(tgt:WordNode)
        WHERE src.ipa_features IS NOT NULL AND tgt.ipa_features IS NOT NULL
        RETURN src.ipa_features AS src_feat, tgt.ipa_features AS tgt_feat
        """
        if max_pairs:
            query += f" LIMIT {max_pairs}"

        records = db_conn.query(query)
        if not records:
            logger.warning("No cognate pairs found. Has ingestion_prod run?")
            return []

        pairs = []
        for r in records:
            try:
                src = json.loads(r["src_feat"])
                tgt = json.loads(r["tgt_feat"])
                if src and tgt:
                    pairs.append((src, tgt))
            except Exception as e:
                logger.warning(f"Skipping malformed pair: {e}")
        return pairs

    def __len__(self) -> int:
        return len(self.pairs)

    def __getitem__(self, idx: int) -> Tuple[List[Dict], List[Dict]]:
        return self.pairs[idx]
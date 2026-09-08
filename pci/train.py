import os
import json
import logging
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, random_split
from dotenv import load_dotenv

load_dotenv()

from pci.models.dataset import CognateClusterDatasetCached
from pci.models.fevet import FeVeTEncoder

logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
logger = logging.getLogger(__name__)

# ── Hyperparameters ───────────────────────────────────────────────────────────
D_MODEL       = 256
EMBED_DIM     = 32
BATCH_SIZE    = 64
EPOCHS        = 20
LEARNING_RATE = 1e-3
VAL_SPLIT     = 0.1
MAX_PAIRS     = 50_000   # cap for initial training run; set None for full dataset
SAVE_DIR      = "pci/models"
DEVICE        = torch.device("cuda" if torch.cuda.is_available() else "cpu")


def collate_fn(batch):
    """
    Collates a list of (src_features, tgt_features) pairs.
    Returns raw lists — FeVeTEncoder handles padding internally.
    """
    src_batch = [item[0] for item in batch]
    tgt_batch = [item[1] for item in batch]
    return src_batch, tgt_batch


class FeVeTSimilarityModel(nn.Module):
    """
    Siamese FeVeT model for cognate similarity scoring.

    Encodes source and target phoneme sequences independently,
    pools to a fixed-size vector, then scores cosine similarity.
    Training objective: cognate pairs should have high similarity.
    """
    def __init__(self, d_model: int = 256, embed_dim: int = 32):
        super().__init__()
        self.encoder = FeVeTEncoder(d_model=d_model, embed_dim=embed_dim)
        self.d_model = d_model

    def pool(self, encoded: torch.Tensor) -> torch.Tensor:
        """Mean-pools a (batch, seq_len, d_model) tensor to (batch, d_model)."""
        return encoded.mean(dim=1)

    def forward(self, src_features, tgt_features):
        """
        Returns cosine similarity scores between source and target sequences.
        Shape: (batch,)
        """
        src_enc = self.encoder(src_features)   # (batch, src_len, d_model)
        tgt_enc = self.encoder(tgt_features)   # (batch, tgt_len, d_model)

        src_vec = self.pool(src_enc)           # (batch, d_model)
        tgt_vec = self.pool(tgt_enc)           # (batch, d_model)

        return nn.functional.cosine_similarity(src_vec, tgt_vec, dim=-1)  # (batch,)


def train():
    logger.info(f"Using device: {DEVICE}")
    logger.info("Loading dataset from Neo4j...")

    dataset = CognateClusterDatasetCached(max_pairs=MAX_PAIRS)

    if len(dataset) == 0:
        logger.error("Dataset is empty. Make sure ingestion_prod has run and nodes have ipa_features.")
        return

    # Train / validation split
    val_size   = max(1, int(len(dataset) * VAL_SPLIT))
    train_size = len(dataset) - val_size
    train_ds, val_ds = random_split(dataset, [train_size, val_size])

    train_loader = DataLoader(train_ds, batch_size=BATCH_SIZE, shuffle=True,  collate_fn=collate_fn)
    val_loader   = DataLoader(val_ds,   batch_size=BATCH_SIZE, shuffle=False, collate_fn=collate_fn)

    logger.info(f"Train pairs: {train_size} | Val pairs: {val_size}")

    model     = FeVeTSimilarityModel(d_model=D_MODEL, embed_dim=EMBED_DIM).to(DEVICE)
    optimizer = torch.optim.Adam(model.parameters(), lr=LEARNING_RATE)
    # Target: cognate pairs should have similarity ~1.0
    criterion = nn.MSELoss()

    best_val_loss = float("inf")

    for epoch in range(1, EPOCHS + 1):
        # ── Training ──────────────────────────────────────────────────────────
        model.train()
        train_loss = 0.0

        for src_batch, tgt_batch in train_loader:
            optimizer.zero_grad()

            # Skip empty sequences
            if not any(src_batch) or not any(tgt_batch):
                continue

            similarity = model(src_batch, tgt_batch)  # (batch,)

            # All pairs in this dataset are true cognates → target similarity = 1.0
            targets = torch.ones(similarity.shape[0], device=DEVICE)
            loss = criterion(similarity, targets)

            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
            optimizer.step()

            train_loss += loss.item()

        avg_train = train_loss / max(len(train_loader), 1)

        # ── Validation ────────────────────────────────────────────────────────
        model.eval()
        val_loss = 0.0

        with torch.no_grad():
            for src_batch, tgt_batch in val_loader:
                if not any(src_batch) or not any(tgt_batch):
                    continue
                similarity = model(src_batch, tgt_batch)
                targets = torch.ones(similarity.shape[0], device=DEVICE)
                val_loss += criterion(similarity, targets).item()

        avg_val = val_loss / max(len(val_loader), 1)

        logger.info(f"Epoch {epoch:>3}/{EPOCHS} | Train Loss: {avg_train:.4f} | Val Loss: {avg_val:.4f}")

        # ── Checkpoint ────────────────────────────────────────────────────────
        if avg_val < best_val_loss:
            best_val_loss = avg_val
            os.makedirs(SAVE_DIR, exist_ok=True)
            save_path = os.path.join(SAVE_DIR, "fevet_best.pt")
            torch.save(model.state_dict(), save_path)
            logger.info(f"  ✓ Saved best model to {save_path}")

    logger.info("========== TRAINING COMPLETE ==========")
    logger.info(f"Best validation loss: {best_val_loss:.4f}")


if __name__ == "__main__":
    train()
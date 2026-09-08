import torch
import torch.nn as nn
from torch.nn.utils.rnn import pad_sequence
from typing import List, Dict


class FeVeTEncoder(nn.Module):
    """
    FeVeT (Feature Vector Transformer) Encoder.
    Maps articulatory phonetic features to a continuous embedding space.

    Each phoneme is represented as a combination of four feature dimensions:
    - type: consonant / vowel
    - place: where in the vocal tract the sound is produced
    - manner: how the airflow is modified (consonants)
    - voicing: whether the vocal cords vibrate (consonants)
    - height: tongue height (vowels, mapped into manner slot)
    - backness: tongue position front/back (vowels, mapped into place slot)
    - roundedness: lip rounding (vowels, mapped into voicing slot)

    Consonant and vowel features share embedding tables via a unified index space.
    """

    # ── Feature index mappings ────────────────────────────────────────────────
    MAPPINGS = {
        "type": {
            "unknown": 0, "consonant": 1, "vowel": 2
        },
        # Place (consonants) + Backness (vowels) unified
        "place": {
            "unknown": 0,
            "bilabial": 1, "labiodental": 2, "dental": 3,
            "alveolar": 4, "postalveolar": 5, "retroflex": 6,
            "palatal": 7, "velar": 8, "uvular": 9,
            "pharyngeal": 10, "glottal": 11,
            # Vowel backness mapped in
            "front": 12, "central": 13, "back": 14, "near-back": 15,
        },
        # Manner (consonants) + Height (vowels) unified
        "manner": {
            "unknown": 0,
            "plosive": 1, "nasal": 2, "fricative": 3,
            "approximant": 4, "trill": 5, "tap": 6,
            "lateral": 7, "lateral_fricative": 8, "affricate": 9,
            # Vowel height mapped in
            "close": 10, "near-close": 11, "close-mid": 12,
            "mid": 13, "open-mid": 14, "near-open": 15, "open": 16,
        },
        # Voicing (consonants) + Roundedness (vowels) unified
        "voicing": {
            "unknown": 0,
            "voiceless": 1, "voiced": 2,
            # Vowel roundedness mapped in
            "unrounded": 3, "rounded": 4,
        },
    }

    def __init__(self, d_model: int = 256, embed_dim: int = 32):
        super(FeVeTEncoder, self).__init__()
        self.d_model = d_model

        self.embed_type    = nn.Embedding(len(self.MAPPINGS["type"]),    embed_dim)
        self.embed_place   = nn.Embedding(len(self.MAPPINGS["place"]),   embed_dim)
        self.embed_manner  = nn.Embedding(len(self.MAPPINGS["manner"]),  embed_dim)
        self.embed_voicing = nn.Embedding(len(self.MAPPINGS["voicing"]), embed_dim)

        # 4 features × embed_dim → d_model
        self.feature_projection = nn.Linear(4 * embed_dim, d_model)
        self.layer_norm = nn.LayerNorm(d_model)
        self.relu = nn.ReLU()

    def _phoneme_to_indices(self, phoneme: Dict) -> tuple:
        """
        Converts a single phoneme feature dict to four integer indices.
        Handles both consonant keys (place/manner/voicing) and
        vowel keys (backness/height/roundedness) via the unified mapping.
        """
        p_type = self.MAPPINGS["type"].get(phoneme.get("type", "unknown"), 0)

        if phoneme.get("type") == "vowel":
            p_place   = self.MAPPINGS["place"].get(phoneme.get("backness", "unknown"), 0)
            p_manner  = self.MAPPINGS["manner"].get(phoneme.get("height", "unknown"), 0)
            p_voicing = self.MAPPINGS["voicing"].get(phoneme.get("roundedness", "unknown"), 0)
        else:
            p_place   = self.MAPPINGS["place"].get(phoneme.get("place", "unknown"), 0)
            p_manner  = self.MAPPINGS["manner"].get(phoneme.get("manner", "unknown"), 0)
            p_voicing = self.MAPPINGS["voicing"].get(phoneme.get("voicing", "unknown"), 0)

        return p_type, p_place, p_manner, p_voicing

    def encode_sequence(self, sequence: List[Dict]) -> torch.Tensor:
        """
        Encodes a single phoneme sequence (list of feature dicts) into a tensor.
        Returns: (seq_len, d_model)
        """
        if not sequence:
            return torch.zeros(1, self.d_model)

        types, places, manners, voicings = [], [], [], []
        for phoneme in sequence:
            t, pl, ma, vo = self._phoneme_to_indices(phoneme)
            types.append(t)
            places.append(pl)
            manners.append(ma)
            voicings.append(vo)

        t_type    = torch.tensor(types,    dtype=torch.long)
        t_place   = torch.tensor(places,   dtype=torch.long)
        t_manner  = torch.tensor(manners,  dtype=torch.long)
        t_voicing = torch.tensor(voicings, dtype=torch.long)

        embedded = torch.cat([
            self.embed_type(t_type),
            self.embed_place(t_place),
            self.embed_manner(t_manner),
            self.embed_voicing(t_voicing),
        ], dim=-1)  # (seq_len, 4 * embed_dim)

        projected = self.relu(self.feature_projection(embedded))
        return self.layer_norm(projected)  # (seq_len, d_model)

    def forward(self, batch_features: List[List[Dict]]) -> torch.Tensor:
        """
        Encodes a batch of phoneme sequences.
        Input:  List[List[Dict]]  — batch of feature sequences
        Output: Tensor (batch, max_seq_len, d_model) — padded batch
        """
        encoded = [self.encode_sequence(seq) for seq in batch_features]
        return pad_sequence(encoded, batch_first=True)  # (batch, max_seq_len, d_model)
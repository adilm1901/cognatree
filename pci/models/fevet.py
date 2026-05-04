import torch
import torch.nn as nn
from torch.nn.utils.rnn import pad_sequence

class FeVeTEncoder(nn.Module):
    """
    FeVeT (Feature Vector Transformer) Encoder.
    Maps physiological articulatory features to a continuous embedding space.
    """
    def __init__(self, d_model: int = 256):
        super(FeVeTEncoder, self).__init__()
        self.d_model = d_model
        
        # Articulatory Feature Dimensions (Mapping strings to indices)
        self.mappings = {
            "type": {"unknown": 0, "consonant": 1, "vowel": 2},
            "place": {"unknown": 0, "bilabial": 1, "alveolar": 2, "velar": 3, "palatal": 4},
            "manner": {"unknown": 0, "plosive": 1, "nasal": 2, "fricative": 3, "approximant": 4},
            "voicing": {"unknown": 0, "voiceless": 1, "voiced": 2}
        }
        
        # We assign a dense embedding dimension to each feature category
        embed_dim = 16
        self.embed_type = nn.Embedding(len(self.mappings["type"]), embed_dim)
        self.embed_place = nn.Embedding(len(self.mappings["place"]), embed_dim)
        self.embed_manner = nn.Embedding(len(self.mappings["manner"]), embed_dim)
        self.embed_voicing = nn.Embedding(len(self.mappings["voicing"]), embed_dim)
        
        # Projection layer: (4 features * 16 dims = 64) -> d_model
        self.feature_projection = nn.Linear(4 * embed_dim, d_model)
        self.relu = nn.ReLU()

    def forward(self, batch_features: list) -> torch.Tensor:
        """
        Transforms a batch of IPA feature dictionaries into hidden states.
        Input: List[List[Dict]] -> (Batch, SeqLen, Features)
        Output: Tensor -> (Batch, SeqLen, d_model)
        """
        batch_tensors = []
        
        for sequence in batch_features:
            seq_type, seq_place, seq_manner, seq_voicing = [], [], [], []
            for phoneme in sequence:
                seq_type.append(self.mappings["type"].get(phoneme.get("type"), 0))
                seq_place.append(self.mappings["place"].get(phoneme.get("place"), 0))
                seq_manner.append(self.mappings["manner"].get(phoneme.get("manner"), 0))
                seq_voicing.append(self.mappings["voicing"].get(phoneme.get("voicing"), 0))
            
            # Tensors require Long dtype for nn.Embedding lookups
            t_type = torch.tensor(seq_type, dtype=torch.long)
            t_place = torch.tensor(seq_place, dtype=torch.long)
            t_manner = torch.tensor(seq_manner, dtype=torch.long)
            t_voicing = torch.tensor(seq_voicing, dtype=torch.long)
            
            # Embed and concatenate the physiological dimensions
            seq_embedded = torch.cat([
                self.embed_type(t_type),
                self.embed_place(t_place),
                self.embed_manner(t_manner),
                self.embed_voicing(t_voicing)
            ], dim=-1)
            
            batch_tensors.append(seq_embedded)
            
        # Robust batching: pad sequences of uneven phonetic lengths with zeros
        x = pad_sequence(batch_tensors, batch_first=True) 
        
        # Project the concatenated features to the target hidden state 
        return self.relu(self.feature_projection(x))
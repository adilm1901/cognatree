import pytest
import torch
from pci.models.fevet import FeVeTEncoder

def test_fevet_encoder_initialization():
    """
    Validates that the FeVeT encoder initializes with the correct 
    embedding dimensions for the articulatory feature space.
    """
    encoder = FeVeTEncoder(d_model=256)
    assert encoder is not None
    assert encoder.d_model == 256

def test_fevet_forward_pass_shape():
    """
    Ensures the encoder correctly parses a sequence of physiological 
    feature dictionaries and projects them into the hidden embedding space.
    """
    encoder = FeVeTEncoder(d_model=256)
    
    # Mock batch of 1 word, containing 3 phonemes (e.g., our /sʌn/ example)
    mock_batch = [
        [
            {"type": "consonant", "manner": "fricative", "place": "alveolar", "voicing": "voiceless"},
            {"type": "vowel", "height": "open-mid", "backness": "back", "roundedness": "unrounded"},
            {"type": "consonant", "manner": "nasal", "place": "alveolar", "voicing": "voiced"}
        ]
    ]
    
    # Forward pass through the neural layer
    output = encoder(mock_batch)
    
    # Expected tensor shape: (batch_size, sequence_length, d_model) -> (1, 3, 256)
    assert isinstance(output, torch.Tensor), "Output must be a PyTorch Tensor"
    assert output.shape == (1, 3, 256), f"Expected shape (1, 3, 256), got {output.shape}"

def test_fevet_handles_unknown_features():
    """
    Validates that the network doesn't crash when encountering 
    an unknown phoneme or diacritic, defaulting to a zero-vector or learned <UNK>.
    """
    encoder = FeVeTEncoder(d_model=256)
    mock_batch = [
        [{"type": "unknown", "char": "?"}]
    ]
    output = encoder(mock_batch)
    assert output.shape == (1, 1, 256)
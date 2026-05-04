import pytest
import torch
from pci.models.cp_seq2seq import CognateProductionNMT

def test_seq2seq_initialization():
    """
    Validates that the complete CP Seq2Seq model initializes correctly,
    housing both the 1D CNN Encoder and the 1024-dim LSTM Decoder.
    """
    vocab_size = 100
    embed_dim = 128
    hidden_dim = 1024

    model = CognateProductionNMT(vocab_size, embed_dim, hidden_dim)
    assert model.encoder is not None
    assert model.decoder is not None
    assert model.decoder.hidden_dim == hidden_dim

def test_seq2seq_forward_pass_dimensions():
    """
    Ensures the full architecture can process a batch of source sequences
    and output character-level probability distributions for the target descendant.
    """
    vocab_size = 100
    embed_dim = 128
    hidden_dim = 1024
    
    model = CognateProductionNMT(vocab_size, embed_dim, hidden_dim)
    
    batch_size = 2
    src_seq_len = 8
    tgt_seq_len = 10
    
    # Mock source word (e.g., historical ancestor)
    src_chars = torch.randint(0, vocab_size, (batch_size, src_seq_len))
    
    # Mock target word (e.g., descendant to predict during training)
    tgt_chars = torch.randint(0, vocab_size, (batch_size, tgt_seq_len))
    
    # Forward pass with teacher forcing disabled to test pure generation dimensions
    outputs = model(src_chars, tgt_chars, teacher_forcing_ratio=0.0)
    
    # Output shape should be (batch_size, tgt_seq_len, vocab_size)
    assert outputs.shape == (batch_size, tgt_seq_len, vocab_size), "Seq2Seq must return full vocabulary probabilities per character step"
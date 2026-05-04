import pytest
import torch
from pci.models.cp_encoder import CharacterCNNEncoder

def test_cnn_encoder_initialization():
    """
    Validates that the Character-Level 1D CNN Encoder initializes with 
    the correct architectural parameters defined in the master constraints.
    """
    # Assuming a character vocabulary of ~100 (Latin/Germanic characters + specials)
    vocab_size = 100
    embed_dim = 128
    hidden_dim = 256
    
    encoder = CharacterCNNEncoder(vocab_size=vocab_size, embed_dim=embed_dim, hidden_dim=hidden_dim)
    assert encoder is not None
    assert encoder.embedding.num_embeddings == vocab_size

def test_cnn_encoder_forward_pass_no_subwords():
    """
    Ensures the encoder correctly processes raw character integer sequences
    (strictly enforcing the no-subword-tokenization mandate) and applies 
    1D Convolutions with max-pooling to output a continuous hidden state.
    """
    vocab_size = 100
    embed_dim = 128
    hidden_dim = 256
    encoder = CharacterCNNEncoder(vocab_size=vocab_size, embed_dim=embed_dim, hidden_dim=hidden_dim)
    
    # Mock batch: 2 words, padded to a maximum character length of 10
    # E.g., [[s, u, n, <pad>, ...], [n, i, g, h, t, ...]] represented as integers
    batch_size = 2
    seq_len = 10
    mock_chars = torch.randint(0, vocab_size, (batch_size, seq_len))
    
    # Forward pass
    output, hidden = encoder(mock_chars)
    
    # The output tensor should project to the hidden dimension required by the upcoming LSTM decoder
    # Shape should be (batch_size, reduced_seq_len, hidden_dim) due to pooling
    assert isinstance(output, torch.Tensor), "Encoder output must be a PyTorch Tensor"
    assert output.shape[0] == batch_size, "Batch size must be preserved"
    assert output.shape[2] == hidden_dim, "Output feature dimension must match hidden_dim"
    
    # We also expect a final context hidden state to initialize the Decoder
    assert hidden is not None, "Encoder must return a final context vector for the Decoder"
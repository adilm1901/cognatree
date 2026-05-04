import pytest
import torch
from pci.models.cp_decoder import CharacterAttentionDecoder

def test_decoder_initialization_dimensions():
    """
    Validates that the Decoder initializes with the strictly mandated
    1024-dimensional LSTM and character-level attention architecture.
    """
    vocab_size = 100
    embed_dim = 128
    hidden_dim = 1024  # Strict mandate from BLOCK_3
    
    decoder = CharacterAttentionDecoder(vocab_size=vocab_size, embed_dim=embed_dim, hidden_dim=hidden_dim)
    
    assert decoder is not None
    assert decoder.rnn.hidden_size == hidden_dim

def test_decoder_forward_pass_with_attention():
    """
    Ensures the decoder correctly computes attention weights over the 
    encoder's outputs and produces the next character probability distribution.
    """
    vocab_size = 100
    embed_dim = 128
    hidden_dim = 1024
    
    decoder = CharacterAttentionDecoder(vocab_size=vocab_size, embed_dim=embed_dim, hidden_dim=hidden_dim)
    
    # Mock parameters
    batch_size = 2
    enc_seq_len = 10
    
    # 1. Previous character inputted into the decoder (e.g., <SOS> token)
    mock_input = torch.randint(0, vocab_size, (batch_size,))
    
    # 2. Previous hidden context (from encoder or previous decoder step)
    mock_hidden = torch.randn(batch_size, hidden_dim)
    
    # 3. Encoder outputs to calculate attention against
    mock_encoder_outputs = torch.randn(batch_size, enc_seq_len, hidden_dim)
    
    # Forward Pass
    prediction, next_hidden, attention_weights = decoder(
        mock_input, mock_hidden, mock_encoder_outputs
    )
    
    # Assert Dimensional Integrity
    assert prediction.shape == (batch_size, vocab_size), "Prediction must map to vocabulary probabilities"
    assert next_hidden.shape == (batch_size, hidden_dim), "Hidden state must maintain 1024 dimensions"
    assert attention_weights.shape == (batch_size, enc_seq_len), "Attention must map exactly to the encoder sequence length"
    
    # Verify attention weights sum to 1.0 (probabilistic distribution)
    weights_sum = attention_weights.sum(dim=1)
    assert torch.allclose(weights_sum, torch.ones(batch_size)), "Attention weights must sum to 1.0"
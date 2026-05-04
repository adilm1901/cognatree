import torch
import torch.nn as nn
import torch.nn.functional as F

class CharacterCNNEncoder(nn.Module):
    """
    Character-Based 1D CNN Encoder for the Cognate Production (CP) Architecture.
    Strictly avoids subword segmentation to preserve historical morphological shifts.
    """
    def __init__(self, vocab_size: int, embed_dim: int, hidden_dim: int):
        super(CharacterCNNEncoder, self).__init__()
        
        # 1. Raw Character Embeddings (No BPE/Tokenization)
        self.embedding = nn.Embedding(num_embeddings=vocab_size, embedding_dim=embed_dim)
        
        # 2. 1D Convolutions to capture local orthographic rules
        # Padding=1 ensures we don't aggressively shrink small character sequences
        self.conv1 = nn.Conv1d(
            in_channels=embed_dim, 
            out_channels=hidden_dim, 
            kernel_size=3, 
            padding=1
        )
        
        # 3. Max-Pooling to condense the sequence representation
        self.pool = nn.MaxPool1d(kernel_size=2)

    def forward(self, x: torch.Tensor):
        """
        Input: (batch_size, seq_len) of raw character integers.
        Returns: 
            output: (batch_size, reduced_seq_len, hidden_dim) for Attention mechanisms.
            hidden: (batch_size, hidden_dim) global context vector to initialize the Decoder.
        """
        # Embed the raw characters
        embedded = self.embedding(x)  # Shape: (batch_size, seq_len, embed_dim)
        
        # PyTorch Conv1d expects channels as the second dimension: (batch, channels, seq_len)
        embedded = embedded.transpose(1, 2)
        
        # Apply 1D Convolution and ReLU activation
        conv_out = F.relu(self.conv1(embedded))  # Shape: (batch_size, hidden_dim, seq_len)
        
        # Apply Max-Pooling
        pooled = self.pool(conv_out)  # Shape: (batch_size, hidden_dim, reduced_seq_len)
        
        # Transpose back to standard Seq2Seq format for the Decoder's attention mechanism
        output = pooled.transpose(1, 2)  # Shape: (batch_size, reduced_seq_len, hidden_dim)
        
        # Generate a final Global Context Vector by applying max pooling across the entire remaining sequence
        # This acts as the initial hidden state for our upcoming 1024-dim LSTM Decoder
        hidden = torch.max(conv_out, dim=2)[0]  # Shape: (batch_size, hidden_dim)
        
        return output, hidden
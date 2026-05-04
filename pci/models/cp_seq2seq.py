import torch
import torch.nn as nn
import random
from pci.models.cp_encoder import CharacterCNNEncoder
from pci.models.cp_decoder import CharacterAttentionDecoder

class CognateProductionNMT(nn.Module):
    """
    Character-Based Sequence-to-Sequence NMT for Cognate Production.
    Integrates the 1D CNN Encoder and 1024-dimensional LSTM Decoder 
    to perform direct cross-alphabetic mapping without subword segmentation.
    """
    def __init__(self, vocab_size: int, embed_dim: int, hidden_dim: int):
        super(CognateProductionNMT, self).__init__()
        
        self.vocab_size = vocab_size
        self.encoder = CharacterCNNEncoder(vocab_size, embed_dim, hidden_dim)
        self.decoder = CharacterAttentionDecoder(vocab_size, embed_dim, hidden_dim)

    def forward(self, src: torch.Tensor, tgt: torch.Tensor, teacher_forcing_ratio: float = 0.5):
        """
        Inputs:
            src: (batch_size, src_seq_len) - Source word characters
            tgt: (batch_size, tgt_seq_len) - Target word characters
            teacher_forcing_ratio: Probability of using the actual target character 
                                   instead of the predicted one for the next step.
        Outputs:
            outputs: (batch_size, tgt_seq_len, vocab_size) - Vocabulary distributions
        """
        batch_size = src.shape[0]
        tgt_len = tgt.shape[1]
        
        # Tensor to store the generated character probabilities
        outputs = torch.zeros(batch_size, tgt_len, self.vocab_size).to(src.device)
        
        # 1. Process the source word through the 1D CNN Encoder
        encoder_outputs, hidden = self.encoder(src)
        
        # 2. Prepare the initial decoder input 
        # (Using the first character of the target sequence, typically an <SOS> token)
        decoder_input = tgt[:, 0]
        
        # Initialize the LSTM cell state
        cell = torch.zeros_like(hidden)
        
        # 3. Decode step-by-step
        for t in range(1, tgt_len):
            prediction, hidden, attention_weights = self.decoder(
                decoder_input, hidden, encoder_outputs, cell
            )
            
            # Store the prediction probability distribution
            outputs[:, t, :] = prediction
            
            # Extract the most probable character index
            top1 = prediction.argmax(1)
            
            # Teacher Forcing mechanism for training stability
            teacher_force = random.random() < teacher_forcing_ratio
            decoder_input = tgt[:, t] if teacher_force else top1
            
        return outputs
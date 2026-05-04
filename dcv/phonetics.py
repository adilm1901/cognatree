
import re
import logging
from typing import List, Dict, Any

logger = logging.getLogger(__name__)

# A foundational dictionary mapping IPA characters to their physical articulatory vectors.
# In a full production scale-up, this would be expanded to cover the full IPA chart.
IPA_CONSONANT_MAP = {
    "p": {"voicing": "voiceless", "place": "bilabial", "manner": "plosive"},
    "b": {"voicing": "voiced", "place": "bilabial", "manner": "plosive"},
    "m": {"voicing": "voiced", "place": "bilabial", "manner": "nasal"},
    "t": {"voicing": "voiceless", "place": "alveolar", "manner": "plosive"},
    "d": {"voicing": "voiced", "place": "alveolar", "manner": "plosive"},
    "n": {"voicing": "voiced", "place": "alveolar", "manner": "nasal"},
    "s": {"voicing": "voiceless", "place": "alveolar", "manner": "fricative"},
    "z": {"voicing": "voiced", "place": "alveolar", "manner": "fricative"},
}

IPA_VOWEL_MAP = {
    "a": {"height": "open", "backness": "front", "roundedness": "unrounded"},
    "i": {"height": "close", "backness": "front", "roundedness": "unrounded"},
    "u": {"height": "close", "backness": "back", "roundedness": "rounded"},
    "ʌ": {"height": "open-mid", "backness": "back", "roundedness": "unrounded"},
    "ʊ": {"height": "near-close", "backness": "near-back", "roundedness": "rounded"},
}

def ipa_to_features(char: str) -> Dict[str, str]:
    """
    Converts a single IPA character into a multidimensional articulatory vector.
    This provides the FeVeT model with structural linguistic data rather than 
    meaningless arbitrary integers.
    """
    if char in IPA_CONSONANT_MAP:
        vector = {"type": "consonant"}
        vector.update(IPA_CONSONANT_MAP[char])
        return vector
        
    elif char in IPA_VOWEL_MAP:
        vector = {"type": "vowel"}
        vector.update(IPA_VOWEL_MAP[char])
        return vector
        
    else:
        # Fallback for diacritics, suprasegmentals, or undocumented symbols
        return {"type": "unknown", "char": char}

def parse_ipa_sequence(ipa_str: str) -> List[Dict[str, Any]]:
    """
    Parses a full IPA transcription string (e.g., from Kaikki.org), strips 
    formatting brackets/slashes, and converts the sequence into a list of feature vectors.
    """
    if not ipa_str:
        return []
        
    # Remove standard IPA slashes and brackets (e.g., /sʌn/ -> sʌn)
    clean_str = re.sub(r'[/\[\]]', '', ipa_str)
    
    sequence_vectors = []
    for char in clean_str:
        # Note: In a robust version, we would handle multi-character IPA symbols (like t͡ʃ).
        # For the Phase 2 MVP, we iterate character by character.
        vector = ipa_to_features(char)
        sequence_vectors.append(vector)
        
    return sequence_vectors
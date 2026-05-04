import pytest
from dcv.phonetics import ipa_to_features, parse_ipa_sequence

def test_ipa_to_features_consonants():
    """
    Validates that single IPA consonant characters map to their 
    multidimensional articulatory feature vectors (voicing, place, manner).
    """
    # /p/ - Voiceless bilabial plosive
    p_feat = ipa_to_features("p")
    assert p_feat is not None
    assert p_feat["type"] == "consonant"
    assert p_feat["voicing"] == "voiceless"
    assert p_feat["place"] == "bilabial"
    assert p_feat["manner"] == "plosive"

    # /m/ - Voiced bilabial nasal
    m_feat = ipa_to_features("m")
    assert m_feat["voicing"] == "voiced"
    assert m_feat["place"] == "bilabial"
    assert m_feat["manner"] == "nasal"

    # /s/ - Voiceless alveolar fricative
    s_feat = ipa_to_features("s")
    assert s_feat["voicing"] == "voiceless"
    assert s_feat["place"] == "alveolar"
    assert s_feat["manner"] == "fricative"

def test_ipa_to_features_vowels():
    """
    Validates that single IPA vowel characters map to their 
    specific vector dimensions (height, backness, roundedness).
    """
    # /a/ - Open front unrounded vowel
    a_feat = ipa_to_features("a")
    assert a_feat is not None
    assert a_feat["type"] == "vowel"
    assert a_feat["height"] == "open"
    assert a_feat["backness"] == "front"

def test_parse_ipa_sequence():
    """
    Validates that a full IPA transcription string (e.g., extracted from Kaikki)
    is correctly chunked into a sequence of feature vectors.
    """
    # Test the word "sun" (ignoring slashes/brackets if they are passed)
    # IPA: /sʌn/ or /sʊn/ - we'll test a basic /sun/ sequence for now
    sequence = parse_ipa_sequence("sun")
    
    assert len(sequence) == 3
    # Check first character 's'
    assert sequence[0]["manner"] == "fricative"
    assert sequence[0]["place"] == "alveolar"
    
    # Check last character 'n'
    assert sequence[2]["manner"] == "nasal"
    assert sequence[2]["place"] == "alveolar"

def test_unknown_character_handling():
    """
    Ensures that unrecognized symbols gracefully fallback to a neutral or 
    unknown vector state rather than crashing the pipeline.
    """
    unk_feat = ipa_to_features("?")
    assert unk_feat["type"] == "unknown"
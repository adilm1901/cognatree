import re
import json
import logging
from typing import List, Dict, Any

logger = logging.getLogger(__name__)

# ── Full IPA Consonant Map ────────────────────────────────────────────────────
# Format: char -> {voicing, place, manner}
IPA_CONSONANT_MAP = {
    # Bilabial
    "p": {"voicing": "voiceless", "place": "bilabial",       "manner": "plosive"},
    "b": {"voicing": "voiced",    "place": "bilabial",       "manner": "plosive"},
    "m": {"voicing": "voiced",    "place": "bilabial",       "manner": "nasal"},
    "ɸ": {"voicing": "voiceless", "place": "bilabial",       "manner": "fricative"},
    "β": {"voicing": "voiced",    "place": "bilabial",       "manner": "fricative"},
    "ʙ": {"voicing": "voiced",    "place": "bilabial",       "manner": "trill"},
    # Labiodental
    "f": {"voicing": "voiceless", "place": "labiodental",    "manner": "fricative"},
    "v": {"voicing": "voiced",    "place": "labiodental",    "manner": "fricative"},
    "ʋ": {"voicing": "voiced",    "place": "labiodental",    "manner": "approximant"},
    "ɱ": {"voicing": "voiced",    "place": "labiodental",    "manner": "nasal"},
    # Dental
    "θ": {"voicing": "voiceless", "place": "dental",         "manner": "fricative"},
    "ð": {"voicing": "voiced",    "place": "dental",         "manner": "fricative"},
    # Alveolar
    "t": {"voicing": "voiceless", "place": "alveolar",       "manner": "plosive"},
    "d": {"voicing": "voiced",    "place": "alveolar",       "manner": "plosive"},
    "n": {"voicing": "voiced",    "place": "alveolar",       "manner": "nasal"},
    "s": {"voicing": "voiceless", "place": "alveolar",       "manner": "fricative"},
    "z": {"voicing": "voiced",    "place": "alveolar",       "manner": "fricative"},
    "r": {"voicing": "voiced",    "place": "alveolar",       "manner": "trill"},
    "ɾ": {"voicing": "voiced",    "place": "alveolar",       "manner": "tap"},
    "l": {"voicing": "voiced",    "place": "alveolar",       "manner": "lateral"},
    "ɬ": {"voicing": "voiceless", "place": "alveolar",       "manner": "lateral_fricative"},
    "ɮ": {"voicing": "voiced",    "place": "alveolar",       "manner": "lateral_fricative"},
    # Postalveolar
    "ʃ": {"voicing": "voiceless", "place": "postalveolar",   "manner": "fricative"},
    "ʒ": {"voicing": "voiced",    "place": "postalveolar",   "manner": "fricative"},
    "ɹ": {"voicing": "voiced",    "place": "postalveolar",   "manner": "approximant"},
    # Retroflex
    "ʂ": {"voicing": "voiceless", "place": "retroflex",      "manner": "fricative"},
    "ʐ": {"voicing": "voiced",    "place": "retroflex",      "manner": "fricative"},
    "ɳ": {"voicing": "voiced",    "place": "retroflex",      "manner": "nasal"},
    "ɭ": {"voicing": "voiced",    "place": "retroflex",      "manner": "lateral"},
    "ɽ": {"voicing": "voiced",    "place": "retroflex",      "manner": "tap"},
    "ʈ": {"voicing": "voiceless", "place": "retroflex",      "manner": "plosive"},
    "ɖ": {"voicing": "voiced",    "place": "retroflex",      "manner": "plosive"},
    # Palatal
    "c": {"voicing": "voiceless", "place": "palatal",        "manner": "plosive"},
    "ɟ": {"voicing": "voiced",    "place": "palatal",        "manner": "plosive"},
    "ɲ": {"voicing": "voiced",    "place": "palatal",        "manner": "nasal"},
    "ç": {"voicing": "voiceless", "place": "palatal",        "manner": "fricative"},
    "ʝ": {"voicing": "voiced",    "place": "palatal",        "manner": "fricative"},
    "j": {"voicing": "voiced",    "place": "palatal",        "manner": "approximant"},
    "ʎ": {"voicing": "voiced",    "place": "palatal",        "manner": "lateral"},
    # Velar
    "k": {"voicing": "voiceless", "place": "velar",          "manner": "plosive"},
    "g": {"voicing": "voiced",    "place": "velar",          "manner": "plosive"},
    "ɡ": {"voicing": "voiced",    "place": "velar",          "manner": "plosive"},  # IPA g
    "ŋ": {"voicing": "voiced",    "place": "velar",          "manner": "nasal"},
    "x": {"voicing": "voiceless", "place": "velar",          "manner": "fricative"},
    "ɣ": {"voicing": "voiced",    "place": "velar",          "manner": "fricative"},
    "w": {"voicing": "voiced",    "place": "velar",          "manner": "approximant"},
    "ɰ": {"voicing": "voiced",    "place": "velar",          "manner": "approximant"},
    "ʟ": {"voicing": "voiced",    "place": "velar",          "manner": "lateral"},
    # Uvular
    "q": {"voicing": "voiceless", "place": "uvular",         "manner": "plosive"},
    "ɢ": {"voicing": "voiced",    "place": "uvular",         "manner": "plosive"},
    "ɴ": {"voicing": "voiced",    "place": "uvular",         "manner": "nasal"},
    "χ": {"voicing": "voiceless", "place": "uvular",         "manner": "fricative"},
    "ʁ": {"voicing": "voiced",    "place": "uvular",         "manner": "fricative"},
    "ʀ": {"voicing": "voiced",    "place": "uvular",         "manner": "trill"},
    # Pharyngeal
    "ħ": {"voicing": "voiceless", "place": "pharyngeal",     "manner": "fricative"},
    "ʕ": {"voicing": "voiced",    "place": "pharyngeal",     "manner": "fricative"},
    # Glottal
    "h": {"voicing": "voiceless", "place": "glottal",        "manner": "fricative"},
    "ɦ": {"voicing": "voiced",    "place": "glottal",        "manner": "fricative"},
    "ʔ": {"voicing": "voiceless", "place": "glottal",        "manner": "plosive"},
    # Affricates (treated as single units)
    "ʧ": {"voicing": "voiceless", "place": "postalveolar",   "manner": "affricate"},
    "ʤ": {"voicing": "voiced",    "place": "postalveolar",   "manner": "affricate"},
    "ʦ": {"voicing": "voiceless", "place": "alveolar",       "manner": "affricate"},
    "ʣ": {"voicing": "voiced",    "place": "alveolar",       "manner": "affricate"},
}

# ── Full IPA Vowel Map ────────────────────────────────────────────────────────
# Format: char -> {height, backness, roundedness}
IPA_VOWEL_MAP = {
    # Close
    "i": {"height": "close",      "backness": "front",       "roundedness": "unrounded"},
    "y": {"height": "close",      "backness": "front",       "roundedness": "rounded"},
    "ɨ": {"height": "close",      "backness": "central",     "roundedness": "unrounded"},
    "ʉ": {"height": "close",      "backness": "central",     "roundedness": "rounded"},
    "ɯ": {"height": "close",      "backness": "back",        "roundedness": "unrounded"},
    "u": {"height": "close",      "backness": "back",        "roundedness": "rounded"},
    # Near-close
    "ɪ": {"height": "near-close", "backness": "front",       "roundedness": "unrounded"},
    "ʏ": {"height": "near-close", "backness": "front",       "roundedness": "rounded"},
    "ʊ": {"height": "near-close", "backness": "back",        "roundedness": "rounded"},
    # Close-mid
    "e": {"height": "close-mid",  "backness": "front",       "roundedness": "unrounded"},
    "ø": {"height": "close-mid",  "backness": "front",       "roundedness": "rounded"},
    "ɘ": {"height": "close-mid",  "backness": "central",     "roundedness": "unrounded"},
    "ɵ": {"height": "close-mid",  "backness": "central",     "roundedness": "rounded"},
    "ɤ": {"height": "close-mid",  "backness": "back",        "roundedness": "unrounded"},
    "o": {"height": "close-mid",  "backness": "back",        "roundedness": "rounded"},
    # Mid
    "e̞": {"height": "mid",        "backness": "front",       "roundedness": "unrounded"},
    "ə": {"height": "mid",        "backness": "central",     "roundedness": "unrounded"},
    # Open-mid
    "ɛ": {"height": "open-mid",   "backness": "front",       "roundedness": "unrounded"},
    "œ": {"height": "open-mid",   "backness": "front",       "roundedness": "rounded"},
    "ɜ": {"height": "open-mid",   "backness": "central",     "roundedness": "unrounded"},
    "ɞ": {"height": "open-mid",   "backness": "central",     "roundedness": "rounded"},
    "ʌ": {"height": "open-mid",   "backness": "back",        "roundedness": "unrounded"},
    "ɔ": {"height": "open-mid",   "backness": "back",        "roundedness": "rounded"},
    # Near-open
    "æ": {"height": "near-open",  "backness": "front",       "roundedness": "unrounded"},
    "ɐ": {"height": "near-open",  "backness": "central",     "roundedness": "unrounded"},
    # Open
    "a": {"height": "open",       "backness": "front",       "roundedness": "unrounded"},
    "ɶ": {"height": "open",       "backness": "front",       "roundedness": "rounded"},
    "ä": {"height": "open",       "backness": "central",     "roundedness": "unrounded"},
    "ɑ": {"height": "open",       "backness": "back",        "roundedness": "unrounded"},
    "ɒ": {"height": "open",       "backness": "back",        "roundedness": "rounded"},
}

# ── Multi-character IPA digraphs (checked before single chars) ────────────────
IPA_DIGRAPH_MAP = {
    "t͡ʃ": {"voicing": "voiceless", "place": "postalveolar", "manner": "affricate"},
    "d͡ʒ": {"voicing": "voiced",    "place": "postalveolar", "manner": "affricate"},
    "t͡s": {"voicing": "voiceless", "place": "alveolar",     "manner": "affricate"},
    "d͡z": {"voicing": "voiced",    "place": "alveolar",     "manner": "affricate"},
    "t͡ɕ": {"voicing": "voiceless", "place": "palatal",      "manner": "affricate"},
    "d͡ʑ": {"voicing": "voiced",    "place": "palatal",      "manner": "affricate"},
    "tʃ":  {"voicing": "voiceless", "place": "postalveolar", "manner": "affricate"},
    "dʒ":  {"voicing": "voiced",    "place": "postalveolar", "manner": "affricate"},
}

# Characters to skip entirely (stress marks, length marks, tone marks, brackets)
SKIP_CHARS = set("ˈˌːˑ.‿͜͡(),-–— \t\u200b\u0361")


def ipa_to_features(char: str) -> Dict[str, str]:
    """Converts a single IPA character to its articulatory feature vector."""
    if char in IPA_CONSONANT_MAP:
        return {"type": "consonant", **IPA_CONSONANT_MAP[char]}
    if char in IPA_VOWEL_MAP:
        return {"type": "vowel", **IPA_VOWEL_MAP[char]}
    return {"type": "unknown"}


def parse_ipa_sequence(ipa_str: str) -> List[Dict[str, Any]]:
    """
    Parses a full IPA string into a list of articulatory feature vectors.
    Handles digraphs, diacritics, and suprasegmentals correctly.
    Returns an empty list if the string is empty or produces no known phonemes.
    """
    if not ipa_str:
        return []

    # Strip brackets and slashes: /sʌn/ or [sʌn] -> sʌn
    clean = re.sub(r'[/\[\]]', '', ipa_str).strip()

    vectors = []
    i = 0
    while i < len(clean):
        # Skip suprasegmentals and whitespace
        if clean[i] in SKIP_CHARS:
            i += 1
            continue

        # Check digraphs first (2-char and 3-char with tie bars)
        matched = False
        for length in (3, 2):
            chunk = clean[i:i + length]
            if chunk in IPA_DIGRAPH_MAP:
                vectors.append({"type": "consonant", **IPA_DIGRAPH_MAP[chunk]})
                i += length
                matched = True
                break

        if not matched:
            vec = ipa_to_features(clean[i])
            if vec["type"] != "unknown":
                vectors.append(vec)
            # Skip unknowns silently — diacritics, tone letters, etc.
            i += 1

    return vectors


def ipa_sequence_to_json(ipa_str: str) -> str:
    """
    Convenience wrapper that returns the feature vector list as a JSON string,
    ready to be stored as a Neo4j node property.
    Returns None if no valid phonemes were parsed.
    """
    vectors = parse_ipa_sequence(ipa_str)
    if not vectors:
        return None
    return json.dumps(vectors)
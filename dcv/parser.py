import re

def extract_lineage_for_word(wikitext: str) -> list[dict]:
    """
    Extracts flat lineage data from raw Wiktionary wikitext.
    Targets only: inh, bor, der, cog
    """
    lineage = []
    
    # Regex finds: {{ followed by inh, bor, der, or cog, followed by | and everything inside }}
    pattern = r"\{\{(inh|bor|der|cog)\|([^\}]+)\}\}"
    matches = re.findall(pattern, wikitext)

    for match in matches:
        rel_type = match[0]  # e.g., 'inh'
        params_str = match[1] # e.g., 'en|enm|sonne' or 'en|ine-pro||*sh₂wen-'
        
        # Split the parameters by the pipe character
        raw_params = params_str.split('|')
        
        # Clean the parameters:
        # 1. Ignore named arguments like 't=sun' or 'tr=svàr'
        # 2. Ignore empty strings caused by double pipes '||'
        clean_params = [p for p in raw_params if "=" not in p and p.strip() != ""]
        
        if len(clean_params) >= 2:
            # The word itself is almost always the LAST item in the cleaned list
            term = clean_params[-1]
            
            lineage.append({
                "term": term,
                "type": rel_type
            })

    return lineage
if __name__ == "__main__":
    import json

    # A snippet of the exact raw text we just scraped for "sun"
    test_wikitext = """
    ===Etymology 1===
    From {{inh|en|enm|sonne}}, {{m|enm|sunne}}, from {{inh|en|ang|sunne}}, from {{inh|en|gmw-pro|*sunnā}}, from {{inh|en|gem-pro|*sunnǭ}}, from [[heteroclitic]] [[inanimate]] {{inh|en|ine-pro||*sh₂wen-}}, oblique of {{der|en|ine-pro|*sóh₂wl̥|t=sun}}. See also {{cog|stq|Sunne}},  {{cog|fy|sinne}}, {{cog|nds-de|Sünn}}, {{cog|nl|zon}}, {{cog|de|Sonne}}, {{cog|is|sunna}}; outside of Germanic, {{cog|cy|huan}}
    """

    print("--- Running Parser Test ---")
    result = extract_lineage_for_word(test_wikitext)
    
    # Print it formatted like our API contract expects
    print(json.dumps(result, indent=2, ensure_ascii=False))
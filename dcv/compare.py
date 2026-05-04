from dcv.scraper import fetch_page_raw
from dcv.parser import extract_lineage_for_word

def common_ancestors(word1: str, word2: str) -> set[str]:
    w1 = fetch_page_raw(word1) or ""
    w2 = fetch_page_raw(word2) or ""

    lin1 = set(extract_lineage_for_word(w1))
    lin2 = set(extract_lineage_for_word(w2))

    return lin1.intersection(lin2)\


if __name__ == "__main__":
    a = "sun"
    b = "Sunday"
    common = common_ancestors(a, b)

    print(f"{a} lineage:", common_ancestors(a, a))  # quick sanity
    print(f"Common ancestors between {a} and {b}:", common)

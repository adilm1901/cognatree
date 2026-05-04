import requests

WIKI_URL = "https://en.wiktionary.org/w/api.php"

HEADERS = {
    # Etymology Comparison Tool
    "User-Agent": "CognaTree/0.1 (University of Liverpool student project; contact: adil.moh01@gmail.com)"
}


def fetch_page_raw(word: str) -> str | None:
    """
    Fetch the raw Wiktionary wikitext for a given English word.
    Returns the page text as a string, or None if not found.
    """
    params = {
        "action": "query",
        "format": "json",
        "prop": "revisions",
        "rvslots": "main",
        "rvprop": "content",
        "titles": word,
    }

    response = requests.get(WIKI_URL, params=params, headers=HEADERS)
    # This will raise an error for 4xx/5xx responses
    response.raise_for_status()
    data = response.json()

    pages = data.get("query", {}).get("pages", {})
    if not pages:
        return None

    page = next(iter(pages.values()))
    if "missing" in page:
        return None

    revisions = page.get("revisions", [])
    if not revisions:
        return None

    content = revisions[0].get("slots", {}).get("main", {}).get("*")
    if content is None:
        content = revisions[0].get("*")

    return content


if __name__ == "__main__":
    # Quick manual test
    try:
        text = fetch_page_raw("sun")
    except requests.HTTPError as e:
        print("HTTP error:", e)
    else:
        if text is None:
            print("No page found.")
        else:
            print(text[:1000])

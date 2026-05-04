from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from dcv.database import db_conn # Assuming your Neo4j connection is imported here

app = FastAPI(title="CognaTree API")

# Enable CORS so your React app (localhost:5173) can talk to FastAPI (localhost:8000)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
@app.get("/api/compare/{lang1}/{word1}/{lang2}/{word2}")
def compare_words(lang1: str, word1: str, lang2: str, word2: str):
    """
    Retrieves the Lowest Common Ancestor (LCA) graph for two diachronic chains.
    Returns a standardized JSON graph object maintaining the strict API contract.
    """
    uid1 = f"{lang1}::{word1}"
    uid2 = f"{lang2}::{word2}"

    # Wrapper function for the Neo4j transaction
    def fetch_lca(tx):
        return get_lowest_common_ancestor(tx, uid1, uid2)

    try:
        # Execute the read transaction
        # (Adjust 'execute_read' if your db_conn wrapper uses a different method name)
        with db_conn.driver.session() as session:
            raw_edges = session.execute_read(fetch_lca)
        
        if not raw_edges:
            raise HTTPException(status_code=404, detail="No shared historical ancestry found in the current graph.")

        # Transform raw edge rows into a deduplicated Nodes/Links JSON structure
        nodes_dict = {}
        links = []

        for edge in raw_edges:
            # Deduplicate Source Node
            nodes_dict[edge["source_id"]] = {
                "id": edge["source_id"],
                "word": edge["source_word"],
                "lang": edge["source_lang"]
            }
            # Deduplicate Target Node
            nodes_dict[edge["target_id"]] = {
                "id": edge["target_id"],
                "word": edge["target_word"],
                "lang": edge["target_lang"]
            }
            
            # Append Link with Auditability payload
            links.append({
                "source": edge["source_id"],
                "target": edge["target_id"],
                "label": edge["edge_type"],
                "template": edge["template_json"]
            })

        return {
            "nodes": list(nodes_dict.values()), 
            "links": links
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    
@app.get("/api/ancestry/{lang}/{word}")
def get_word_ancestry(lang: str, word: str):
    """
    Retrieves the diachronic ancestry chain for a given word.
    Adheres strictly to the API contract by returning node metadata 
    and the exact Wiktionary template JSON for edge auditability.
    """
    query = """
    // Traverse INBOUND edges (from Ancestor down to the Start word) up to 5 hops deep
    MATCH path = (start:WordNode {word: $word, lang_code: $lang})<-[:VERTICAL_EDGE|LATERAL_EDGE|MORPHOLOGICAL_EDGE*1..5]-(ancestor)
    
    // Unpack the paths into individual relationships
    UNWIND relationships(path) AS rel
    WITH start, ancestor, rel, startNode(rel) AS src, endNode(rel) AS tgt
    
    RETURN 
        src.uid AS source_id, src.word AS source_word, src.lang_code AS source_lang,
        tgt.uid AS target_id, tgt.word AS target_word, tgt.lang_code AS target_lang,
        type(rel) AS edge_type, rel.template_json AS template_json
    """

    
    # Using your existing query method
    results = db_conn.query(query, parameters={"word": word, "lang": lang})
    
    if not results:
        raise HTTPException(status_code=404, detail="No documented ancestry found in the DV graph.")

    # Format the data for react-force-graph-2d (requires 'nodes' and 'links' arrays)
    nodes_dict = {}
    links = []

    for record in results:
        # Deduplicate nodes
        nodes_dict[record["source_id"]] = {"id": record["source_id"], "word": record["source_word"], "lang": record["source_lang"]}
        nodes_dict[record["target_id"]] = {"id": record["target_id"], "word": record["target_word"], "lang": record["target_lang"]}
        
        # Create links with audit metadata
        links.append({
            "source": record["source_id"],
            "target": record["target_id"],
            "label": record["edge_type"],
            "template": record["template_json"]
        })

    return {
        "nodes": list(nodes_dict.values()),
        "links": links
    }
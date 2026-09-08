from fastapi import FastAPI, HTTPException
from dcv.queries import get_lowest_common_ancestor, get_word_senses, get_lca_by_uid, get_ancestry_by_uid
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
from fastapi import Query

def format_edges_as_graph(raw_edges):
    """Transform Cypher edge rows into the standard {nodes, links} graph payload."""
    nodes_dict = {}
    links = []

    for edge in raw_edges:
        nodes_dict[edge["source_id"]] = {
            "id": edge["source_id"], "word": edge["source_word"], "lang": edge["source_lang"]
        }
        nodes_dict[edge["target_id"]] = {
            "id": edge["target_id"], "word": edge["target_word"], "lang": edge["target_lang"]
        }
        links.append({
            "source": edge["source_id"], "target": edge["target_id"],
            "label": edge["edge_type"], "template": edge["template_json"]
        })

    return {"nodes": list(nodes_dict.values()), "links": links}


# Notice we use Query parameters here instead of path variables
@app.get("/api/compare/by-uid")
def compare_words_by_uid(uid1: str = Query(...), uid2: str = Query(...)):
    """
    Retrieves the LCA graph using exact, disambiguated WordNet UIDs.
    """
    try:
        with db_conn.driver.session() as session:
            # We need to update our Cypher query to accept these two precise UIDs
            raw_edges = session.execute_read(get_lca_by_uid, uid1, uid2)
        
        if not raw_edges:
            raise HTTPException(status_code=404, detail="No shared historical ancestry found between these specific meanings.")

        nodes_dict = {}
        links = []

        for edge in raw_edges:
            nodes_dict[edge["source_id"]] = {
                "id": edge["source_id"], "word": edge["source_word"], "lang": edge["source_lang"]
            }
            nodes_dict[edge["target_id"]] = {
                "id": edge["target_id"], "word": edge["target_word"], "lang": edge["target_lang"]
            }
            links.append({
                "source": edge["source_id"], "target": edge["target_id"],
                "label": edge["edge_type"], "template": edge["template_json"]
            })

        return {"nodes": list(nodes_dict.values()), "links": links}

    except Exception as e:
        if isinstance(e, HTTPException):
            raise e
        raise HTTPException(status_code=500, detail=str(e))
@app.get("/api/senses/{lang}/{word}")
def fetch_senses(lang: str, word: str):
    """
    Returns all available definitions (senses) for a given word to resolve polysemy.
    """
    try:
        with db_conn.driver.session() as session:
            senses = session.execute_read(get_word_senses, lang, word)
        
        if not senses:
            raise HTTPException(status_code=404, detail="Word not found in database.")
            
        return {"senses": senses}
    except Exception as e:
        if isinstance(e, HTTPException):
            raise e
        raise HTTPException(status_code=500, detail=str(e))
    
@app.get("/api/compare/{lang1}/{word1}/{lang2}/{word2}")
def compare_words(lang1: str, word1: str, lang2: str, word2: str):
    """
    Retrieves the LCA graph using case-insensitive parameters.
    """
    try:
        with db_conn.driver.session() as session:
            # THE FIX IS HERE: We pass all 4 variables explicitly to the database function
            raw_edges = session.execute_read(
                get_lowest_common_ancestor, lang1, word1, lang2, word2
            )
        
        if not raw_edges:
            raise HTTPException(status_code=404, detail="No shared historical ancestry found. Chains do not intersect.")

        # Transform raw edge rows into the standardized React payload
        nodes_dict = {}
        links = []

        for edge in raw_edges:
            nodes_dict[edge["source_id"]] = {
                "id": edge["source_id"], "word": edge["source_word"], "lang": edge["source_lang"]
            }
            nodes_dict[edge["target_id"]] = {
                "id": edge["target_id"], "word": edge["target_word"], "lang": edge["target_lang"]
            }
            links.append({
                "source": edge["source_id"], "target": edge["target_id"],
                "label": edge["edge_type"], "template": edge["template_json"]
            })

        return {"nodes": list(nodes_dict.values()), "links": links}

    except Exception as e:
        # If it's already an HTTPException (like our 404), raise it cleanly
        if isinstance(e, HTTPException):
            raise e
        # Otherwise, wrap the raw Python error in a 500
        raise HTTPException(status_code=500, detail=str(e))
    

@app.get("/api/ancestry/by-uid")
def get_word_ancestry_by_uid(uid: str = Query(...)):
    """
    Retrieves the diachronic ancestry chain for one exact, sense-disambiguated word node.
    This supports the frontend's single-word mode while preserving the dual comparison mode.
    """
    try:
        with db_conn.driver.session() as session:
            raw_edges = session.execute_read(get_ancestry_by_uid, uid)

        if not raw_edges:
            raise HTTPException(status_code=404, detail="No documented ancestry found in the DV graph.")

        return format_edges_as_graph(raw_edges)

    except Exception as e:
        if isinstance(e, HTTPException):
            raise e
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/ancestry/{lang}/{word}")
def get_word_ancestry(lang: str, word: str):
    """
    Retrieves the diachronic ancestry chain for a given word.
    Adheres strictly to the API contract by returning node metadata 
    and the exact Wiktionary template JSON for edge auditability.
    """
    query = """
    // 1. Find the starting node using case-insensitive matching
    MATCH (start:WordNode) 
    WHERE start.lang_code = $lang AND toLower(start.word) = toLower($word)
    
    // 2. Traverse INBOUND edges (from Ancestor down to the Start word) up to 5 hops deep
    MATCH path = (start)<-[:VERTICAL_EDGE|LATERAL_EDGE|MORPHOLOGICAL_EDGE*1..20]-(ancestor)
    
    // 3. Unpack the paths into individual relationships
    UNWIND relationships(path) AS rel
    WITH start, ancestor, rel, startNode(rel) AS src, endNode(rel) AS tgt
    
    // 4. Return the deterministic payload containing Wiktionary source audits
    RETURN DISTINCT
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

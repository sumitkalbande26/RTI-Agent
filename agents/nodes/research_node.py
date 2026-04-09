from agents.state import AgentState
from rag.qdrant_store import search_query as qdrant_search
from neo4j import GraphDatabase
from dotenv import load_dotenv
import os

load_dotenv()

# --- Neo4j setup only --- (Qdrant qdrant_store.py handle karta hai)
neo4j_driver = GraphDatabase.driver(
    os.getenv("NEO4J_URI"),
    auth=(os.getenv("NEO4J_USER"), os.getenv("NEO4J_PASS"))
)


def search_qdrant(query: str, category: str, top_k: int = 3) -> list:
    """Qdrant mein similar RTI content dhundho — OpenAI embeddings use karta hai."""
    try:
        results = qdrant_search(query, k=top_k)

        normalized = []
        for r in results:
            normalized.append({
                "score": 0.8,
                "payload": {
                    "text":     r.page_content,
                    "source":   r.metadata.get("source", "RTI Act 2005"),
                    "page":     str(r.metadata.get("page_label", "")),
                    "category": category,
                }
            })
        return normalized

    except Exception as e:
        print(f"Qdrant error: {e}")
        return []


def search_neo4j(category: str) -> dict:
    """Neo4j se relevant RTI sections aur PIO details dhundho."""
    try:
        with neo4j_driver.session() as session:

            # Sabhi sections lo
            result = session.run("""
                MATCH (a:Act {name: "RTI Act 2005"})-[:HAS]->(s:Section)
                RETURN s.number AS number,
                       s.title  AS title,
                       s.simple_text AS simple
                ORDER BY s.number
            """)
            sections = [r["number"] for r in result]

            # Department + PIO details
            dept_result = session.run("""
                MATCH (d:Department {category: $cat})-[:HAS_PIO]->(p:PIO)
                RETURN d.name          AS dept_name,
                       p.designation   AS pio_designation,
                       p.address       AS pio_address,
                       p.email         AS pio_email
                LIMIT 1
            """, cat=category)

            dept_data = {}
            record = dept_result.single()
            if record:
                dept_data = {
                    "dept_name":       record["dept_name"],
                    "pio_designation": record["pio_designation"],
                    "pio_address":     record["pio_address"],
                    "pio_email":       record["pio_email"],
                }

        return {"sections": sections, "department": dept_data}

    except Exception as e:
        print(f"Neo4j error: {e}")
        return {
            "sections":   ["S.6", "S.7", "S.19", "S.20"],
            "department": {}
        }


def research_node(state: AgentState) -> AgentState:
    """Qdrant + Neo4j dono se parallel research karo."""
    category    = state.get("rti_category", "general")
    info_sought = state.get("information_sought", state["user_query"])

    print(f"Researching: category={category}")

    # Step 1 — Qdrant semantic search
    qdrant_results = search_qdrant(info_sought, category)
    print(f"Qdrant: {len(qdrant_results)} results found")

    # Step 2 — Neo4j structured search
    neo4j_results = search_neo4j(category)
    print(f"Neo4j: {len(neo4j_results['sections'])} sections found")

    # Step 3 — Citations extract karo
    citations = [
        r["payload"].get("source", "RTI Act 2005")
        for r in qdrant_results
        if r.get("payload")
    ]

    # Step 4 — PIO details
    dept        = neo4j_results.get("department", {})
    pio_name    = dept.get("pio_designation", "The Public Information Officer")
    pio_address = dept.get("pio_address") or state.get("target_department", "")

    return {
        **state,
        "retrieved_orders":       qdrant_results,
        "relevant_sections":      neo4j_results.get("sections", ["S.6", "S.7"]),
        "similar_case_citations": citations[:3],
        "pio_name":               pio_name,
        "pio_address":            pio_address,
    }
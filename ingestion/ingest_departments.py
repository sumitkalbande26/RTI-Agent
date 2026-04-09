from neo4j import GraphDatabase
from dotenv import load_dotenv
import os
import json

load_dotenv()


URI      = os.getenv("NEO4J_URI")
USERNAME = os.getenv("NEO4J_USERNAME")
PASSWORD = os.getenv("NEO4J_PASSWORD")

driver = GraphDatabase.driver(URI, auth=(USERNAME, PASSWORD))

with driver.session() as session:
    print(session.run("RETURN 1").single())

def load_departments():
    with open("data/departments.json") as f:
        departments = json.load(f)

    with driver.session() as session:
        for d in departments:

            # 1️⃣ Department Node
            session.run("""
            MERGE (d:Department {id: $id})
            SET d.name = $name,
                d.category = $category,
                d.city = $city,
                d.state = $state
            """,
            id=d["id"],
            name=d["department_name"],
            category=d["category"],
            city=d["city"],
            state=d["state"]
            )

            # 2️⃣ PIO Node
            session.run("""
            MATCH (d:Department {id: $id})
            MERGE (p:PIO {designation: $designation})
            SET p.phone = $phone,
                p.email = $email
            MERGE (d)-[:HAS_PIO]->(p)
            """,
            id=d["id"],
            designation=d["pio"]["designation"],
            phone=d["pio"].get("phone",""),
            email=d["pio"].get("email","")
            )

            # 3️⃣ Address Node
            session.run("""
            MATCH (d:Department {id: $id})-[:HAS_PIO]->(p)
            MERGE (a:Address {full: $address})
            MERGE (p)-[:LOCATED_AT]->(a)
            """,
            id=d["id"],
            address=d["pio"]["address"]
            )

            # 4️⃣ Subcategories (VERY IMPORTANT)
            for sub in d["sub_categories"]:
                session.run("""
                MERGE (sc:SubCategory {name: $sub})
                MATCH (d:Department {id: $id})
                MERGE (d)-[:HANDLES]->(sc)
                """,
                sub=sub,
                id=d["id"]
                )

    print("✅ Departments data added to Neo4j successfully!")

# Run
if __name__ == "__main__":
    load_departments()
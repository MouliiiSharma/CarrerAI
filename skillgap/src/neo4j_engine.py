# skillgap/src/neo4j_engine.py
"""
Neo4j Graph Database Engine — CareerAI
----------------------------------------
Manages the live graph database representation of:
    (Skill)-[:PREREQUISITE_FOR]->(Skill)
    (JobRole)-[:REQUIRES]->(Skill)
    (JobRole)-[:PREFERS]->(Skill)

Supports:
    - Direct prerequisite lookups
    - Transitive multi-hop prerequisite learning chains (Topological traversal)
    - Automated Cypher schema seeding
    - Fallback in-memory DAG for offline execution

Environment configuration:
    NEO4J_URI:       bolt://localhost:7687  (or neo4j+s://... for Aura)
    NEO4J_USER:      neo4j
    NEO4J_PASSWORD:  password
"""

import os
from typing import List, Dict, Any, Optional, Set

try:
    from neo4j import GraphDatabase, exceptions as neo4j_exceptions
    _NEO4J_INSTALLED = True
except ImportError:
    _NEO4J_INSTALLED = False

NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "password")

_DRIVER = None


def get_neo4j_driver():
    """Returns a singleton Neo4j driver or None if connection fails."""
    global _DRIVER
    if not _NEO4J_INSTALLED:
        return None
    if _DRIVER is not None:
        return _DRIVER

    try:
        driver = GraphDatabase.driver(
            NEO4J_URI,
            auth=(NEO4J_USER, NEO4J_PASSWORD),
            connection_timeout=3.0,
            max_connection_lifetime=60,
        )
        driver.verify_connectivity()
        print(f"[Neo4j] Connected to graph database at {NEO4J_URI}")
        _DRIVER = driver
        return _DRIVER
    except Exception as e:
        print(f"[Neo4j] Live database offline at {NEO4J_URI} ({e}). Using graph ontology fallback.")
        return None


# ── Canonical Graph Prerequisite Ontology (All 22 Roles) ──────────────────────
PREREQUISITE_GRAPH: Dict[str, List[str]] = {
    # Data Science & AI
    "Machine Learning": ["Python", "Statistics", "Linear Algebra"],
    "Deep Learning": ["Machine Learning", "PyTorch", "TensorFlow"],
    "NLP": ["Python", "Machine Learning", "spaCy", "Text Preprocessing"],
    "Computer Vision": ["Python", "Deep Learning", "OpenCV"],
    "Generative AI": ["Deep Learning", "Transformers", "Python"],
    "LLMs": ["NLP", "Transformers", "PyTorch"],
    "MLOps": ["Docker", "Machine Learning", "FastAPI", "CI/CD"],
    "Data Engineering": ["SQL", "Python", "Data Warehousing", "ETL"],
    "Big Data": ["SQL", "Java", "Hadoop", "Spark"],
    "Statistics": ["Mathematics", "Probability"],
    "Scikit-learn": ["Python", "NumPy", "Pandas"],
    "TensorFlow": ["Python", "Linear Algebra", "Machine Learning"],
    "PyTorch": ["Python", "Linear Algebra", "Machine Learning"],

    # Web & Full Stack
    "React": ["JavaScript", "HTML", "CSS"],
    "Next.js": ["React", "JavaScript", "TypeScript"],
    "Angular": ["TypeScript", "JavaScript", "HTML", "CSS"],
    "Vue.js": ["JavaScript", "HTML", "CSS"],
    "Node.js": ["JavaScript", "Asynchronous Programming"],
    "Express.js": ["Node.js", "REST APIs"],
    "Django": ["Python", "SQL", "HTML", "REST APIs"],
    "FastAPI": ["Python", "REST APIs", "Pydantic"],
    "Flask": ["Python", "REST APIs"],
    "Spring Boot": ["Java", "OOP", "SQL", "REST APIs"],
    "GraphQL": ["REST APIs", "JSON"],
    "Microservices": ["Docker", "REST APIs", "Database Design"],

    # Cloud & DevOps
    "Docker": ["Linux Basics", "Shell Scripting"],
    "Kubernetes": ["Docker", "Linux", "Networking"],
    "Terraform": ["Cloud Computing", "Infrastructure as Code", "Networking"],
    "AWS": ["Linux", "Networking", "Cloud Computing"],
    "GCP": ["Linux", "Networking", "Cloud Computing"],
    "Azure": ["Linux", "Networking", "Cloud Computing"],
    "CI/CD": ["Git", "Shell Scripting", "Testing"],
    "Jenkins": ["CI/CD", "Linux"],

    # Mobile Development
    "Flutter": ["Dart", "OOP", "Mobile Architecture"],
    "React Native": ["React", "JavaScript"],
    "Android Development": ["Kotlin", "Java", "Android SDK"],
    "iOS Development": ["Swift", "iOS SDK"],

    # Cybersecurity & Infrastructure
    "Penetration Testing": ["Networking", "Linux", "Cybersecurity Basics"],
    "Ethical Hacking": ["Linux", "Networking", "TCP/IP"],
    "SIEM": ["Log Analysis", "Cybersecurity Basics", "Networking"],
    "SOC Operations": ["SIEM", "Incident Response", "Networking"],
    "Network Security": ["TCP/IP", "Firewalls", "Networking"],

    # Databases
    "PostgreSQL": ["SQL Basics", "Database Design"],
    "MongoDB": ["JSON", "NoSQL Concepts"],
    "Redis": ["Caching Concepts", "Data Structures"],
}


def query_skill_prerequisites(skill: str) -> Dict[str, Any]:
    """Finds immediate prerequisite skills for a given target skill."""
    driver = get_neo4j_driver()
    if driver is not None:
        try:
            query = """
            MATCH (p:Skill)-[:PREREQUISITE_FOR]->(s:Skill)
            WHERE toLower(s.name) = toLower($skill)
            RETURN p.name AS prerequisite
            """
            with driver.session() as session:
                result = session.run(query, skill=skill)
                prereqs = [record["prerequisite"] for record in result]
                if prereqs:
                    return {
                        "skill": skill,
                        "prerequisites": prereqs,
                        "source": "Neo4j Graph Database (Cypher)",
                    }
        except Exception as e:
            print(f"[Neo4j] Cypher query error: {e}. Falling back to ontology.")

    # In-memory graph ontology fallback (case-insensitive)
    found_key = next((k for k in PREREQUISITE_GRAPH if k.lower() == skill.lower()), None)
    prereqs = PREREQUISITE_GRAPH.get(found_key, []) if found_key else []
    return {
        "skill": skill,
        "prerequisites": prereqs,
        "source": "CareerAI Graph Ontology DAG (Neo4j-Ready)",
    }


def get_full_prerequisite_chain(target_skill: str) -> List[Dict[str, Any]]:
    """
    Computes a multi-tier topological prerequisite learning chain.
    Example: MLOps -> [Linux, Docker, Python, Machine Learning, FastAPI, CI/CD]
    Ordered from foundational skills (Tier 1) to target skill (Tier 3).
    """
    driver = get_neo4j_driver()
    if driver is not None:
        try:
            query = """
            MATCH path = (p:Skill)-[:PREREQUISITE_FOR*1..3]->(s:Skill)
            WHERE toLower(s.name) = toLower($skill)
            UNWIND nodes(path) AS node
            RETURN DISTINCT node.name AS skill, length(path) AS depth
            ORDER BY depth DESC
            """
            with driver.session() as session:
                res = session.run(query, skill=target_skill)
                chain = []
                for rec in res:
                    chain.append({
                        "skill": rec["skill"],
                        "tier": "Foundational" if rec["depth"] > 1 else "Direct Dependency",
                    })
                if chain:
                    return chain
        except Exception as e:
            print(f"[Neo4j] Chain traversal error: {e}")

    # In-memory recursive DAG traversal
    visited: Set[str] = set()
    order: List[Dict[str, Any]] = []

    def dfs(current: str, depth: int):
        matched_key = next((k for k in PREREQUISITE_GRAPH if k.lower() == current.lower()), None)
        if matched_key and matched_key in PREREQUISITE_GRAPH:
            for prereq in PREREQUISITE_GRAPH[matched_key]:
                if prereq.lower() not in visited:
                    visited.add(prereq.lower())
                    dfs(prereq, depth + 1)
                    tier_label = "Foundational" if depth >= 1 else "Direct Prerequisite"
                    order.append({"skill": prereq, "tier": tier_label, "depth": depth + 1})

    dfs(target_skill, 0)
    order.append({"skill": target_skill, "tier": "Target Skill", "depth": 0})
    return order


def seed_graph_database() -> Dict[str, Any]:
    """Executes Cypher MERGE queries to seed the prerequisite graph into Neo4j."""
    driver = get_neo4j_driver()
    if driver is None:
        return {
            "status": "offline",
            "message": f"Could not connect to Neo4j at {NEO4J_URI}. Start Neo4j server or provide NEO4J_URI/USER/PASSWORD.",
            "seeded_nodes": 0,
        }

    cypher = """
    UNWIND $pairs AS pair
    MERGE (p:Skill {name: pair.prereq})
    MERGE (s:Skill {name: pair.skill})
    MERGE (p)-[:PREREQUISITE_FOR]->(s)
    RETURN count(*) as total
    """

    pairs = []
    for skill, prereq_list in PREREQUISITE_GRAPH.items():
        for p in prereq_list:
            pairs.append({"skill": skill, "prereq": p})

    try:
        with driver.session() as session:
            result = session.run(cypher, pairs=pairs)
            count = result.single()["total"]
            return {
                "status": "success",
                "message": f"Seeded {count} prerequisite relationships in Neo4j.",
                "relationships_count": count,
            }
    except Exception as e:
        return {"status": "error", "message": str(e)}

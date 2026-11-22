"""
Vajra-OT — Database & Neo4j Connectivity Verification Script

Safely tests connections to:
  1. PostgreSQL / TimescaleDB (relational & time-series storage)
  2. Neo4j Graph Database (attack path & topology graphs)

Features:
  - Reads credentials safely from .env (with fallback to defaults)
  - Non-destructive: checks connection, measures latency, inspects schema/nodes
  - Graceful handling: informs user if drivers or services are missing without crashing
  - Returns clear diagnostic report
"""

import os
import sys
import time
from typing import Dict, Any

# Ensure project root is in sys.path
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(PROJECT_ROOT)


def load_env_variables() -> Dict[str, str]:
    """Parse .env file manually if python-dotenv is not installed."""
    env_path = os.path.join(PROJECT_ROOT, ".env")
    env_vars = {}
    if os.path.exists(env_path):
        with open(env_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, val = line.split("=", 1)
                    env_vars[key.strip()] = val.strip().strip('"').strip("'")
    return env_vars


ENV = load_env_variables()


def test_postgresql() -> Dict[str, Any]:
    """Test connection to PostgreSQL / TimescaleDB safely."""
    host = os.getenv("POSTGRES_HOST", ENV.get("POSTGRES_HOST", "127.0.0.1"))
    port = int(os.getenv("POSTGRES_PORT", ENV.get("POSTGRES_PORT", 5433)))
    db_name = os.getenv("POSTGRES_DB", ENV.get("POSTGRES_DB", "vajra_ot"))
    user = os.getenv("POSTGRES_USER", ENV.get("POSTGRES_USER", "vajra_admin"))
    password = os.getenv("POSTGRES_PASSWORD", ENV.get("POSTGRES_PASSWORD", "vajra_secure_password_2026"))

    result = {
        "service": "PostgreSQL / TimescaleDB",
        "target": f"{user}@{host}:{port}/{db_name}",
        "status": "UNKNOWN",
        "latency_ms": 0.0,
        "details": ""
    }

    try:
        import psycopg2
    except ImportError:
        result["status"] = "SKIPPED"
        result["details"] = "Driver 'psycopg2' not installed in current Python environment (pip install psycopg2-binary)."
        return result

    start = time.time()
    conn = None
    try:
        conn = psycopg2.connect(
            host=host,
            port=port,
            dbname=db_name,
            user=user,
            password=password,
            connect_timeout=3
        )
        latency = (time.time() - start) * 1000
        result["latency_ms"] = round(latency, 2)
        result["status"] = "CONNECTED"

        # Check existing tables
        cursor = conn.cursor()
        cursor.execute("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'public';
        """)
        tables = [row[0] for row in cursor.fetchall()]
        result["details"] = f"Connection OK ({latency:.1f}ms). Found {len(tables)} tables: {', '.join(tables) if tables else 'None (run db/schema_v2.sql)'}"
        cursor.close()

    except Exception as e:
        result["status"] = "FAILED"
        result["details"] = f"Could not connect: {str(e).strip()}"
    finally:
        if conn:
            conn.close()

    return result


def test_neo4j() -> Dict[str, Any]:
    """Test connection to Neo4j graph database safely."""
    uri = os.getenv("NEO4J_URI", ENV.get("NEO4J_URI", "bolt://127.0.0.1:7687"))
    user = os.getenv("NEO4J_USER", ENV.get("NEO4J_USER", "neo4j"))
    password = os.getenv("NEO4J_PASSWORD", ENV.get("NEO4J_PASSWORD", "vajra_neo4j_password_2026"))

    result = {
        "service": "Neo4j Graph Database",
        "target": f"{user}@{uri}",
        "status": "UNKNOWN",
        "latency_ms": 0.0,
        "details": ""
    }

    try:
        from neo4j import GraphDatabase
    except ImportError:
        result["status"] = "SKIPPED"
        result["details"] = "Driver 'neo4j' not installed in current Python environment (pip install neo4j)."
        return result

    start = time.time()
    driver = None
    try:
        driver = GraphDatabase.driver(uri, auth=(user, password), connection_timeout=3)
        driver.verify_connectivity()
        latency = (time.time() - start) * 1000
        result["latency_ms"] = round(latency, 2)
        result["status"] = "CONNECTED"

        # Query node counts
        with driver.session() as session:
            count = session.run("MATCH (n) RETURN count(n) AS node_count").single()["node_count"]
            result["details"] = f"Connection OK ({latency:.1f}ms). Graph contains {count} nodes."

    except Exception as e:
        result["status"] = "FAILED"
        result["details"] = f"Could not connect: {str(e).strip()}"
    finally:
        if driver:
            driver.close()

    return result


def main():
    print("=" * 70)
    print("Vajra-OT — Database & Neo4j Live Connectivity Diagnostic")
    print("=" * 70)

    # 1. PostgreSQL Test
    pg_res = test_postgresql()
    print(f"\n[1] {pg_res['service']}")
    print(f"    Target:  {pg_res['target']}")
    status_icon = "✅" if pg_res['status'] == "CONNECTED" else ("⚠️" if pg_res['status'] == "SKIPPED" else "❌")
    print(f"    Status:  {status_icon} {pg_res['status']}")
    print(f"    Details: {pg_res['details']}")

    # 2. Neo4j Test
    neo_res = test_neo4j()
    print(f"\n[2] {neo_res['service']}")
    print(f"    Target:  {neo_res['target']}")
    status_icon = "✅" if neo_res['status'] == "CONNECTED" else ("⚠️" if neo_res['status'] == "SKIPPED" else "❌")
    print(f"    Status:  {status_icon} {neo_res['status']}")
    print(f"    Details: {neo_res['details']}")

    print("\n" + "=" * 70)
    if pg_res['status'] != "CONNECTED" or neo_res['status'] != "CONNECTED":
        print("Note: The platform automatically uses in-memory fallbacks when services are offline.")
    else:
        print("All database backends are online and ready for production operations!")
    print("=" * 70)


if __name__ == "__main__":
    main()

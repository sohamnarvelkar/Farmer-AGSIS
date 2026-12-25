"""
AGSIS - Knowledge Base Initializer Script
Ingests all verified seed schemes into ChromaDB vector database.
"""
import asyncio
import sys
import os

# Add backend directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend")))

from app.rag.ingestor import ingest_schemes, get_collection_status
from app.services.scheme_seed import SEED_SCHEMES


async def main():
    print("=" * 60)
    print("AGSIS Knowledge Base Vector Ingestion")
    print("=" * 60)
    print(f"Total schemes to ingest: {len(SEED_SCHEMES)}")
    
    result = await ingest_schemes(SEED_SCHEMES, force_rebuild=True)
    print(f"Ingestion Status: {result['status']}")
    print(f"Indexed Schemes: {result['indexed_schemes']}/{result['total_schemes']}")
    
    status = get_collection_status()
    print("ChromaDB Status:", status)
    print("=" * 60)
    print("Knowledge base successfully initialized!")


if __name__ == "__main__":
    asyncio.run(main())

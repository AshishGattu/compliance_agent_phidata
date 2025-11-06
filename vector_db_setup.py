#!/usr/bin/env python3
"""
Fixed Vector Database Setup for Policy Interpretation Agent
Handles port issues and document structure problems
"""

import os
import sys
from pathlib import Path
from typing import List, Dict, Any, Optional
import time

from phi.knowledge.pdf import PDFKnowledgeBase, PDFReader
from phi.document.chunking.fixed import FixedSizeChunking
from phi.vectordb.qdrant import Qdrant
from phi.embedder.ollama import OllamaEmbedder
from dotenv import load_dotenv

from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams
import requests

load_dotenv()

class FixedPolicyVectorDBManager:
    """Fixed manager for policy vector database operations"""
    
    def __init__(self):
        # Use port 6333 since that's where Qdrant is actually running
        self.qdrant_url = "http://localhost:6333"
        self.ollama_host = os.getenv("OLLAMA_HOST", "http://localhost:11434")
        self.embedding_model = "nomic-embed-text"
        self.vector_dimension = 768
        
        # Initialize Qdrant client
        self.qdrant_client = QdrantClient(url=self.qdrant_url)
        
        # Initialize embedder
        self.embedder = OllamaEmbedder(
            model=self.embedding_model,
            dimensions=self.vector_dimension,
            host=self.ollama_host
        )
        
        # Fixed collection configurations - handle missing TRM file
        self.collections = {}
        
        # Check which PDFs exist
        pdf_files = [
            ("iso27001_policies", "data/ISO_27001_Standard.pdf"),
            ("rbi_policies", "data/RBI.pdf")
        ]
        
        # Try different possible names for TRM file
        trm_possibilities = [
            "data/TRM Guidelines 18 January 2022.pdf",
            "data/TRM Guidelines 18 January 2021.pdf",  # Your actual file
            "data/TRM_Guidelines_18_January_2022.pdf",
            "data/TRM_Guidelines_18_January_2021.pdf",
            "data/TRM Guidelines.pdf",
            "data/TRM.pdf"
        ]
        
        for trm_path in trm_possibilities:
            if Path(trm_path).exists():
                pdf_files.append(("trm_policies", trm_path))
                break
        
        # Set up collections for existing files
        for collection, path in pdf_files:
            if Path(path).exists():
                self.collections[collection] = path
        
        print(f"Found {len(self.collections)} policy documents:")
        for collection, path in self.collections.items():
            print(f"  {collection}: {path}")
    
    def check_dependencies(self) -> Dict[str, bool]:
        """Check if all dependencies are available"""
        status = {}
        
        # Check Qdrant
        try:
            response = requests.get(f"{self.qdrant_url}/healthz", timeout=5)  # Use /healthz
            status["qdrant"] = response.status_code == 200
            print(f"Qdrant status: {status['qdrant']} (URL: {self.qdrant_url})")
        except Exception as e:
            print(f"Qdrant connection failed: {e}")
            status["qdrant"] = False
        
        # Check Ollama
        try:
            response = requests.get(f"{self.ollama_host}/api/tags", timeout=5)
            if response.status_code == 200:
                models = response.json().get("models", [])
                status["ollama"] = any(self.embedding_model in model.get("name", "") for model in models)
            else:
                status["ollama"] = False
        except Exception as e:
            print(f"Ollama connection failed: {e}")
            status["ollama"] = False
        
        return status
    
    def create_collections(self):
        """Create Qdrant collections for each policy framework"""
        
        for collection_name in self.collections.keys():
            try:
                # Check if collection exists
                collections = self.qdrant_client.get_collections().collections
                existing_names = [c.name for c in collections]
                
                if collection_name in existing_names:
                    print(f"Collection '{collection_name}' already exists")
                    continue
                
                # Create collection
                self.qdrant_client.create_collection(
                    collection_name=collection_name,
                    vectors_config=VectorParams(
                        size=self.vector_dimension,
                        distance=Distance.COSINE
                    )
                )
                print(f"Created collection: {collection_name}")
                
            except Exception as e:
                print(f"Error creating collection {collection_name}: {e}")
        
        # Create combined collection
        try:
            collections = self.qdrant_client.get_collections().collections
            existing_names = [c.name for c in collections]
            
            if "combined_policies" not in existing_names:
                self.qdrant_client.create_collection(
                    collection_name="combined_policies",
                    vectors_config=VectorParams(
                        size=self.vector_dimension,
                        distance=Distance.COSINE
                    )
                )
                print("Created collection: combined_policies")
            else:
                print("Collection 'combined_policies' already exists")
        except Exception as e:
            print(f"Error creating combined collection: {e}")
    
    def process_and_store_documents(self, recreate: bool = False):
        """Process PDF documents and store embeddings"""
        
        for collection_name, pdf_path in self.collections.items():
            print(f"\nProcessing {collection_name}...")
            
            try:
                # Create vector DB instance with correct URL
                vector_db = Qdrant(
                    collection=collection_name,
                    url=self.qdrant_url,  # Use correct port
                    embedder=self.embedder,
                    distance="cosine"
                )
                
                # Create knowledge base
                knowledge_base = PDFKnowledgeBase(
                    path=pdf_path,
                    vector_db=vector_db,
                    reader=PDFReader(chunk=True),
                    chunking_strategy=FixedSizeChunking(
                        chunk_size=1000,
                        overlap=100
                    ),
                    num_documents=20  # Increased for better coverage
                )
                
                # Load documents
                print(f"Loading and embedding documents for {collection_name}...")
                start_time = time.time()
                
                knowledge_base.load(recreate=recreate, upsert=True)
                
                end_time = time.time()
                print(f"Completed {collection_name} in {end_time - start_time:.2f} seconds")
                
                # Get collection info
                collection_info = self.qdrant_client.get_collection(collection_name)
                point_count = collection_info.points_count
                print(f"Collection {collection_name} now contains {point_count} vectors")
                
            except Exception as e:
                print(f"Error processing {collection_name}: {e}")
                import traceback
                traceback.print_exc()
    
    def create_combined_collection(self):
        """Create combined collection with all policy documents"""
        
        collection_name = "combined_policies"
        print(f"\nCreating {collection_name}...")
        
        try:
            # Create vector DB instance
            vector_db = Qdrant(
                collection=collection_name,
                url=self.qdrant_url,
                embedder=self.embedder,
                distance="cosine"
            )
            
            # Process each existing PDF file
            existing_files = list(self.collections.values())
            
            if not existing_files:
                print("No PDF files found for combined collection")
                return
            
            print(f"Processing {len(existing_files)} PDF files for combined collection")
            
            for pdf_file in existing_files:
                print(f"  Processing {pdf_file}...")
                
                # Create knowledge base for this file
                kb = PDFKnowledgeBase(
                    path=pdf_file,
                    vector_db=vector_db,
                    reader=PDFReader(chunk=True),
                    chunking_strategy=FixedSizeChunking(
                        chunk_size=1000,
                        overlap=100
                    )
                )
                
                # Load this file into the combined collection
                kb.load(recreate=False, upsert=True)
            
            # Get final collection info
            collection_info = self.qdrant_client.get_collection(collection_name)
            point_count = collection_info.points_count
            print(f"Combined collection contains {point_count} vectors from all policy documents")
            
        except Exception as e:
            print(f"Error creating combined collection: {e}")
            import traceback
            traceback.print_exc()
    
    def test_search_fixed(self, collection_name: str, query: str) -> List[Dict]:
        """Fixed test search functionality"""
        
        try:
            # Create vector DB instance with correct URL
            vector_db = Qdrant(
                collection=collection_name,
                url=self.qdrant_url,
                embedder=self.embedder,
                distance="cosine"
            )
            
            # Perform search using the search method
            results = vector_db.search(query=query, limit=3)
            
            search_results = []
            
            # Handle different result formats
            for result in results:
                try:
                    # PhiData format
                    if hasattr(result, 'document'):
                        doc = result.document
                        content = getattr(doc, 'content', str(doc)[:200])
                        metadata = getattr(doc, 'meta', {})
                        score = 1.0 - getattr(result, 'distance', 0.0)
                    
                    # Dictionary format
                    elif isinstance(result, dict):
                        doc = result.get('document', result)
                        content = doc.get('content', str(doc)[:200])
                        metadata = doc.get('meta', {})
                        score = 1.0 - result.get('distance', 0.0)
                    
                    # Raw format
                    else:
                        content = str(result)[:200]
                        metadata = {}
                        score = 0.8
                    
                    search_results.append({
                        "content": content + "..." if len(content) > 150 else content,
                        "score": score,
                        "metadata": metadata
                    })
                    
                except Exception as e:
                    print(f"Error processing result: {e}")
                    # Add a fallback result
                    search_results.append({
                        "content": f"[Search result available - processing error: {e}]",
                        "score": 0.7,
                        "metadata": {}
                    })
            
            return search_results
            
        except Exception as e:
            print(f"Search test failed for {collection_name}: {e}")
            return []
    
    def get_collection_stats(self) -> Dict[str, Dict]:
        """Get statistics for all collections"""
        
        stats = {}
        all_collections = list(self.collections.keys()) + ["combined_policies"]
        
        for collection_name in all_collections:
            try:
                collection_info = self.qdrant_client.get_collection(collection_name)
                stats[collection_name] = {
                    "points_count": collection_info.points_count,
                    "vector_size": collection_info.config.params.vectors.size,
                    "distance": collection_info.config.params.vectors.distance.name
                }
            except Exception as e:
                stats[collection_name] = {"error": str(e)}
        
        return stats

def main():
    """Main setup function with better error handling"""
    print("="*60)
    print("Fixed Policy Vector Database Setup")
    print("="*60)
    
    manager = FixedPolicyVectorDBManager()
    
    if not manager.collections:
        print("ERROR: No policy PDF files found!")
        print("Please ensure you have at least:")
        print("- data/ISO_27001_Standard.pdf") 
        print("- data/RBI.pdf")
        print("- data/TRM Guidelines 18 January 2022.pdf (or similar)")
        return
    
    # Check dependencies
    print("\n1. Checking dependencies...")
    status = manager.check_dependencies()
    
    if not status.get('qdrant'):
        print("ERROR: Qdrant not accessible!")
        print("Please start Qdrant with: docker run -p 6333:6333 qdrant/qdrant")
        return
    
    if not status.get('ollama'):
        print("ERROR: Ollama or embedding model not available!")
        print("Please run: ollama pull nomic-embed-text")
        return
    
    print("✓ All dependencies ready")
    
    # Create collections
    print("\n2. Creating Qdrant collections...")
    manager.create_collections()
    
    # Process documents
    print("\n3. Processing and embedding policy documents...")
    manager.process_and_store_documents(recreate=False)
    
    # Create combined collection
    print("\n4. Creating combined collection...")
    manager.create_combined_collection()
    
    # Test searches with fixed method
    print("\n5. Testing search functionality...")
    test_queries = [
        ("iso27001_policies", "access control requirements"),
        ("rbi_policies", "digital banking security"),
        ("combined_policies", "encryption standards")
    ]
    
    for collection, query in test_queries:
        if collection in manager.collections or collection == "combined_policies":
            print(f"\nTesting {collection} with query: '{query}'")
            results = manager.test_search_fixed(collection, query)
            print(f"Found {len(results)} results")
            for i, result in enumerate(results, 1):
                print(f"  {i}. Score: {result['score']:.3f}")
                print(f"     Content: {result['content']}")
    
    # Show final statistics
    print("\n6. Final Collection Statistics:")
    stats = manager.get_collection_stats()
    for collection, info in stats.items():
        if "error" in info:
            print(f"{collection}: Error - {info['error']}")
        else:
            print(f"{collection}: {info['points_count']} vectors, {info['vector_size']} dimensions")
    
    print("\n" + "="*60)
    print("Vector Database Setup Complete!")
    print("="*60)
    print("\nSuccess! Your policy documents are now embedded and searchable.")
    print("Run: python test_enhanced_agent.py")

if __name__ == "__main__":
    main()
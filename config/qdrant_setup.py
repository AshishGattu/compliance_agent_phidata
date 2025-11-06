import os
from typing import Optional
from phi.vectordb.qdrant import Qdrant
from phi.embedder.ollama import OllamaEmbedder
from dotenv import load_dotenv

load_dotenv()

class QdrantConfig:
    """Qdrant Vector Database Configuration with Ollama embeddings"""
    
    def __init__(self):
        self.url = os.getenv("QDRANT_URL", "http://localhost:6333")
        self.api_key = os.getenv("QDRANT_API_KEY")
        self.collection_name = "compliance_policies"
        
    def get_vector_db(self, collection_name: Optional[str] = None) -> Qdrant:
        """Get configured Qdrant vector database instance with Ollama embeddings"""
        try:
            return Qdrant(
                collection=collection_name or self.collection_name,
                url=self.url,
                api_key=self.api_key,
                embedder=OllamaEmbedder(
                    model="nomic-embed-text",  # Good embedding model for text
                    dimensions=768,
                    host="http://localhost:11434"  # Default Ollama host
                ),
                distance="cosine"
            )
        except Exception as e:
            print(f"Warning: Could not connect to Qdrant at {self.url}")
            print(f"Error: {e}")
            print("Make sure Qdrant is running and Ollama has the nomic-embed-text model")
            print("Run: ollama pull nomic-embed-text")
            return None
    
    def create_policy_collections(self):
        """Create separate collections for each policy framework"""
        collections = [
            "iso27001_policies",
            "rbi_policies", 
            "trm_policies",
            "combined_policies"  # For cross-framework searches
        ]
        
        vector_dbs = {}
        for collection in collections:
            vector_dbs[collection] = self.get_vector_db(collection)
            
        return vector_dbs

# Initialize Qdrant configuration
qdrant_config = QdrantConfig()
policy_vector_dbs = qdrant_config.create_policy_collections()
from phi.knowledge.pdf import PDFKnowledgeBase, PDFReader
from phi.document.chunking.fixed import FixedSizeChunking
from config.qdrant_setup import policy_vector_dbs
from models.compliance_models import PolicyFramework
from typing import Dict, Optional

class PolicyKnowledgeManager:
    """Manages policy document knowledge bases across frameworks"""
    
    def __init__(self):
        self.knowledge_bases = self._create_knowledge_bases()
        
    def _create_knowledge_bases(self) -> Dict:
        """Create knowledge bases for each policy framework"""
        
        knowledge_bases = {}
        
        # Skip creating knowledge bases if vector DBs failed to initialize
        if not any(policy_vector_dbs.values()):
            print("Warning: No vector databases available, creating minimal knowledge bases")
            return {}
        
        try:
            # ISO 27001 Knowledge Base
            if policy_vector_dbs.get("iso27001_policies"):
                knowledge_bases[PolicyFramework.ISO_27001] = PDFKnowledgeBase(
                    path="data/ISO_27001_Standard.pdf",
                    vector_db=policy_vector_dbs["iso27001_policies"],
                    reader=PDFReader(chunk=True),
                    chunking_strategy=FixedSizeChunking(
                        chunk_size=1000,
                        overlap=100
                    ),
                    num_documents=5
                )
            
            # RBI Knowledge Base  
            if policy_vector_dbs.get("rbi_policies"):
                knowledge_bases[PolicyFramework.RBI] = PDFKnowledgeBase(
                    path="data/RBI.pdf",
                    vector_db=policy_vector_dbs["rbi_policies"],
                    reader=PDFReader(chunk=True),
                    chunking_strategy=FixedSizeChunking(
                        chunk_size=1000,
                        overlap=100
                    ),
                    num_documents=5
                )
            
            # TRM Guidelines Knowledge Base
            if policy_vector_dbs.get("trm_policies"):
                knowledge_bases[PolicyFramework.TRM] = PDFKnowledgeBase(
                    path="data/TRM Guidelines 18 January 2022.pdf",
                    vector_db=policy_vector_dbs["trm_policies"],
                    reader=PDFReader(chunk=True),
                    chunking_strategy=FixedSizeChunking(
                        chunk_size=1000,
                        overlap=100
                    ),
                    num_documents=5
                )
            
            # Combined Knowledge Base for cross-framework searches
            if policy_vector_dbs.get("combined_policies"):
                knowledge_bases["combined"] = PDFKnowledgeBase(
                    path="data/",  # Will read all PDFs in directory
                    vector_db=policy_vector_dbs["combined_policies"],
                    reader=PDFReader(chunk=True),
                    chunking_strategy=FixedSizeChunking(
                        chunk_size=1000,
                        overlap=100
                    ),
                    num_documents=10
                )
        except Exception as e:
            print(f"Warning: Error creating knowledge bases: {e}")
            print("Some knowledge bases may not be available")
            
        return knowledge_bases
    
    def load_knowledge_bases(self, recreate: bool = False):
        """Load all knowledge bases into vector databases"""
        if not self.knowledge_bases:
            print("No knowledge bases available to load")
            return
            
        for framework, kb in self.knowledge_bases.items():
            try:
                print(f"Loading knowledge base for {framework}...")
                kb.load(recreate=recreate, upsert=True)
                print(f"✓ {framework} knowledge base loaded")
            except Exception as e:
                print(f"⚠ Warning: Could not load {framework} knowledge base: {e}")
    
    def get_knowledge_base(self, framework: PolicyFramework) -> Optional[PDFKnowledgeBase]:
        """Get knowledge base for specific framework"""
        return self.knowledge_bases.get(framework)
    
    def get_combined_knowledge_base(self) -> Optional[PDFKnowledgeBase]:
        """Get combined knowledge base for cross-framework searches"""
        return self.knowledge_bases.get("combined")

# Initialize knowledge manager
policy_knowledge = PolicyKnowledgeManager()
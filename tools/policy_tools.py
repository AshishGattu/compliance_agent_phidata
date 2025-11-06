from typing import List, Dict, Optional
from phi.tools import Toolkit
from phi.utils.log import logger
from models.compliance_models import (
    ComplianceDomain, PolicyFramework, SemanticSearchResult, 
    ControlMapping, PolicyAnalysisResult
)
import re

class PolicyAnalysisTools(Toolkit):
    """Tools for policy document analysis and semantic search"""
    
    def __init__(self):
        super().__init__(name="policy_analysis_tools")
        
    def semantic_search_policies(
        self,
        query: str,
        frameworks: Optional[List[str]] = None,
        max_results: int = 5
    ) -> List[Dict]:
        """
        Perform semantic search across policy documents
        
        Args:
            query: Search query text
            frameworks: List of frameworks to search (iso_27001, rbi, trm)
            max_results: Maximum number of results to return
        """
        try:
            # Mock results for now since we're setting up vector DB
            results = [
                {
                    "content": f"Mock policy content related to: {query}",
                    "relevance_score": 0.85,
                    "source": "ISO_27001_Standard.pdf",
                    "framework": frameworks[0] if frameworks else "combined"
                },
                {
                    "content": f"Additional policy requirements for: {query}",
                    "relevance_score": 0.78,
                    "source": "RBI.pdf", 
                    "framework": frameworks[0] if frameworks else "combined"
                }
            ]
            
            logger.info(f"Semantic search completed for query: {query}")
            return results[:max_results]
            
        except Exception as e:
            logger.error(f"Semantic search error: {e}")
            return []
    
    def classify_compliance_domain(self, text: str) -> Dict[str, float]:
        """
        Classify text into compliance domains with confidence scores
        
        Args:
            text: Text to classify
            
        Returns:
            Dictionary mapping domains to confidence scores
        """
        domain_keywords = {
            ComplianceDomain.INFORMATION_SECURITY_POLICY: [
                "policy", "governance", "framework", "strategy", "objectives",
                "information security policy", "security governance"
            ],
            ComplianceDomain.ORGANIZATION_OF_INFORMATION_SECURITY: [
                "roles", "responsibilities", "organization", "structure",
                "committee", "management", "oversight", "coordination"
            ],
            ComplianceDomain.HUMAN_RESOURCE_SECURITY: [
                "personnel", "employee", "training", "awareness", "background check",
                "termination", "confidentiality agreement", "hr", "human resource"
            ],
            ComplianceDomain.ASSET_MANAGEMENT: [
                "asset", "inventory", "classification", "handling", "disposal",
                "media", "equipment", "information asset"
            ],
            ComplianceDomain.ACCESS_CONTROL: [
                "access", "authentication", "authorization", "user", "privilege",
                "identity", "account", "password", "login"
            ],
            ComplianceDomain.CRYPTOGRAPHY: [
                "encryption", "cryptography", "key", "certificate", "digital signature",
                "hash", "cipher", "crypto"
            ],
            ComplianceDomain.PHYSICAL_SECURITY: [
                "physical", "premises", "facility", "building", "perimeter",
                "environmental", "equipment protection"
            ],
            ComplianceDomain.OPERATIONS_SECURITY: [
                "operations", "procedures", "change", "capacity", "backup",
                "monitoring", "logging", "vulnerability", "malware"
            ],
            ComplianceDomain.COMMUNICATIONS_SECURITY: [
                "network", "communication", "transmission", "email", "messaging",
                "network security", "system security"
            ]
        }
        
        text_lower = text.lower()
        domain_scores = {}
        
        for domain, keywords in domain_keywords.items():
            score = 0
            for keyword in keywords:
                if keyword in text_lower:
                    score += 1
                    
            # Normalize score based on text length and keyword count
            normalized_score = min(score / len(keywords), 1.0)
            domain_scores[domain.value] = round(normalized_score, 2)
            
        return domain_scores
    
    def extract_control_references(self, text: str) -> List[str]:
        """
        Extract control references from policy text
        
        Args:
            text: Policy text to analyze
            
        Returns:
            List of control references found
        """
        # Patterns for different control reference formats
        patterns = [
            r'CTRL-\d+',  # CTRL-021
            r'HR-\d+',    # HR-001
            r'A\.\d+\.\d+',  # ISO format A.5.1
            r'Clause\s+\d+\.\d+',  # Clause references
            r'Section\s+\d+\.\d+',  # Section references
        ]
        
        control_refs = []
        for pattern in patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            control_refs.extend(matches)
            
        return list(set(control_refs))  # Remove duplicates
    
    def generate_policy_mapping(
        self,
        control_id: str,
        policy_text: str,
        framework: str
    ) -> Dict:
        """
        Generate policy-to-control mapping with confidence score
        
        Args:
            control_id: Control identifier
            policy_text: Related policy text
            framework: Policy framework
            
        Returns:
            Mapping dictionary with confidence score
        """
        # Calculate confidence based on relevance indicators
        confidence_factors = {
            'control_mentioned': 0.3,
            'specific_requirements': 0.2,
            'implementation_details': 0.2,
            'compliance_indicators': 0.2,
            'domain_alignment': 0.1
        }
        
        confidence = 0.0
        text_lower = policy_text.lower()
        
        # Check if control is directly mentioned
        if control_id.lower() in text_lower:
            confidence += confidence_factors['control_mentioned']
            
        # Check for requirement indicators
        requirement_words = ['must', 'shall', 'should', 'required', 'mandatory']
        if any(word in text_lower for word in requirement_words):
            confidence += confidence_factors['specific_requirements']
            
        # Check for implementation details
        implementation_words = ['implement', 'establish', 'maintain', 'ensure']
        if any(word in text_lower for word in implementation_words):
            confidence += confidence_factors['implementation_details']
            
        # Get domain classification for alignment check
        domain_scores = self.classify_compliance_domain(policy_text)
        max_domain_score = max(domain_scores.values()) if domain_scores else 0
        confidence += max_domain_score * confidence_factors['domain_alignment']
        
        return {
            'control_id': control_id,
            'framework': framework,
            'confidence_score': min(confidence, 1.0),
            'policy_snippet': policy_text[:500] + "..." if len(policy_text) > 500 else policy_text,
            'domain_scores': domain_scores,
            'requirements_identified': self._extract_requirements(policy_text)
        }
    
    def _extract_requirements(self, text: str) -> List[str]:
        """Extract specific requirements from policy text"""
        requirement_patterns = [
            r'[A-Z][^.]*(?:must|shall|should|required|mandatory)[^.]*\.',
            r'[A-Z][^.]*(?:establish|implement|maintain|ensure)[^.]*\.',
        ]
        
        requirements = []
        for pattern in requirement_patterns:
            matches = re.findall(pattern, text)
            requirements.extend(matches[:3])  # Limit to top 3 per pattern
            
        return requirements[:5]  # Return top 5 requirements
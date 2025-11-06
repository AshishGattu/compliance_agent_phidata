#!/usr/bin/env python3
"""
Enhanced Policy Interpretation Agent with Real Vector Database Integration
V4: Fixes pymongo truth value testing error.
"""

import os
import re
from typing import Dict, List, Optional, Any
from datetime import datetime

from phi.agent import Agent
from phi.model.groq import Groq
from phi.tools import Toolkit
from phi.memory import AgentMemory
from phi.storage.agent.json import JsonFileAgentStorage
from phi.vectordb.qdrant import Qdrant
from phi.embedder.ollama import OllamaEmbedder

from pydantic import BaseModel, Field
from dotenv import load_dotenv
from pymongo import MongoClient

from models.compliance_models import ComplianceDomain, PolicyFramework, A2AMessage

load_dotenv()

class EnhancedPolicyAnalysisToolkit(Toolkit):
    """Enhanced toolkit with real vector database and MongoDB integration"""
    
    def __init__(self):
        super().__init__(name="enhanced_policy_analysis")
        
        # Vector database configuration
        self.qdrant_url = os.getenv("QDRANT_URL", "http://localhost:6333")
        self.ollama_host = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        self.embed_model = os.getenv("OLLAMA_EMBEDDING_MODEL", "nomic-embed-text")
        
        # MongoDB connection
        self.mongo_url = os.getenv("MONGODB_URL")
        self.database_name = os.getenv("MONGODB_DATABASE", "csvDB")
        self.controls_collection_name = os.getenv("MONGODB_CONTROLS_COLLECTION", "controls")
        
        try:
            self.mongo_client = MongoClient(self.mongo_url)
            self.mongo_db = self.mongo_client[self.database_name]
            self.controls_collection = self.mongo_db[self.controls_collection_name]
            print("PolicyAgentToolkit: Connected to MongoDB.")
        except Exception as e:
            print(f"PolicyAgentToolkit: MongoDB connection error: {e}")
            self.mongo_client = None
            self.mongo_db = None
            self.controls_collection = None
        
        # Initialize embedder
        self.embedder = OllamaEmbedder(
            model=self.embed_model,
            dimensions=768,
            host=self.ollama_host
        )
        
        # Vector databases
        self.vector_dbs = {
            "iso27001_policies": Qdrant(
                collection="iso27001_policies", url=self.qdrant_url,
                embedder=self.embedder, distance="cosine"
            ),
            "rbi_policies": Qdrant(
                collection="rbi_policies", url=self.qdrant_url,
                embedder=self.embedder, distance="cosine"
            ),
            "trm_policies": Qdrant(
                collection="trm_policies", url=self.qdrant_url,
                embedder=self.embedder, distance="cosine"
            ),
            "combined_policies": Qdrant(
                collection="combined_policies", url=self.qdrant_url,
                embedder=self.embedder, distance="cosine"
            )
        }
        
        # Domain classification keywords
        self.domain_keywords = {
            ComplianceDomain.INFORMATION_SECURITY_POLICY: [
                "policy", "governance", "framework", "strategy", "objectives"
            ],
            ComplianceDomain.ORGANIZATION_OF_INFORMATION_SECURITY: [
                "roles", "responsibilities", "organization", "structure", "committee"
            ],
            ComplianceDomain.HUMAN_RESOURCE_SECURITY: [
                "personnel", "employee", "training", "awareness", "background check"
            ],
            ComplianceDomain.ASSET_MANAGEMENT: [
                "asset", "inventory", "classification", "handling", "disposal"
            ],
            ComplianceDomain.ACCESS_CONTROL: [
                "access", "authentication", "authorization", "user", "privilege"
            ],
            ComplianceDomain.CRYPTOGRAPHY: [
                "encryption", "cryptography", "key", "certificate", "digital signature"
            ],
            ComplianceDomain.PHYSICAL_SECURITY: [
                "physical", "premises", "facility", "building", "perimeter"
            ],
            ComplianceDomain.OPERATIONS_SECURITY: [
                "operations", "procedures", "change", "capacity", "backup"
            ],
            ComplianceDomain.COMMUNICATIONS_SECURITY: [
                "network", "communication", "transmission", "email", "messaging"
            ]
        }

    def get_control_details_from_mongo(self, control_id: str) -> Dict[str, Any]:
        """
        Fetches the details for a specific control_id from MongoDB.
        """
        
        # === FIX IS HERE ===
        # Changed `if not self.controls_collection:` to `if self.controls_collection is None:`
        if self.controls_collection is None:
            return {"success": False, "error": "MongoDB not connected."}
        # === END FIX ===

        try:
            # Find the control by its ID (case-insensitive)
            control_data = self.controls_collection.find_one(
                {"controlID": re.compile(f"^{control_id}$", re.IGNORECASE)}
            )
            
            if control_data:
                # Convert ObjectId to string for JSON serialization
                control_data["_id"] = str(control_data["_id"])
                
                return {
                    "success": True,
                    "controlID": control_data.get("controlID"),
                    "controlName": control_data.get("controlName"),
                    "controlStatement": control_data.get("controlStatement"),
                    "departmentID": control_data.get("departmentID"),
                }
            else:
                return {"success": False, "error": f"Control ID '{control_id}' not found in MongoDB."}
        
        except Exception as e:
            return {"success": False, "error": f"MongoDB lookup error: {str(e)}"}

    
    def semantic_search_policies(
        self, 
        query: str, 
        frameworks: Optional[List[str]] = None,
        max_results: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Perform real semantic search across policy documents in Qdrant
        """
        try:
            results = []
            if not frameworks or not frameworks[0]:
                search_collections = ["combined_policies"]
            else:
                framework_mapping = {
                    "iso_27001": "iso27001_policies", "rbi": "rbi_policies", "trm": "trm_policies"
                }
                search_collections = [
                    mapping for fw, mapping in framework_mapping.items() 
                    if fw in [f.lower() for f in frameworks] and mapping in self.vector_dbs
                ]
                if not search_collections:
                    search_collections = ["combined_policies"]
            
            for collection_name in search_collections:
                try:
                    vector_db = self.vector_dbs[collection_name]
                    search_results = vector_db.search(
                        query=query, 
                        limit=max_results if len(search_collections) == 1 else max(2, max_results // len(search_collections))
                    )
                    
                    for result in search_results:
                        document = result.get("document")
                        if not document: continue
                        content = document.content if hasattr(document, 'content') else ""
                        meta = document.meta if hasattr(document, 'meta') else {}
                        
                        framework = collection_name.replace("_policies", "").replace("27001", "_27001")
                        if framework == "combined":
                            source = meta.get("source", "")
                            if "ISO" in source or "27001" in source: framework = "iso_27001"
                            elif "RBI" in source: framework = "rbi"
                            elif "TRM" in source: framework = "trm"
                        
                        results.append({
                            "content": content,
                            "relevance_score": 1.0 - result.get("distance", 0.0),
                            "source": meta.get("source", f"{framework}_policy_document"),
                            "framework": framework,
                            "section": meta.get("section", ""),
                            "page": meta.get("page", 0),
                        })
                
                except Exception as e:
                    print(f"Error searching collection {collection_name}: {e}")
                    results.extend(self._get_mock_results(query, [collection_name.replace("_policies", "")]))
            
            results.sort(key=lambda x: x["relevance_score"], reverse=True)
            return results[:max_results]
            
        except Exception as e:
            print(f"Vector search failed, using fallback: {e}")
            return self._get_mock_results(query, frameworks)
    
    
    def _get_mock_results(self, query: str, frameworks: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        """Fallback mock results when vector search fails"""
        return [{
            "content": f"[FALLBACK] Policy requirements related to: {query}.",
            "source": "Mock Policy Framework", "framework": "mock",
            "section": "General", "relevance_score": 0.75
        }]
    
    # ... (Other toolkit methods like classify_compliance_domain, generate_policy_mapping, etc. follow) ...
    
    def classify_compliance_domain(self, text: str) -> Dict[str, float]:
        """Enhanced domain classification with better scoring"""
        text_lower = text.lower()
        domain_scores = {}
        
        for domain, keywords in self.domain_keywords.items():
            score = 0
            keyword_matches = 0
            phrase_bonuses = 0
            
            for keyword in keywords:
                if keyword in text_lower:
                    if len(keyword.split()) > 1: score += 2; phrase_bonuses += 1
                    else: score += 1
                    keyword_matches += 1
            
            if keyword_matches > 0:
                base_score = min(score / (len(keywords) * 1.5), 1.0)
                phrase_bonus = min(phrase_bonuses * 0.1, 0.2)
                length_adjustment = max(0.1, 1.0 - (len(text) / 2000))
                confidence = min((base_score + phrase_bonus) * length_adjustment, 1.0)
                domain_scores[domain.value] = round(confidence, 2)
            else:
                domain_scores[domain.value] = 0.0
        
        return domain_scores
    
    def extract_control_references(self, text: str) -> List[str]:
        """Enhanced control reference extraction"""
        patterns = [
            r'CTRL-\d+', r'HR-\d+', r'A\.\d+\.\d+\.\d+', r'A\.\d+\.\d+',
            r'Clause\s+\d+\.\d+\.\d+', r'Clause\s+\d+\.\d+', r'Section\s+\d+\.\d+',
            r'Annex\s+[A-Z]\.\d+', r'Control\s+\d+\.\d+',
        ]
        control_refs = []
        for pattern in patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            control_refs.extend(matches)
        return list(set(control_refs))
    
    def generate_policy_mapping(
        self,
        control_id: str,
        policy_text: str, 
        framework: str = "iso_27001"
    ) -> Dict[str, Any]:
        """Enhanced policy mapping with better confidence calculation"""
        text_lower = policy_text.lower()
        confidence_factors = {
            'direct_control_mention': 0.25, 'requirement_indicators': 0.20,
            'implementation_details': 0.20, 'compliance_language': 0.15,
            'domain_alignment': 0.10, 'specificity_bonus': 0.10
        }
        confidence = 0.0
        if control_id.lower() in text_lower:
            confidence += confidence_factors['direct_control_mention']
        
        requirement_patterns = [
            r'\b(must|shall|should|required|mandatory|necessary)\b',
            r'\b(ensure|establish|implement|maintain|define)\b',
            r'\b(compy|compliance|adherence)\b'
        ]
        requirement_count = sum(len(re.findall(p, text_lower)) for p in requirement_patterns)
        if requirement_count > 0:
            confidence += confidence_factors['requirement_indicators'] * min(requirement_count / 5, 1.0)
        
        implementation_words = [
            'implement', 'deploy', 'configure', 'establish', 'create',
            'develop', 'design', 'build', 'install', 'setup'
        ]
        impl_count = sum(1 for word in implementation_words if word in text_lower)
        if impl_count > 0:
            confidence += confidence_factors['implementation_details'] * min(impl_count / 3, 1.0)
        
        compliance_indicators = [
            'audit', 'control', 'security', 'risk', 'governance',
            'standard', 'regulation', 'policy', 'procedure'
        ]
        comp_count = sum(1 for word in compliance_indicators if word in text_lower)
        if comp_count > 0:
            confidence += confidence_factors['compliance_language'] * min(comp_count / 4, 1.0)
        
        domain_scores = self.classify_compliance_domain(policy_text)
        max_domain_score = max(domain_scores.values()) if domain_scores else 0
        confidence += confidence_factors['domain_alignment'] * max_domain_score
        
        if len(policy_text) > 500: confidence += confidence_factors['specificity_bonus'] * 0.5
        elif len(policy_text) > 200: confidence += confidence_factors['specificity_bonus'] * 0.3
        
        requirements = self._extract_requirements_enhanced(policy_text)
        gaps = self._identify_gaps_enhanced(policy_text, control_id, framework)
        
        return {
            'control_id': control_id, 'framework': framework,
            'confidence_score': round(min(confidence, 1.0), 2),
            'domain_scores': domain_scores, 'requirements': requirements,
            'policy_snippet': policy_text[:400] + "..." if len(policy_text) > 400 else policy_text,
            'gaps_identified': gaps,
            'control_references': self.extract_control_references(policy_text),
            'implementation_priority': self._calculate_priority(confidence, len(requirements))
        }
    
    def _extract_requirements_enhanced(self, text: str) -> List[str]:
        """Enhanced requirement extraction with better patterns"""
        patterns = [
            r'[A-Z][^.!?]*(?:must|shall|are required to|is required to)[^.!?]*[.!?]',
            r'[A-Z][^.!?]*(?:mandatory|obligatory|compulsory)[^.!?]*[.!?]',
            r'[A-Z][^.!?]*(?:implement|establish|maintain|ensure)[^.!?]*[.!?]',
            r'[A-Z][^.!?]*(?:develop|create|design|configure)[^.!?]*[.!?]',
            r'[A-Z][^.!?]*(?:should|ought to|recommended to)[^.!?]*[.!?]'
        ]
        requirements = []
        priority_scores = []
        for i, pattern in enumerate(patterns):
            matches = re.findall(pattern, text)
            for match in matches:
                req = match.strip()
                if 20 < len(req) < 300:
                    requirements.append(req)
                    priority_scores.append(len(patterns) - i)
        if requirements:
            paired = list(zip(requirements, priority_scores))
            paired.sort(key=lambda x: x[1], reverse=True)
            requirements = [req for req, _ in paired[:5]]
        return requirements
    
    def _identify_gaps_enhanced(self, policy_text: str, control_id: str, framework: str) -> List[str]:
        """Enhanced gap identification with framework-specific analysis"""
        gaps = []
        text_lower = policy_text.lower()
        if framework == "iso_27001": gaps.extend(self._check_iso27001_gaps(text_lower))
        elif framework == "rbi": gaps.extend(self._check_rbi_gaps(text_lower))
        elif framework == "trm": gaps.extend(self._check_trm_gaps(text_lower))
        gaps.extend(self._check_general_gaps(text_lower))
        return gaps[:4]
    
    def _check_iso27001_gaps(self, text_lower: str) -> List[str]:
        gaps = []
        if 'password' in text_lower and 'complexity' not in text_lower:
            gaps.append("Password complexity requirements should be specified per ISO 27001 A.9.4.3")
        if 'access' in text_lower and 'review' not in text_lower and 'periodic' not in text_lower:
            gaps.append("Periodic access reviews required per ISO 27001 A.9.2.5")
        if 'encryption' in text_lower and ('key management' not in text_lower and 'key rotation' not in text_lower):
            gaps.append("Key management procedures required per ISO 27001 A.10.1.2")
        return gaps
    
    def _check_rbi_gaps(self, text_lower: str) -> List[str]:
        gaps = []
        if 'digital' in text_lower and 'customer authentication' not in text_lower:
            gaps.append("Strong customer authentication required for digital banking services")
        if 'data' in text_lower and 'localization' not in text_lower:
            gaps.append("Data localization requirements should be addressed per RBI guidelines")
        return gaps
    
    def _check_trm_gaps(self, text_lower: str) -> List[str]:
        gaps = []
        if 'technology' in text_lower and 'risk assessment' not in text_lower:
            gaps.append("Technology risk assessment procedures should be defined")
        if 'system' in text_lower and 'resilience' not in text_lower:
            gaps.append("System resilience and business continuity measures should be specified")
        return gaps
    
    def _check_general_gaps(self, text_lower: str) -> List[str]:
        gaps = []
        if 'training' in text_lower and ('frequency' not in text_lower and 'annual' not in text_lower):
            gaps.append("Training frequency and schedule should be specified")
        if 'monitoring' in text_lower and 'logging' not in text_lower:
            gaps.append("Logging and audit trail requirements should be defined")
        if 'incident' in text_lower and 'response' not in text_lower:
            gaps.append("Incident response procedures should be established")
        return gaps
    
    def _calculate_priority(self, confidence: float, requirement_count: int) -> str:
        if confidence >= 0.8 and requirement_count >= 3: return "High"
        elif confidence >= 0.6 and requirement_count >= 2: return "Medium"
        elif confidence >= 0.4: return "Medium-Low"
        else: return "Low"


class EnhancedPolicyInterpretationAgent:
    """
    Enhanced Policy Interpretation Agent with complete vector database integration
    """
    
    def __init__(self, agent_id: str = "policy_agent"):
        self.agent_id = agent_id
        self.toolkit = EnhancedPolicyAnalysisToolkit()
        
        # Initialize the PhiData agent
        self.agent = Agent(
            name="Enhanced Policy Interpretation Agent",
            agent_id=agent_id,
            
            # Using Mixtral: a strong, stable model for tool use
            model=Groq(id="llama-3.3-70b-versatile"),
            
            tools=[self.toolkit],
            
            memory=AgentMemory(),
            storage=JsonFileAgentStorage(dir_path=f"tmp/{agent_id}_sessions"),
            add_history_to_messages=True,
            num_history_responses=3,
            
            description="You are a compliance analyst. Your job is to determine if a given control is compliant with company policy.",
            
            # SIMPLIFIED INSTRUCTIONS: The agent is now GIVEN control data
            # This is much more reliable.
            instructions=[
                "**Your primary goal is to analyze policy compliance.**",
                "If you are given `Control Details` in the prompt, you **MUST** follow this workflow:",
                "  1. **FIRST**, display the `Control ID`, `Control Name`, and `Control Statement` exactly as they were provided to you.",
                "  2. **SECOND**, use the *full `Control Statement`* as the query for the `semantic_search_policies` tool to find matching policies in Qdrant.",
                "  3. **FINALLY**, analyze the policy search results against the `Control Statement`. Clearly state if the control is **Compliant**, **Partially Compliant**, or **Non-Compliant**, and explain why. List any gaps.",
                "",
                "If you are **NOT** given `Control Details`, just use the user's query for the `semantic_search_policies` tool and provide a general analysis.",
                "**Always** be direct and present your findings clearly in markdown."
            ],
            
            markdown=True,
            show_tool_calls=True,
            debug_mode=os.getenv("AGENT_DEBUG_MODE", "False").lower() == "true"
        )
        
        print(f"Enhanced Policy Interpretation Agent '{agent_id}' initialized with vector database integration")
    
    def interpret_policy(
        self, 
        query: str,
        frameworks: Optional[List[str]] = None,
        control_id: Optional[str] = None,
        # NEW: We now pass the fetched details directly to the agent
        control_details: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Enhanced policy interpretation with vector search"""
        
        # SIMPLIFIED PROMPT LOGIC
        if control_details:
            # Workflow when Control Details ARE provided
            prompt = f"""
            **CONTROL COMPLIANCE REQUEST**
            
            **You MUST analyze the following control:**
            
            **Control Details (from MongoDB):**
            * **Control ID:** {control_details.get('controlID')}
            * **Control Name:** {control_details.get('controlName')}
            * **Control Statement:** "{control_details.get('controlStatement')}"
            
            **Your Task:**
            Follow your instructions. First, display these details. Then, use the **Control Statement** ("{control_details.get('controlStatement')}") to search Qdrant with `semantic_search_policies`. Finally, provide a full compliance analysis.
            """
        else:
            # Workflow when NO Control ID is provided (general query)
            prompt = f"""
            **GENERAL POLICY QUERY**
            
            **Query**: {query}
            
            **Your Task:**
            Follow your instructions for a general query. Use `semantic_search_policies` with the user's query and provide an analysis.
            """
        
        try:
            response = self.agent.run(prompt)
            return {
                "success": True,
                "agent_response": response.content,
                "query": query,
                "control_id": control_id,
                "frameworks": frameworks or ["all"],
                "vector_search_enabled": True
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "query": query,
                "control_id": control_id,
                "vector_search_enabled": False
            }
    
    def handle_a2a_message(self, message: A2AMessage) -> Dict[str, Any]:
        """Enhanced A2A message handling"""
        try:
            if message.message_type == "policy_interpretation_request":
                control_id = message.payload.get("control_id")
                query = message.payload.get("query", "")
                control_details = None
                
                if control_id:
                    # === FIX IS HERE ===
                    mongo_result = self.toolkit.get_control_details_from_mongo(control_id)
                    if mongo_result["success"]:
                        control_details = mongo_result
                        query = control_details.get("controlStatement", query)

                return self.interpret_policy(
                    query=query,
                    frameworks=message.payload.get("frameworks"),
                    control_id=control_id,
                    control_details=control_details
                )
            
            elif message.message_type == "semantic_search_request":
                query = message.payload.get("search_query", "")
                frameworks = message.payload.get("frameworks")
                max_results = message.payload.get("max_results", 5)
                
                results = self.toolkit.semantic_search_policies(query, frameworks, max_results)
                return {
                    "success": True,
                    "search_results": results,
                    "query": query,
                    "results_count": len(results)
                }
            
            elif message.message_type == "domain_classification_request":
                text = message.payload.get("text", "")
                domain_scores = self.toolkit.classify_compliance_domain(text)
                return {
                    "success": True,
                    "domain_scores": domain_scores,
                    "text_analyzed": len(text)
                }
            
            else:
                return {
                    "success": False,
                    "error": f"Unknown message type: {message.message_type}",
                    "message_id": message.message_id
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": f"A2A message handling failed: {str(e)}",
                "message_id": message.message_id
            }
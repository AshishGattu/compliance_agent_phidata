#!/usr/bin/env python3
"""
Evidence Processing Agent - Task 5
Accepts evidence uploads, validates against controls, and resolves compliance gaps
"""

import os
import hashlib
from typing import Dict, List, Optional, Any, Union
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path

from phi.agent import Agent
from phi.model.groq import Groq
from phi.tools import Toolkit
from phi.memory import AgentMemory
from phi.storage.agent.json import JsonFileAgentStorage

from pymongo import MongoClient
from pydantic import BaseModel, Field
from dotenv import load_dotenv

load_dotenv()

class EvidenceType(Enum):
    """Types of evidence that can be uploaded"""
    DOCUMENT = "document"
    SCREENSHOT = "screenshot"
    LOG_FILE = "log_file"
    REPORT = "report"
    CERTIFICATE = "certificate"
    POLICY = "policy"
    PROCEDURE = "procedure"
    TRAINING_RECORD = "training_record"
    AUDIT_REPORT = "audit_report"
    SYSTEM_CONFIG = "system_config"

class EvidenceStatus(Enum):
    """Status of evidence processing"""
    UPLOADED = "uploaded"
    PROCESSING = "processing"
    VALIDATED = "validated"
    REJECTED = "rejected"
    APPROVED = "approved"
    ARCHIVED = "archived"

class ComplianceStatus(Enum):
    """Compliance status after evidence evaluation"""
    COMPLIANT = "compliant"
    NON_COMPLIANT = "non_compliant"
    PARTIALLY_COMPLIANT = "partially_compliant"
    PENDING_REVIEW = "pending_review"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"

class A2AMessage(BaseModel):
    """Agent-to-Agent Communication Message"""
    message_id: str
    source_agent: str
    target_agent: str
    message_type: str
    payload: Dict[str, Any]
    timestamp: datetime = Field(default_factory=datetime.now)
    requires_response: bool = True

class EvidenceProcessingToolkit(Toolkit):
    """Toolkit for evidence processing and gap resolution"""
    
    def __init__(self):
        super().__init__(name="evidence_processing")
        
        # MongoDB connection
        self.mongo_url = os.getenv("MONGODB_URL")
        self.database_name = os.getenv("MONGODB_DATABASE", "csvDB")
        self.controls_collection = os.getenv("MONGODB_CONTROLS_COLLECTION", "controls")
        self.evidence_collection = "evidence_repository"
        self.compliance_records_collection = "compliancerecords"
        self.gap_resolution_collection = "gap_resolutions"
        
        # Evidence storage directory
        self.evidence_storage_path = Path("evidence_storage")
        self.evidence_storage_path.mkdir(exist_ok=True)
        
        # Initialize MongoDB client
        try:
            self.client = MongoClient(self.mongo_url)
            self.db = self.client[self.database_name]
            self._ensure_collections()
            print(f"Evidence Processing Agent connected to MongoDB: {self.database_name}")
        except Exception as e:
            print(f"MongoDB connection error: {e}")
    
    def _ensure_collections(self):
        """Ensure evidence-related collections exist"""
        collections = self.db.list_collection_names()
        
        required_collections = [
            self.evidence_collection,
            self.gap_resolution_collection
        ]
        
        for collection in required_collections:
            if collection not in collections:
                self.db.create_collection(collection)
                print(f"Created collection: {collection}")
        
        # Create indexes
        self.db[self.evidence_collection].create_index([("control_id", 1)])
        self.db[self.evidence_collection].create_index([("evidence_status", 1)])
        self.db[self.gap_resolution_collection].create_index([("control_id", 1)])
    
    def process_evidence_upload(
        self,
        control_id: str,
        evidence_type: str,
        evidence_description: str,
        file_content: Optional[str] = None,
        file_name: Optional[str] = None,
        uploaded_by: str = "system_user",
        additional_metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Process uploaded evidence for a control"""
        try:
            # Validate control exists
            control = self.db[self.controls_collection].find_one({
                "$or": [
                    {"controlID": control_id},
                    {"control_id": control_id}
                ]
            })
            
            if not control:
                return {
                    "success": False,
                    "message": f"Control {control_id} not found"
                }
            
            # Generate evidence ID
            evidence_id = f"EVD-{control_id}-{datetime.now().strftime('%Y%m%d%H%M%S')}"
            
            # Store file if provided
            file_hash = None
            stored_file_path = None
            
            if file_content and file_name:
                file_hash = hashlib.md5(file_content.encode()).hexdigest()
                stored_file_path = self.evidence_storage_path / f"{evidence_id}_{file_name}"
                
                # Store file (in production, use proper file storage)
                with open(stored_file_path, 'w') as f:
                    f.write(file_content)
            
            # Create evidence record
            evidence_record = {
                "evidence_id": evidence_id,
                "control_id": control_id,
                "evidence_type": evidence_type,
                "evidence_description": evidence_description,
                "file_name": file_name,
                "file_hash": file_hash,
                "stored_file_path": str(stored_file_path) if stored_file_path else None,
                "uploaded_by": uploaded_by,
                "upload_date": datetime.now(),
                "evidence_status": EvidenceStatus.UPLOADED.value,
                "validation_results": {},
                "compliance_impact": {},
                "additional_metadata": additional_metadata or {}
            }
            
            # Save to database
            result = self.db[self.evidence_collection].insert_one(evidence_record)
            
            if result.inserted_id:
                evidence_record["_id"] = str(result.inserted_id)
                
                # Trigger evidence validation
                validation_result = self._validate_evidence(evidence_record, control)
                
                return {
                    "success": True,
                    "evidence_id": evidence_id,
                    "evidence_record": evidence_record,
                    "validation_result": validation_result,
                    "message": f"Evidence {evidence_id} uploaded and validated"
                }
            else:
                return {
                    "success": False,
                    "message": "Failed to store evidence record"
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": f"Error processing evidence upload for control {control_id}"
            }
    
    def _validate_evidence(
        self, 
        evidence_record: Dict[str, Any], 
        control: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Validate uploaded evidence against control requirements"""
        try:
            control_id = evidence_record["control_id"]
            evidence_type = evidence_record["evidence_type"]
            evidence_description = evidence_record["evidence_description"]
            
            # Update evidence status to processing
            self.db[self.evidence_collection].update_one(
                {"evidence_id": evidence_record["evidence_id"]},
                {"$set": {"evidence_status": EvidenceStatus.PROCESSING.value}}
            )
            
            # Validation logic based on evidence type and control requirements
            validation_results = {
                "validation_passed": False,
                "validation_score": 0,
                "validation_details": [],
                "compliance_gaps_resolved": [],
                "remaining_gaps": []
            }
            
            # Get control requirements for validation
            control_requirements = self._get_control_requirements(control)
            
            # Validate evidence against requirements
            for requirement in control_requirements:
                requirement_check = self._check_evidence_against_requirement(
                    evidence_record, requirement
                )
                validation_results["validation_details"].append(requirement_check)
                
                if requirement_check["satisfied"]:
                    validation_results["compliance_gaps_resolved"].append(requirement_check["requirement"])
                else:
                    validation_results["remaining_gaps"].append(requirement_check["requirement"])
            
            # Calculate validation score
            total_requirements = len(control_requirements)
            satisfied_requirements = len(validation_results["compliance_gaps_resolved"])
            
            if total_requirements > 0:
                validation_results["validation_score"] = round(
                    (satisfied_requirements / total_requirements) * 100, 2
                )
            
            validation_results["validation_passed"] = validation_results["validation_score"] >= 70
            
            # Update evidence record with validation results
            evidence_status = EvidenceStatus.VALIDATED.value if validation_results["validation_passed"] else EvidenceStatus.REJECTED.value
            
            self.db[self.evidence_collection].update_one(
                {"evidence_id": evidence_record["evidence_id"]},
                {
                    "$set": {
                        "evidence_status": evidence_status,
                        "validation_results": validation_results,
                        "validation_date": datetime.now()
                    }
                }
            )
            
            # Process compliance impact
            compliance_impact = self._assess_compliance_impact(
                control_id, validation_results, evidence_record
            )
            
            return {
                "success": True,
                "validation_results": validation_results,
                "compliance_impact": compliance_impact,
                "evidence_status": evidence_status
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": "Error validating evidence"
            }
    
    def _get_control_requirements(self, control: Dict[str, Any]) -> List[Dict[str, str]]:
        """Extract requirements from control for validation"""
        
        # Check for enhanced control requirements (from policy agent)
        requirements = []
        
        if "complianceRequirements" in control:
            for req in control["complianceRequirements"]:
                requirements.append({
                    "requirement": req,
                    "type": "compliance",
                    "source": "policy_enhancement"
                })
        
        # Extract requirements from control statement
        control_statement = control.get("controlStatement", "")
        statement_requirements = self._extract_requirements_from_statement(control_statement)
        requirements.extend(statement_requirements)
        
        # Add default requirements based on control type/domain
        domain = control.get("domain", "general")
        default_requirements = self._get_default_requirements_by_domain(domain)
        requirements.extend(default_requirements)
        
        return requirements
    
    def _extract_requirements_from_statement(self, statement: str) -> List[Dict[str, str]]:
        """Extract testable requirements from control statement"""
        requirements = []
        
        # Look for specific requirement patterns
        requirement_patterns = {
            "documentation": ["document", "record", "maintain", "policy"],
            "monitoring": ["monitor", "log", "track", "audit"],
            "training": ["train", "educate", "aware", "instruct"],
            "access": ["access", "authorize", "authenticate", "permission"],
            "review": ["review", "assess", "evaluate", "verify"]
        }
        
        statement_lower = statement.lower()
        
        for req_type, keywords in requirement_patterns.items():
            if any(keyword in statement_lower for keyword in keywords):
                requirements.append({
                    "requirement": f"{req_type.title()} evidence required based on control statement",
                    "type": req_type,
                    "source": "control_statement"
                })
        
        return requirements
    
    def _get_default_requirements_by_domain(self, domain: str) -> List[Dict[str, str]]:
        """Get default requirements based on compliance domain"""
        
        domain_requirements = {
            "access_control": [
                {"requirement": "User access reports or matrices", "type": "access", "source": "domain_default"},
                {"requirement": "Authentication logs or evidence", "type": "monitoring", "source": "domain_default"}
            ],
            "human_resource_security": [
                {"requirement": "Training completion records", "type": "training", "source": "domain_default"},
                {"requirement": "HR policy documentation", "type": "documentation", "source": "domain_default"}
            ],
            "operations_security": [
                {"requirement": "System logs and monitoring evidence", "type": "monitoring", "source": "domain_default"},
                {"requirement": "Operational procedures documentation", "type": "documentation", "source": "domain_default"}
            ]
        }
        
        return domain_requirements.get(domain, [
            {"requirement": "Supporting documentation", "type": "documentation", "source": "general_default"}
        ])
    
    def _check_evidence_against_requirement(
        self, 
        evidence_record: Dict[str, Any], 
        requirement: Dict[str, str]
    ) -> Dict[str, Any]:
        """Check if evidence satisfies a specific requirement"""
        
        evidence_type = evidence_record["evidence_type"]
        evidence_description = evidence_record["evidence_description"].lower()
        requirement_text = requirement["requirement"].lower()
        requirement_type = requirement["type"]
        
        # Evidence type matching
        type_match_score = 0
        
        type_mappings = {
            "documentation": ["document", "policy", "procedure"],
            "monitoring": ["log_file", "report", "system_config"],
            "training": ["training_record", "certificate"],
            "access": ["report", "system_config", "screenshot"],
            "compliance": ["audit_report", "certificate", "document"]
        }
        
        if requirement_type in type_mappings:
            if evidence_type in type_mappings[requirement_type]:
                type_match_score = 50
        
        # Description matching
        description_match_score = 0
        requirement_keywords = requirement_text.split()
        
        for keyword in requirement_keywords:
            if len(keyword) > 3 and keyword in evidence_description:
                description_match_score += 10
        
        # Calculate total match score
        total_score = min(type_match_score + description_match_score, 100)
        satisfied = total_score >= 60  # 60% threshold
        
        return {
            "requirement": requirement["requirement"],
            "requirement_type": requirement_type,
            "evidence_type": evidence_type,
            "match_score": total_score,
            "satisfied": satisfied,
            "details": f"Type match: {type_match_score}, Description match: {description_match_score}"
        }
    
    def _assess_compliance_impact(
        self, 
        control_id: str, 
        validation_results: Dict[str, Any],
        evidence_record: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Assess impact of evidence on overall compliance status"""
        try:
            # Determine new compliance status based on validation
            if validation_results["validation_score"] >= 90:
                new_status = ComplianceStatus.COMPLIANT.value
            elif validation_results["validation_score"] >= 70:
                new_status = ComplianceStatus.PARTIALLY_COMPLIANT.value
            elif validation_results["validation_score"] >= 50:
                new_status = ComplianceStatus.PENDING_REVIEW.value
            else:
                new_status = ComplianceStatus.INSUFFICIENT_EVIDENCE.value
            
            # Update compliance record
            compliance_update = {
                "control_id": control_id,
                "compliance_status": new_status,
                "last_evidence_date": evidence_record["upload_date"],
                "validation_score": validation_results["validation_score"],
                "gaps_resolved": validation_results["compliance_gaps_resolved"],
                "remaining_gaps": validation_results["remaining_gaps"],
                "supporting_evidence": [evidence_record["evidence_id"]],
                "updated_date": datetime.now()
            }
            
            # Upsert compliance record
            self.db[self.compliance_records_collection].update_one(
                {"control_id": control_id},
                {"$set": compliance_update},
                upsert=True
            )
            
            return {
                "success": True,
                "new_compliance_status": new_status,
                "validation_score": validation_results["validation_score"],
                "gaps_resolved_count": len(validation_results["compliance_gaps_resolved"]),
                "remaining_gaps_count": len(validation_results["remaining_gaps"])
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": "Error assessing compliance impact"
            }
    
    def resolve_compliance_gaps(
        self,
        control_id: str,
        gap_resolution_notes: Optional[str] = None
    ) -> Dict[str, Any]:
        """Resolve compliance gaps for a control based on available evidence"""
        try:
            # Get all validated evidence for this control
            evidence_records = list(self.db[self.evidence_collection].find({
                "control_id": control_id,
                "evidence_status": EvidenceStatus.VALIDATED.value
            }))
            
            if not evidence_records:
                return {
                    "success": False,
                    "message": f"No validated evidence found for control {control_id}"
                }
            
            # Analyze gaps across all evidence
            all_resolved_gaps = []
            all_remaining_gaps = []
            total_validation_score = 0
            
            for evidence in evidence_records:
                validation_results = evidence.get("validation_results", {})
                all_resolved_gaps.extend(validation_results.get("compliance_gaps_resolved", []))
                all_remaining_gaps.extend(validation_results.get("remaining_gaps", []))
                total_validation_score += validation_results.get("validation_score", 0)
            
            # Calculate overall compliance score
            avg_validation_score = total_validation_score / len(evidence_records) if evidence_records else 0
            
            # Remove duplicates
            unique_resolved_gaps = list(set(all_resolved_gaps))
            unique_remaining_gaps = list(set(all_remaining_gaps))
            
            # Determine final compliance status
            if avg_validation_score >= 90 and len(unique_remaining_gaps) == 0:
                final_status = ComplianceStatus.COMPLIANT.value
            elif avg_validation_score >= 70:
                final_status = ComplianceStatus.PARTIALLY_COMPLIANT.value
            else:
                final_status = ComplianceStatus.INSUFFICIENT_EVIDENCE.value
            
            # Create gap resolution record
            resolution_record = {
                "control_id": control_id,
                "resolution_date": datetime.now(),
                "gaps_resolved": unique_resolved_gaps,
                "remaining_gaps": unique_remaining_gaps,
                "final_compliance_status": final_status,
                "average_validation_score": round(avg_validation_score, 2),
                "evidence_count": len(evidence_records),
                "evidence_ids": [e["evidence_id"] for e in evidence_records],
                "resolution_notes": gap_resolution_notes,
                "resolved_by": "evidence_processing_agent"
            }
            
            # Save resolution record
            self.db[self.gap_resolution_collection].insert_one(resolution_record)
            
            # Update control compliance status
            self.db[self.compliance_records_collection].update_one(
                {"control_id": control_id},
                {
                    "$set": {
                        "compliance_status": final_status,
                        "gaps_resolved": unique_resolved_gaps,
                        "remaining_gaps": unique_remaining_gaps,
                        "last_gap_resolution_date": datetime.now(),
                        "validation_score": round(avg_validation_score, 2)
                    }
                },
                upsert=True
            )
            
            return {
                "success": True,
                "control_id": control_id,
                "final_compliance_status": final_status,
                "gaps_resolved": unique_resolved_gaps,
                "remaining_gaps": unique_remaining_gaps,
                "validation_score": round(avg_validation_score, 2),
                "evidence_count": len(evidence_records),
                "message": f"Gap resolution completed for control {control_id}"
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": f"Error resolving gaps for control {control_id}"
            }
    
    def get_evidence_summary(self, control_id: Optional[str] = None) -> Dict[str, Any]:
        """Get summary of evidence and compliance status"""
        try:
            query = {}
            if control_id:
                query = {"control_id": control_id}
            
            # Get evidence statistics
            evidence_stats = {
                "total_evidence": self.db[self.evidence_collection].count_documents(query),
                "by_status": {},
                "by_type": {},
                "recent_uploads": []
            }
            
            # Get evidence by status
            for status in EvidenceStatus:
                count = self.db[self.evidence_collection].count_documents({
                    **query, 
                    "evidence_status": status.value
                })
                evidence_stats["by_status"][status.value] = count
            
            # Get recent evidence uploads
            recent_evidence = list(self.db[self.evidence_collection].find(
                query,
                sort=[("upload_date", -1)],
                limit=5
            ))
            
            for evidence in recent_evidence:
                evidence["_id"] = str(evidence["_id"])
                evidence_stats["recent_uploads"].append({
                    "evidence_id": evidence["evidence_id"],
                    "control_id": evidence["control_id"],
                    "evidence_type": evidence["evidence_type"],
                    "upload_date": evidence["upload_date"],
                    "status": evidence["evidence_status"]
                })
            
            # Get compliance status summary if specific control requested
            compliance_summary = {}
            if control_id:
                compliance_record = self.db[self.compliance_records_collection].find_one(
                    {"control_id": control_id}
                )
                if compliance_record:
                    compliance_record["_id"] = str(compliance_record["_id"])
                    compliance_summary = compliance_record
            
            return {
                "success": True,
                "evidence_statistics": evidence_stats,
                "compliance_summary": compliance_summary,
                "query_scope": f"Control {control_id}" if control_id else "All controls"
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": "Error generating evidence summary"
            }

class EvidenceProcessingAgent:
    """
    Evidence Processing Agent - Handles evidence uploads and compliance gap resolution
    """
    
    def __init__(self, agent_id: str = "evidence_processing_agent"):
        self.agent_id = agent_id
        self.toolkit = EvidenceProcessingToolkit()
        
        # Initialize the PhiData agent
        self.agent = Agent(
            name="Evidence Processing Agent",
            agent_id=agent_id,
            model=Groq(id="llama-3.1-8b-instant"),
            
            tools=[self.toolkit],
            
            memory=AgentMemory(),
            storage=JsonFileAgentStorage(dir_path=f"tmp/{agent_id}_sessions"),
            add_history_to_messages=True,
            num_history_responses=3,
            
            description="""You are an Evidence Processing Agent specialized in validating 
            compliance evidence and resolving gaps. You process evidence uploads, validate 
            them against control requirements, and automatically update compliance status 
            based on evidence quality and coverage.""",
            
            instructions=[
                "Process evidence uploads and validate against control requirements",
                "Automatically assess compliance gaps and resolution based on evidence",
                "Update compliance status based on evidence validation results",
                "Provide detailed feedback on evidence quality and coverage",
                "Generate compliance summaries and gap analysis reports",
                "Coordinate with other agents for comprehensive compliance assessment",
                "Maintain audit trails for all evidence processing activities"
            ],
            
            markdown=True,
            show_tool_calls=True,
            debug_mode=os.getenv("AGENT_DEBUG_MODE", "False").lower() == "true"
        )
        
        print(f"Evidence Processing Agent '{agent_id}' initialized successfully")
    
    def process_evidence_request(self, operation: str, **kwargs) -> Dict[str, Any]:
        """
        Main method for evidence processing operations
        """
        
        operations = {
            "upload": "process uploaded evidence for a control",
            "validate": "validate evidence against control requirements",
            "resolve_gaps": "resolve compliance gaps based on available evidence",
            "summary": "generate evidence and compliance summary"
        }
        
        prompt = f"""
        **EVIDENCE PROCESSING REQUEST**
        
        **Operation**: {operation} - {operations.get(operation, 'evidence processing operation')}
        **Parameters**: {kwargs}
        
        Based on the operation, use the appropriate tool:
        
        - **upload**: Use process_evidence_upload to handle new evidence
        - **validate**: Validate evidence against control requirements
        - **resolve_gaps**: Use resolve_compliance_gaps to analyze and resolve gaps
        - **summary**: Use get_evidence_summary to generate status reports
        
        **RESPONSE FORMAT:**
        
        ## Evidence Processing Summary
        [Overview of evidence processing operation]
        
        ## Validation Results
        [Detailed validation outcomes and compliance impact]
        
        ## Gap Resolution Status
        [Current gaps and resolution recommendations]
        
        Execute the evidence processing operation and provide comprehensive results.
        """
        
        try:
            response = self.agent.run(prompt)
            return {
                "success": True,
                "agent_response": response.content,
                "operation": operation,
                "parameters": kwargs
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "operation": operation,
                "parameters": kwargs
            }
    
    def handle_a2a_message(self, message: A2AMessage) -> Dict[str, Any]:
        """
        Handle Agent-to-Agent messages for evidence processing
        """
        
        try:
            if message.message_type == "evidence_upload_notification":
                payload = message.payload
                
                result = self.toolkit.process_evidence_upload(
                    control_id=payload.get("control_id", ""),
                    evidence_type=payload.get("evidence_type", "document"),
                    evidence_description=payload.get("evidence_description", ""),
                    file_content=payload.get("file_content"),
                    file_name=payload.get("file_name"),
                    uploaded_by=payload.get("uploaded_by", "system_user")
                )
                
                return {
                    "success": result["success"],
                    "agent_response": f"Processed evidence upload: {result.get('message', '')}",
                    "evidence_id": result.get("evidence_id"),
                    "validation_result": result.get("validation_result"),
                    "message_id": message.message_id
                }
            
            elif message.message_type == "gap_resolution_request":
                payload = message.payload
                
                result = self.toolkit.resolve_compliance_gaps(
                    control_id=payload.get("control_id", ""),
                    gap_resolution_notes=payload.get("notes")
                )
                
                return {
                    "success": result["success"],
                    "agent_response": f"Gap resolution: {result.get('message', '')}",
                    "compliance_status": result.get("final_compliance_status"),
                    "gaps_resolved": result.get("gaps_resolved", []),
                    "message_id": message.message_id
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

if __name__ == "__main__":
    # Simple test when run directly
    print("Testing Evidence Processing Agent...")
    agent = EvidenceProcessingAgent()
    
    # Test evidence upload
    result = agent.toolkit.process_evidence_upload(
        control_id="IT-001",
        evidence_type="document",
        evidence_description="Multi-factor authentication policy document with implementation procedures",
        file_content="Sample MFA policy content...",
        file_name="MFA_Policy_v2.1.pdf"
    )
    
    print("Test result:", result["success"])
    if result["success"]:
        print(f"Evidence ID: {result['evidence_id']}")
        print(f"Validation Score: {result['validation_result']['validation_results']['validation_score']}")
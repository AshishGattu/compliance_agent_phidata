#!/usr/bin/env python3
"""
Control Generation Agent - Task 3
Generates NEW controls from policy documents based on department/query
Creates controls that don't exist in existing collections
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

from pymongo import MongoClient
from pydantic import BaseModel, Field
from dotenv import load_dotenv

# Import from your models file
from models.compliance_models import A2AMessage

load_dotenv()

class ControlGenerationToolkit(Toolkit):
    """Toolkit for generating NEW controls from policy documents"""
    
    def __init__(self):
        super().__init__(name="control_generation")
        
        # MongoDB connection
        self.mongo_url = os.getenv("MONGODB_URL")
        self.database_name = os.getenv("MONGODB_DATABASE", "csvDB")
        self.controls_collection = os.getenv("MONGODB_CONTROLS_COLLECTION", "controls")
        
        # Initialize MongoDB client
        try:
            self.client = MongoClient(self.mongo_url)
            self.db = self.client[self.database_name]
            print(f"Control Generation Agent connected to MongoDB: {self.database_name}")
        except Exception as e:
            print(f"MongoDB connection error: {e}")
            self.client = None
            self.db = None
    
    def get_existing_controls(self, department_id: Optional[str] = None) -> List[str]:
        """Get list of existing control IDs to avoid duplicates"""
        if not self.db:
            print("Error: No MongoDB connection.")
            return []
        try:
            query = {}
            if department_id:
                query = {"$or": [
                    {"departmentID": department_id},
                    {"department_id": department_id}
                ]}
            
            existing_controls = list(self.db[self.controls_collection].find(query, {
                "controlID": 1, 
                "control_id": 1, 
                "controlName": 1
            }))
            
            control_ids = []
            for control in existing_controls:
                if "controlID" in control:
                    control_ids.append(control["controlID"])
                if "control_id" in control:
                    control_ids.append(control["control_id"])
            
            return list(set(control_ids))
            
        except Exception as e:
            print(f"Error getting existing controls: {e}")
            return []
    
    def generate_control_id(self, department_id: str, existing_controls: List[str]) -> str:
        """Generate new unique control ID"""
        department_prefix = department_id.upper()
        
        # Find highest existing number for this department
        max_num = 0
        pattern = rf"{department_prefix}-(\d+)"
        
        for control_id in existing_controls:
            match = re.match(pattern, control_id)
            if match:
                num = int(match.group(1))
                max_num = max(max_num, num)
        
        # Generate new ID
        new_num = max_num + 1
        return f"{department_prefix}-{new_num:03d}"
    
    def generate_new_controls_from_policy(
        self,
        policy_content: str,
        department_id: str,
        query_context: Optional[str] = None,
        max_controls: int = 5
    ) -> Dict[str, Any]:
        """Generate NEW controls based on policy content and department"""
        if not self.db:
            return {"success": False, "error": "No MongoDB connection."}
            
        try:
            # Get existing controls to avoid duplicates
            existing_controls = self.get_existing_controls(department_id)
            
            # Analyze policy content for control requirements
            control_requirements = self._extract_control_requirements(
                policy_content, department_id, query_context
            )
            
            # Generate new controls
            generated_controls = []
            
            for i, requirement in enumerate(control_requirements[:max_controls]):
                # Generate unique control ID
                new_control_id = self.generate_control_id(department_id, existing_controls + [c["controlID"] for c in generated_controls])
                
                # Create new control
                new_control = {
                    "controlID": new_control_id,
                    "control_id": new_control_id,  # For compatibility
                    "controlName": requirement["name"],
                    "controlStatement": requirement["statement"],
                    "departmentID": department_id,
                    "department_id": department_id,  # For compatibility
                    "sourceSystemId": "Policy_Generated",
                    "createdAt": datetime.now(),
                    "updatedAt": datetime.now(),
                    "created_at": datetime.now(),
                    "updated_at": datetime.now(),
                    "policy_source": requirement.get("policy_reference", "Policy Document"),
                    "control_type": requirement.get("control_type", "administrative"),
                    "risk_level": requirement.get("risk_level", "medium"),
                    "implementation_status": "draft",
                    "generated_from_query": query_context or "Policy analysis",
                    "compliance_frameworks": requirement.get("frameworks", ["ISO_27001"]),
                    "control_objective": requirement.get("objective", ""),
                    "implementation_guidance": requirement.get("guidance", "")
                }
                
                generated_controls.append(new_control)
            
            return {
                "success": True,
                "controls_generated": len(generated_controls),
                "new_controls": generated_controls,
                "department": department_id,
                "existing_controls_count": len(existing_controls),
                "message": f"Generated {len(generated_controls)} new controls for department {department_id}"
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": f"Error generating controls for department {department_id}"
            }
    
    def _extract_control_requirements(
        self, 
        policy_content: str, 
        department_id: str, 
        query_context: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Extract control requirements from policy content"""
        
        requirements = []
        
        # Department-specific control patterns
        department_patterns = {
            "IT": {
                "patterns": [
                    "system", "network", "database", "application", "server",
                    "firewall", "antivirus", "backup", "encryption", "access control"
                ],
                "control_types": ["technical", "administrative"]
            },
            "HR": {
                "patterns": [
                    "employee", "personnel", "training", "background check",
                    "termination", "hiring", "confidentiality", "awareness"
                ],
                "control_types": ["administrative", "physical"]
            },
            "FINANCE": {
                "patterns": [
                    "financial", "audit", "segregation of duties", "approval",
                    "reconciliation", "budget", "expense", "payment"
                ],
                "control_types": ["administrative", "detective"]
            },
            "LEGAL": {
                "patterns": [
                    "compliance", "regulation", "contract", "legal review",
                    "documentation", "policy", "procedure", "governance"
                ],
                "control_types": ["administrative", "detective"]
            }
        }
        
        dept_config = department_patterns.get(department_id, {
            "patterns": ["control", "requirement", "must", "shall", "ensure"],
            "control_types": ["administrative"]
        })
        
        # Split policy into sentences for analysis
        sentences = re.split(r'[.!?]+', policy_content)
        
        # Find sentences containing control requirements
        control_sentences = []
        for sentence in sentences:
            sentence = sentence.strip()
            if len(sentence) < 20:  # Skip very short sentences
                continue
                
            # Check for requirement indicators
            requirement_indicators = ["must", "shall", "should", "required", "ensure", "implement"]
            if any(indicator in sentence.lower() for indicator in requirement_indicators):
                # Check for department-specific patterns
                if any(pattern in sentence.lower() for pattern in dept_config["patterns"]):
                    control_sentences.append(sentence)
        
        # Generate controls from selected sentences
        for i, sentence in enumerate(control_sentences[:5]):  # Limit to 5 controls
            requirement = self._create_control_from_sentence(
                sentence, department_id, dept_config, i + 1, query_context
            )
            requirements.append(requirement)
        
        return requirements
    
    def _create_control_from_sentence(
        self, 
        sentence: str, 
        department_id: str, 
        dept_config: Dict,
        control_number: int,
        query_context: Optional[str] = None
    ) -> Dict[str, Any]:
        """Create a control requirement from a policy sentence"""
        
        # Generate control name based on key terms
        key_terms = []
        sentence_lower = sentence.lower()
        
        # Extract key terms for control naming
        important_terms = [
            "access", "authentication", "authorization", "encryption", "backup",
            "monitoring", "training", "review", "approval", "segregation",
            "documentation", "incident", "vulnerability", "compliance"
        ]
        
        for term in important_terms:
            if term in sentence_lower:
                key_terms.append(term.title())
        
        # Generate control name
        if key_terms:
            control_name = f"{department_id} {' '.join(key_terms[:2])} Control"
        else:
            control_name = f"{department_id} Policy Requirement {control_number}"
        
        # Clean up the sentence for control statement
        control_statement = sentence.strip()
        if not control_statement.endswith('.'):
            control_statement += '.'
        
        # Determine control type and risk level
        control_type = "administrative"
        risk_level = "medium"
        
        if any(tech_term in sentence_lower for tech_term in ["system", "network", "database", "encryption"]):
            control_type = "technical"
            risk_level = "high"
        elif any(phys_term in sentence_lower for phys_term in ["facility", "physical", "premises"]):
            control_type = "physical"
        
        # Generate implementation guidance
        guidance_map = {
            "access": "Implement role-based access controls with regular reviews",
            "training": "Develop training program with completion tracking",
            "backup": "Establish backup procedures with regular testing",
            "monitoring": "Set up continuous monitoring with alerting",
            "encryption": "Use approved encryption standards and key management"
        }
        
        guidance = "Implement appropriate controls based on organizational risk assessment."
        for term, specific_guidance in guidance_map.items():
            if term in sentence_lower:
                guidance = specific_guidance
                break
        
        return {
            "name": control_name,
            "statement": control_statement,
            "control_type": control_type,
            "risk_level": risk_level,
            "objective": f"Ensure compliance with policy requirement for {department_id}",
            "guidance": guidance,
            "policy_reference": query_context or "Policy Document",
            "frameworks": ["ISO_27001", "Internal_Policy"]
        }
    
    def save_generated_controls(self, controls: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Save generated controls to MongoDB"""
        if not self.db:
            return {"success": False, "error": "No MongoDB connection."}
            
        try:
            if not controls:
                return {
                    "success": False,
                    "message": "No controls to save"
                }
            
            # Insert controls into database
            result = self.db[self.controls_collection].insert_many(controls)
            
            if result.inserted_ids:
                return {
                    "success": True,
                    "controls_saved": len(result.inserted_ids),
                    "inserted_ids": [str(id) for id in result.inserted_ids],
                    "message": f"Successfully saved {len(result.inserted_ids)} new controls"
                }
            else:
                return {
                    "success": False,
                    "message": "Failed to save controls to database"
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": "Error saving controls to database"
            }
    
    def generate_and_save_controls(
        self,
        policy_content: str,
        department_id: str,
        query_context: Optional[str] = None,
        max_controls: int = 3,
        auto_save: bool = False
    ) -> Dict[str, Any]:
        """Generate new controls and optionally save them"""
        
        # Generate controls
        generation_result = self.generate_new_controls_from_policy(
            policy_content, department_id, query_context, max_controls
        )
        
        if not generation_result["success"]:
            return generation_result
        
        # Auto-save if requested
        if auto_save:
            save_result = self.save_generated_controls(generation_result["new_controls"])
            generation_result.update({
                "save_result": save_result,
                "auto_saved": save_result["success"]
            })
        
        return generation_result

class ControlGenerationAgent:
    """
    Control Generation Agent - Creates new controls from policy documents
    """
    
    def __init__(self, agent_id: str = "control_generation_agent"):
        self.agent_id = agent_id
        self.toolkit = ControlGenerationToolkit()
        
        # Initialize the PhiData agent
        self.agent = Agent(
            name="Control Generation Agent",
            agent_id=agent_id,
            model=Groq(id="llama-3.1-8b-instant"),
            
            tools=[self.toolkit],
            
            memory=AgentMemory(),
            storage=JsonFileAgentStorage(dir_path=f"tmp/{agent_id}_sessions"),
            add_history_to_messages=True,
            num_history_responses=3,
            
            description="""You are a Control Generation Agent specialized in creating NEW 
            compliance controls from policy documents. You analyze policy content and generate 
            new controls that don't exist in the current control collections, ensuring they 
            are department-specific and unique.""",
            
            instructions=[
                "Generate NEW controls from policy documents that don't already exist",
                "Ensure all generated controls are unique and not duplicates",
                "Create department-specific controls based on policy requirements",
                "Generate appropriate control IDs, names, and statements",
                "Include implementation guidance and compliance framework mapping",
                "Verify controls don't conflict with existing ones before creation",
                "Format responses with clear control details and justification for creation"
            ],
            
            markdown=True,
            show_tool_calls=True,
            debug_mode=os.getenv("AGENT_DEBUG_MODE", "False").lower() == "true"
        )
        
        print(f"Control Generation Agent '{agent_id}' initialized successfully")
    
    def generate_controls_request(self, operation: str, **kwargs) -> Dict[str, Any]:
        """
        Main method for control generation operations
        """
        
        operations = {
            "generate": "generate new controls from policy content",
            "save": "save generated controls to database",
            "analyze": "analyze policy for potential new controls without generating"
        }
        
        prompt = f"""
        **CONTROL GENERATION REQUEST**
        
        **Operation**: {operation} - {operations.get(operation, 'control generation operation')}
        **Parameters**: {kwargs}
        
        Based on the operation, use the appropriate tool:
        
        - **generate**: Use generate_new_controls_from_policy to create new controls
        - **save**: Use save_generated_controls to store controls in database
        - **analyze**: Analyze policy content to identify potential control requirements
        
        **IMPORTANT REQUIREMENTS:**
        - Generate ONLY NEW controls that don't exist in current collections
        - Ensure controls are department-specific and relevant
        - Create unique control IDs following department prefix pattern
        - Include comprehensive control details and implementation guidance
        
        **RESPONSE FORMAT:**
        
        ## Control Generation Summary
        [Brief overview of controls generated]
        
        ## New Controls Created
        [Detailed information about each new control]
        
        ## Implementation Recommendations
        [Guidance for implementing the new controls]
        
        Execute the control generation operation and provide detailed results.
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
        Handle Agent-to-Agent messages for control generation
        """
        
        try:
            if message.message_type == "generate_new_controls_request":
                payload = message.payload
                
                result = self.toolkit.generate_new_controls_from_policy(
                    policy_content=payload.get("policy_content", ""),
                    department_id=payload.get("department_id", "IT"),
                    query_context=payload.get("query_context"),
                    max_controls=payload.get("max_controls", 3)
                )
                
                return {
                    "success": result["success"],
                    "agent_response": f"Generated {result.get('controls_generated', 0)} new controls",
                    "new_controls": result.get("new_controls", []),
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
    print("Testing Control Generation Agent...")
    agent = ControlGenerationAgent()
    
    test_policy = "IT systems must implement multi-factor authentication. Database access shall be logged and monitored continuously."
    
    result = agent.toolkit.generate_new_controls_from_policy(
        policy_content=test_policy,
        department_id="IT",
        query_context="MFA and Database Security Policy"
    )
    
    print("Test result:", result["success"])
    if result["success"]:
        print(f"Generated {result['controls_generated']} new controls")
        print(result['new_controls'])
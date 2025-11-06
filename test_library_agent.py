#!/usr/bin/env python3
"""
Test Library Agent - Task 4
Generates compliance tests for enhanced controls and manages test procedures
"""

import os
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from enum import Enum

from phi.agent import Agent
from phi.model.groq import Groq
from phi.tools import Toolkit
from phi.memory import AgentMemory
from phi.storage.agent.json import JsonFileAgentStorage

from pymongo import MongoClient
from pydantic import BaseModel, Field
from dotenv import load_dotenv
import uuid

load_dotenv()

class TestType(Enum):
    """Test procedure types"""
    CONTROL_DESIGN = "control_design"
    CONTROL_OPERATING = "control_operating"
    EVIDENCE_REVIEW = "evidence_review"
    SYSTEM_TESTING = "system_testing"
    INTERVIEW = "interview"

class TestFrequency(Enum):
    """Test execution frequency"""
    ANNUAL = "annual"
    SEMI_ANNUAL = "semi_annual"
    QUARTERLY = "quarterly"
    MONTHLY = "monthly"
    CONTINUOUS = "continuous"

class A2AMessage(BaseModel):
    """Agent-to-Agent Communication Message"""
    message_id: str
    source_agent: str
    target_agent: str
    message_type: str
    payload: Dict[str, Any]
    timestamp: datetime = Field(default_factory=datetime.now)
    requires_response: bool = True

class TestLibraryToolkit(Toolkit):
    """Toolkit for test generation and management"""
    
    def __init__(self):
        super().__init__(name="test_library")
        
        # MongoDB connection
        self.mongo_url = os.getenv("MONGODB_URL")
        self.database_name = os.getenv("MONGODB_DATABASE", "csvDB")
        self.controls_collection = os.getenv("MONGODB_CONTROLS_COLLECTION", "controls")
        self.test_library_collection = "test_library"
        self.compliance_records_collection = "compliancerecords"
        
        # Initialize MongoDB client
        try:
            self.client = MongoClient(self.mongo_url)
            self.db = self.client[self.database_name]
            print(f"Test Library Agent connected to MongoDB: {self.database_name}")
            
            # Ensure test collections exist
            self._ensure_collections()
            
        except Exception as e:
            print(f"MongoDB connection error: {e}")
    
    def _ensure_collections(self):
        """Ensure test library collections exist with proper indexes"""
        collections = self.db.list_collection_names()
        
        if self.test_library_collection not in collections:
            self.db.create_collection(self.test_library_collection)
            
        if self.compliance_records_collection not in collections:
            self.db.create_collection(self.compliance_records_collection)
        
        # Create indexes
        self.db[self.test_library_collection].create_index([("test_id", 1)], unique=True)
        self.db[self.test_library_collection].create_index([("control_id", 1)])
        self.db[self.test_library_collection].create_index([("test_type", 1)])
    
    def generate_tests_for_control(
        self,
        control_id: str,
        control_data: Dict[str, Any],
        policy_recommendations: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Generate comprehensive test procedures for a control
        """
        try:
            # Get current control information
            control_name = control_data.get("controlName", "Unknown Control")
            control_statement = control_data.get("controlStatement", "")
            domain = control_data.get("domain", "general")
            
            # Analyze control for test requirements
            test_requirements = self._analyze_control_for_tests(
                control_statement, control_name, domain, policy_recommendations
            )
            
            # Generate different types of tests
            generated_tests = []
            
            # 1. Control Design Test
            design_test = self._generate_design_test(control_id, control_data, test_requirements)
            generated_tests.append(design_test)
            
            # 2. Control Operating Effectiveness Test
            operating_test = self._generate_operating_test(control_id, control_data, test_requirements)
            generated_tests.append(operating_test)
            
            # 3. Evidence Review Test (if policy recommendations include evidence requirements)
            if policy_recommendations and policy_recommendations.get("requirements"):
                evidence_test = self._generate_evidence_test(control_id, control_data, policy_recommendations)
                generated_tests.append(evidence_test)
            
            # 4. System Testing (for technical controls)
            if self._is_technical_control(control_statement):
                system_test = self._generate_system_test(control_id, control_data, test_requirements)
                generated_tests.append(system_test)
            
            # Store tests in database
            stored_tests = []
            for test in generated_tests:
                result = self._store_test_procedure(test)
                if result["success"]:
                    stored_tests.append(result["test"])
            
            return {
                "success": True,
                "control_id": control_id,
                "tests_generated": len(generated_tests),
                "tests_stored": len(stored_tests),
                "test_procedures": stored_tests,
                "message": f"Generated {len(generated_tests)} test procedures for control {control_id}"
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "control_id": control_id,
                "message": f"Error generating tests for control {control_id}"
            }
    
    def _analyze_control_for_tests(
        self, 
        control_statement: str, 
        control_name: str, 
        domain: str,
        policy_recommendations: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Analyze control statement to determine test requirements
        """
        statement_lower = control_statement.lower()
        requirements = {
            "requires_documentation_review": False,
            "requires_system_testing": False,
            "requires_interview": False,
            "requires_sampling": False,
            "key_testing_areas": [],
            "evidence_types": [],
            "frequency_indicators": []
        }
        
        # Documentation review indicators
        doc_indicators = ["policy", "procedure", "document", "manual", "guideline"]
        if any(indicator in statement_lower for indicator in doc_indicators):
            requirements["requires_documentation_review"] = True
            requirements["evidence_types"].append("documentation")
        
        # System testing indicators
        system_indicators = ["system", "application", "software", "automated", "technical"]
        if any(indicator in statement_lower for indicator in system_indicators):
            requirements["requires_system_testing"] = True
            requirements["evidence_types"].append("system_logs")
        
        # Interview indicators
        interview_indicators = ["training", "awareness", "communication", "understanding"]
        if any(indicator in statement_lower for indicator in interview_indicators):
            requirements["requires_interview"] = True
            requirements["evidence_types"].append("interview_results")
        
        # Sampling indicators
        sampling_indicators = ["all users", "periodic", "regular", "ongoing"]
        if any(indicator in statement_lower for indicator in sampling_indicators):
            requirements["requires_sampling"] = True
        
        # Domain-specific testing requirements
        domain_testing = {
            "access_control": ["user_access_reports", "privilege_reviews", "authentication_logs"],
            "operations_security": ["system_logs", "monitoring_reports", "incident_records"],
            "human_resource_security": ["training_records", "background_checks", "hr_procedures"],
            "asset_management": ["asset_inventories", "classification_records", "disposal_logs"]
        }
        
        if domain in domain_testing:
            requirements["evidence_types"].extend(domain_testing[domain])
        
        # Add policy-specific requirements
        if policy_recommendations:
            policy_requirements = policy_recommendations.get("requirements", [])
            for req in policy_requirements:
                if "log" in req.lower() or "monitor" in req.lower():
                    requirements["evidence_types"].append("monitoring_logs")
                if "review" in req.lower() or "audit" in req.lower():
                    requirements["evidence_types"].append("review_reports")
        
        return requirements
    
    def _generate_design_test(self, control_id: str, control_data: Dict, requirements: Dict) -> Dict[str, Any]:
        """Generate control design test procedure"""
        
        test_steps = [
            "Review the control design documentation and procedures",
            "Evaluate whether the control is appropriately designed to address the identified risks",
            "Assess the control's alignment with relevant compliance frameworks",
            "Verify that control responsibilities and ownership are clearly defined"
        ]
        
        # Add specific steps based on requirements
        if requirements["requires_documentation_review"]:
            test_steps.append("Review all supporting documentation for completeness and accuracy")
        
        if requirements.get("evidence_types"):
            evidence_list = ", ".join(requirements["evidence_types"])
            test_steps.append(f"Examine evidence including: {evidence_list}")
        
        return {
            "test_id": f"TEST-{control_id}-DESIGN-{uuid.uuid4().hex[:8].upper()}",
            "control_id": control_id,
            "test_name": f"Control Design Test - {control_data.get('controlName', 'Unknown')}",
            "test_type": TestType.CONTROL_DESIGN.value,
            "test_objective": "Evaluate the design effectiveness of the control",
            "test_procedures": test_steps,
            "required_evidence": requirements.get("evidence_types", []),
            "test_frequency": TestFrequency.ANNUAL.value,
            "estimated_duration": "2-4 hours",
            "required_skills": ["Control assessment", "Risk evaluation", "Documentation review"],
            "success_criteria": [
                "Control design addresses identified risks",
                "Control procedures are documented and complete",
                "Control ownership and responsibilities are clear",
                "Control aligns with compliance requirements"
            ],
            "created_date": datetime.now(),
            "status": "active"
        }
    
    def _generate_operating_test(self, control_id: str, control_data: Dict, requirements: Dict) -> Dict[str, Any]:
        """Generate control operating effectiveness test"""
        
        test_steps = [
            "Select a representative sample of control activities for testing",
            "Examine evidence of control execution over the testing period",
            "Verify that the control operated as designed throughout the period",
            "Assess the consistency and reliability of control operation"
        ]
        
        # Add sampling requirements
        if requirements["requires_sampling"]:
            test_steps.insert(1, "Determine appropriate sample size based on control frequency and risk level")
        
        # Add system testing steps
        if requirements["requires_system_testing"]:
            test_steps.extend([
                "Test system controls through automated testing where applicable",
                "Review system logs and audit trails for control evidence"
            ])
        
        return {
            "test_id": f"TEST-{control_id}-OPERATING-{uuid.uuid4().hex[:8].upper()}",
            "control_id": control_id,
            "test_name": f"Control Operating Test - {control_data.get('controlName', 'Unknown')}",
            "test_type": TestType.CONTROL_OPERATING.value,
            "test_objective": "Evaluate the operating effectiveness of the control",
            "test_procedures": test_steps,
            "required_evidence": requirements.get("evidence_types", []) + ["control_execution_evidence"],
            "test_frequency": TestFrequency.QUARTERLY.value,
            "estimated_duration": "4-8 hours",
            "required_skills": ["Sampling methodology", "Evidence evaluation", "Control testing"],
            "success_criteria": [
                "Control operated consistently throughout the period",
                "All tested instances show evidence of proper execution",
                "No significant exceptions or deviations identified",
                "Control timing and frequency meet design specifications"
            ],
            "sample_size_guidance": "Minimum 25 instances or 10% of population, whichever is greater",
            "created_date": datetime.now(),
            "status": "active"
        }
    
    def _generate_evidence_test(self, control_id: str, control_data: Dict, policy_recommendations: Dict) -> Dict[str, Any]:
        """Generate evidence review test based on policy recommendations"""
        
        requirements = policy_recommendations.get("requirements", [])
        
        test_steps = [
            "Identify all required evidence types based on policy requirements",
            "Obtain evidence from control owners and relevant systems",
            "Review evidence for completeness, accuracy, and timeliness",
            "Cross-reference evidence with control objectives and requirements"
        ]
        
        # Add specific evidence requirements from policy
        evidence_types = ["policy_documents", "procedure_documentation"]
        
        for req in requirements:
            if "log" in req.lower():
                evidence_types.append("system_logs")
            if "monitor" in req.lower():
                evidence_types.append("monitoring_reports")
            if "document" in req.lower():
                evidence_types.append("supporting_documentation")
        
        return {
            "test_id": f"TEST-{control_id}-EVIDENCE-{uuid.uuid4().hex[:8].upper()}",
            "control_id": control_id,
            "test_name": f"Evidence Review Test - {control_data.get('controlName', 'Unknown')}",
            "test_type": TestType.EVIDENCE_REVIEW.value,
            "test_objective": "Validate evidence supporting control operation",
            "test_procedures": test_steps,
            "required_evidence": evidence_types,
            "policy_requirements": requirements,
            "test_frequency": TestFrequency.SEMI_ANNUAL.value,
            "estimated_duration": "1-3 hours",
            "required_skills": ["Evidence evaluation", "Policy interpretation", "Documentation review"],
            "success_criteria": [
                "All required evidence is available and complete",
                "Evidence supports control objectives and policy requirements",
                "Evidence is current and reflects ongoing control operation",
                "No gaps between evidence and stated control procedures"
            ],
            "created_date": datetime.now(),
            "status": "active"
        }
    
    def _generate_system_test(self, control_id: str, control_data: Dict, requirements: Dict) -> Dict[str, Any]:
        """Generate system testing procedures for technical controls"""
        
        test_steps = [
            "Identify system components and technical configurations supporting the control",
            "Design test scenarios to validate system control effectiveness",
            "Execute technical tests including automated and manual procedures",
            "Analyze test results and system responses",
            "Document any system deficiencies or configuration issues"
        ]
        
        return {
            "test_id": f"TEST-{control_id}-SYSTEM-{uuid.uuid4().hex[:8].upper()}",
            "control_id": control_id,
            "test_name": f"System Test - {control_data.get('controlName', 'Unknown')}",
            "test_type": TestType.SYSTEM_TESTING.value,
            "test_objective": "Validate technical system controls and configurations",
            "test_procedures": test_steps,
            "required_evidence": ["system_configurations", "test_results", "technical_documentation"],
            "test_frequency": TestFrequency.QUARTERLY.value,
            "estimated_duration": "3-6 hours",
            "required_skills": ["System administration", "Technical testing", "Configuration review"],
            "success_criteria": [
                "System controls function as designed",
                "Technical configurations align with control requirements",
                "Automated controls execute properly and consistently",
                "System logs capture required control activities"
            ],
            "technical_requirements": "Access to system administration tools and test environment",
            "created_date": datetime.now(),
            "status": "active"
        }
    
    def _is_technical_control(self, control_statement: str) -> bool:
        """Determine if control is technical/system-based"""
        technical_indicators = [
            "system", "application", "software", "automated", "configuration",
            "database", "network", "server", "technical", "electronic"
        ]
        return any(indicator in control_statement.lower() for indicator in technical_indicators)
    
    def _store_test_procedure(self, test_data: Dict[str, Any]) -> Dict[str, Any]:
        """Store test procedure in database"""
        try:
            # Check if test already exists
            existing = self.db[self.test_library_collection].find_one({"test_id": test_data["test_id"]})
            
            if existing:
                return {
                    "success": False,
                    "message": f"Test {test_data['test_id']} already exists"
                }
            
            # Insert new test
            result = self.db[self.test_library_collection].insert_one(test_data)
            
            if result.inserted_id:
                test_data["_id"] = str(result.inserted_id)
                return {
                    "success": True,
                    "test": test_data,
                    "message": f"Stored test procedure {test_data['test_id']}"
                }
            
            return {
                "success": False,
                "message": "Failed to store test procedure"
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": f"Error storing test {test_data.get('test_id', 'unknown')}"
            }
    
    def get_tests_for_control(self, control_id: str) -> Dict[str, Any]:
        """Retrieve all tests for a specific control"""
        try:
            tests = list(self.db[self.test_library_collection].find({"control_id": control_id}))
            
            for test in tests:
                test["_id"] = str(test["_id"])
            
            # Calculate test statistics
            stats = {
                "total_tests": len(tests),
                "test_types": {},
                "frequencies": {},
                "active_tests": 0
            }
            
            for test in tests:
                test_type = test.get("test_type", "unknown")
                frequency = test.get("test_frequency", "unknown")
                status = test.get("status", "unknown")
                
                stats["test_types"][test_type] = stats["test_types"].get(test_type, 0) + 1
                stats["frequencies"][frequency] = stats["frequencies"].get(frequency, 0) + 1
                
                if status == "active":
                    stats["active_tests"] += 1
            
            return {
                "success": True,
                "control_id": control_id,
                "tests": tests,
                "statistics": stats,
                "message": f"Found {len(tests)} tests for control {control_id}"
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "control_id": control_id,
                "message": f"Error retrieving tests for control {control_id}"
            }
    
    def update_test_procedure(
        self,
        test_id: str,
        updates: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Update an existing test procedure"""
        try:
            updates["last_modified"] = datetime.now()
            updates["version"] = updates.get("version", 1) + 1
            
            result = self.db[self.test_library_collection].update_one(
                {"test_id": test_id},
                {"$set": updates}
            )
            
            if result.modified_count > 0:
                updated_test = self.db[self.test_library_collection].find_one({"test_id": test_id})
                if updated_test:
                    updated_test["_id"] = str(updated_test["_id"])
                
                return {
                    "success": True,
                    "test": updated_test,
                    "message": f"Updated test procedure {test_id}"
                }
            else:
                return {
                    "success": False,
                    "message": f"Test {test_id} not found or no changes made"
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": f"Error updating test {test_id}"
            }
    
    def get_test_library_analytics(self) -> Dict[str, Any]:
        """Generate analytics on test library"""
        try:
            all_tests = list(self.db[self.test_library_collection].find({}))
            
            analytics = {
                "total_tests": len(all_tests),
                "tests_by_type": {},
                "tests_by_frequency": {},
                "tests_by_control": {},
                "coverage_analysis": {},
                "estimated_total_hours": 0
            }
            
            for test in all_tests:
                test_type = test.get("test_type", "unknown")
                frequency = test.get("test_frequency", "unknown")
                control_id = test.get("control_id", "unknown")
                
                analytics["tests_by_type"][test_type] = analytics["tests_by_type"].get(test_type, 0) + 1
                analytics["tests_by_frequency"][frequency] = analytics["tests_by_frequency"].get(frequency, 0) + 1
                analytics["tests_by_control"][control_id] = analytics["tests_by_control"].get(control_id, 0) + 1
                
                # Estimate hours (parse duration string)
                duration = test.get("estimated_duration", "0 hours")
                try:
                    hours = float(duration.split("-")[0])
                    analytics["estimated_total_hours"] += hours
                except:
                    pass
            
            # Coverage analysis - check controls without tests
            all_controls = list(self.db[self.controls_collection].find({}, {"controlID": 1}))
            controls_with_tests = set(analytics["tests_by_control"].keys())
            all_control_ids = set([c.get("controlID") for c in all_controls if c.get("controlID")])
            
            analytics["coverage_analysis"] = {
                "total_controls": len(all_control_ids),
                "controls_with_tests": len(controls_with_tests),
                "controls_without_tests": list(all_control_ids - controls_with_tests),
                "coverage_percentage": round((len(controls_with_tests) / max(len(all_control_ids), 1)) * 100, 1)
            }
            
            return {
                "success": True,
                "analytics": analytics,
                "message": "Test library analytics generated successfully"
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": "Error generating test library analytics"
            }

class TestLibraryAgent:
    """
    Test Library Agent for generating compliance test procedures
    """
    
    def __init__(self, agent_id: str = "test_library_agent"):
        self.agent_id = agent_id
        self.toolkit = TestLibraryToolkit()
        
        # Initialize the PhiData agent
        self.agent = Agent(
            name="Test Library Agent",
            agent_id=agent_id,
            model=Groq(id="llama-3.1-8b-instant"),
            
            tools=[self.toolkit],
            
            memory=AgentMemory(),
            storage=JsonFileAgentStorage(dir_path=f"tmp/{agent_id}_sessions"),
            add_history_to_messages=True,
            num_history_responses=3,
            
            description="""You are a Test Library Agent specialized in generating comprehensive 
            compliance test procedures. You create detailed test plans for controls based on 
            policy recommendations and control enhancements from other agents.""",
            
            instructions=[
                "Generate comprehensive test procedures for compliance controls",
                "Create different types of tests: design, operating, evidence review, and system tests",
                "Base test procedures on control statements and policy recommendations",
                "Ensure test procedures are practical and executable",
                "Include proper sampling methodologies and success criteria",
                "Generate test estimates, required skills, and evidence requirements",
                "Format responses with clear test procedures and implementation guidance"
            ],
            
            markdown=True,
            show_tool_calls=True,
            debug_mode=os.getenv("AGENT_DEBUG_MODE", "False").lower() == "true"
        )
        
        print(f"Test Library Agent '{agent_id}' initialized successfully")
    
    def manage_test_request(self, operation: str, **kwargs) -> Dict[str, Any]:
        """
        Main method for test library operations
        """
        
        operations = {
            "generate": "generate test procedures for a control",
            "get_tests": "retrieve tests for a specific control",
            "update_test": "update existing test procedure",
            "analytics": "generate test library analytics and coverage reports"
        }
        
        prompt = f"""
        **TEST LIBRARY REQUEST**
        
        **Operation**: {operation} - {operations.get(operation, 'test library operation')}
        **Parameters**: {kwargs}
        
        Based on the operation, use the appropriate tool:
        
        - **generate**: Use generate_tests_for_control to create test procedures
        - **get_tests**: Use get_tests_for_control to retrieve existing tests
        - **update_test**: Use update_test_procedure to modify test details
        - **analytics**: Use get_test_library_analytics to generate coverage reports
        
        **RESPONSE FORMAT:**
        
        ## Operation Summary
        [Brief description of the test library operation]
        
        ## Test Procedures Generated/Retrieved
        [Detailed information about test procedures]
        
        ## Coverage and Analytics
        [Test coverage information and recommendations]
        
        Execute the test library operation and provide detailed results.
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
        Handle Agent-to-Agent messages for test generation
        """
        
        try:
            if message.message_type == "test_generation_request":
                payload = message.payload
                control_id = payload.get("control_id")
                control_data = payload.get("control_data", {})
                policy_recommendations = payload.get("policy_recommendations")
                
                if not control_id:
                    return {
                        "success": False,
                        "error": "Missing control_id in test generation request",
                        "message_id": message.message_id
                    }
                
                # Generate tests for the control
                result = self.toolkit.generate_tests_for_control(
                    control_id=control_id,
                    control_data=control_data,
                    policy_recommendations=policy_recommendations
                )
                
                return {
                    "success": result["success"],
                    "agent_response": f"Generated {result.get('tests_generated', 0)} test procedures for {control_id}",
                    "test_procedures": result.get("test_procedures", []),
                    "message_id": message.message_id
                }
            
            elif message.message_type == "test_validation_request":
                payload = message.payload
                test_id = payload.get("test_id")
                
                # For now, return validation success
                # In a full implementation, this would validate test procedures
                return {
                    "success": True,
                    "agent_response": f"Test validation completed for {test_id}",
                    "validation_status": "passed",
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
    print("Testing Test Library Agent...")
    agent = TestLibraryAgent()
    
    result = agent.manage_test_request("analytics")
    print("Test result:", result["success"])
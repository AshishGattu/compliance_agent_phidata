#!/usr/bin/env python3
"""
Test Generation Agent - Task 4 (CSV Format)
Generates NEW tests from policy documents matching your CSV structure
Output format: _id, ControlID, DepartmentID, TestId, TestHeader, Test
"""

import os
import re
from typing import Dict, List, Optional, Any
from datetime import datetime
from bson import ObjectId

from phi.agent import Agent
from phi.model.groq import Groq
from phi.tools import Toolkit
from phi.memory import AgentMemory
from phi.storage.agent.json import JsonFileAgentStorage

from pymongo import MongoClient
from pydantic import BaseModel, Field
from dotenv import load_dotenv

load_dotenv()

class A2AMessage(BaseModel):
    """Agent-to-Agent Communication Message"""
    message_id: str
    source_agent: str
    target_agent: str
    message_type: str
    payload: Dict[str, Any]
    timestamp: datetime = Field(default_factory=datetime.now)
    requires_response: bool = True

class TestGenerationToolkit(Toolkit):
    """Toolkit for generating NEW tests matching CSV format"""
    
    def __init__(self):
        super().__init__(name="test_generation_csv")
        
        # MongoDB connection
        self.mongo_url = os.getenv("MONGODB_URL")
        self.database_name = os.getenv("MONGODB_DATABASE", "csvDB")
        self.controls_collection = os.getenv("MONGODB_CONTROLS_COLLECTION", "controls")
        self.test_collection = os.getenv("MONGODB_TEST_COLLECTION", "complianceDB_test")
        
        # Initialize MongoDB client
        try:
            self.client = MongoClient(self.mongo_url)
            self.db = self.client[self.database_name]
            print(f"Test Generation Agent connected to MongoDB: {self.database_name}")
            print(f"Test collection: {self.test_collection}")
        except Exception as e:
            print(f"MongoDB connection error: {e}")
    
    def get_existing_tests(self, control_id: Optional[str] = None) -> List[str]:
        """Get existing test IDs to avoid duplicates"""
        try:
            query = {}
            if control_id:
                query = {"ControlID": control_id}
            
            existing_tests = list(self.db[self.test_collection].find(query, {"TestId": 1}))
            test_ids = [test.get("TestId", "") for test in existing_tests if test.get("TestId")]
            
            return test_ids
            
        except Exception as e:
            print(f"Error getting existing tests: {e}")
            return []
    
    def generate_test_id(self, control_id: str, test_type: str, existing_tests: List[str]) -> str:
        """Generate unique test ID"""
        base_id = f"{control_id}-{test_type.upper()}"
        
        # Find highest existing number for this control and test type
        max_num = 0
        pattern = rf"{re.escape(base_id)}-(\d+)"
        
        for test_id in existing_tests:
            match = re.match(pattern, test_id)
            if match:
                num = int(match.group(1))
                max_num = max(max_num, num)
        
        # Generate new ID
        new_num = max_num + 1
        return f"{base_id}-{new_num:03d}"
    
    def generate_new_tests_from_policy(
        self,
        policy_content: str,
        control_id: str,
        department_id: str,
        query_context: Optional[str] = None,
        max_tests: int = 3
    ) -> Dict[str, Any]:
        """Generate NEW tests based on policy content matching CSV format"""
        try:
            # Get existing tests to avoid duplicates
            existing_tests = self.get_existing_tests(control_id)
            
            # Analyze policy content for test requirements
            test_requirements = self._extract_test_requirements(
                policy_content, control_id, department_id, query_context
            )
            
            # Generate new tests in CSV format
            generated_tests = []
            
            for i, requirement in enumerate(test_requirements[:max_tests]):
                # Generate unique test ID
                test_id = self.generate_test_id(
                    control_id, 
                    requirement["test_type"], 
                    existing_tests + [t["TestId"] for t in generated_tests]
                )
                
                # Create new test in CSV format
                new_test = {
                    "_id": str(ObjectId()),  # MongoDB ObjectId as string
                    "ControlID": control_id,
                    "DepartmentID": department_id,
                    "TestId": test_id,
                    "TestHeader": requirement["header"],
                    "Test": requirement["test_procedure"]
                }
                
                generated_tests.append(new_test)
            
            return {
                "success": True,
                "tests_generated": len(generated_tests),
                "new_tests": generated_tests,
                "control_id": control_id,
                "department": department_id,
                "existing_tests_count": len(existing_tests),
                "message": f"Generated {len(generated_tests)} new tests for control {control_id}"
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": f"Error generating tests for control {control_id}"
            }
    
    def _extract_test_requirements(
        self,
        policy_content: str,
        control_id: str,
        department_id: str,
        query_context: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Extract test requirements from policy content"""
        
        requirements = []
        
        # Department-specific test patterns
        department_test_patterns = {
            "IT": {
                "test_types": ["TECH", "ACCESS", "LOG", "BACKUP"],
                "focus_areas": ["system configuration", "access controls", "logging", "backup procedures"]
            },
            "HR": {
                "test_types": ["TRAIN", "SCREEN", "TERM", "AWARE"],
                "focus_areas": ["training completion", "background screening", "termination process", "awareness programs"]
            },
            "FINANCE": {
                "test_types": ["APPROV", "RECON", "SEG", "AUDIT"],
                "focus_areas": ["approval workflows", "reconciliation", "segregation of duties", "audit trails"]
            },
            "LEGAL": {
                "test_types": ["COMP", "DOC", "REVIEW", "GOV"],
                "focus_areas": ["compliance verification", "documentation review", "legal review", "governance"]
            }
        }
        
        dept_config = department_test_patterns.get(department_id, {
            "test_types": ["GEN", "PROC", "DOC"],
            "focus_areas": ["general procedures", "process compliance", "documentation"]
        })
        
        # Analyze policy content for testable requirements
        sentences = re.split(r'[.!?]+', policy_content)
        testable_sentences = []
        
        for sentence in sentences:
            sentence = sentence.strip()
            if len(sentence) < 30:  # Skip very short sentences
                continue
            
            # Look for testable requirements (must, shall, verify, ensure, etc.)
            testable_indicators = [
                "must", "shall", "should", "required", "ensure", "implement",
                "verify", "validate", "check", "monitor", "review", "test"
            ]
            
            if any(indicator in sentence.lower() for indicator in testable_indicators):
                testable_sentences.append(sentence)
        
        # Generate tests from testable sentences
        for i, sentence in enumerate(testable_sentences[:len(dept_config["test_types"])]):
            test_type = dept_config["test_types"][i % len(dept_config["test_types"])]
            requirement = self._create_test_from_sentence(
                sentence, control_id, department_id, test_type, query_context
            )
            requirements.append(requirement)
        
        return requirements
    
    def _create_test_from_sentence(
        self,
        sentence: str,
        control_id: str,
        department_id: str,
        test_type: str,
        query_context: Optional[str] = None
    ) -> Dict[str, Any]:
        """Create a test requirement from policy sentence"""
        
        # Generate test header based on test type and content
        test_headers = {
            "TECH": "Technical Configuration Test",
            "ACCESS": "Access Control Verification Test",
            "LOG": "Logging and Monitoring Test", 
            "BACKUP": "Backup and Recovery Test",
            "TRAIN": "Training Compliance Test",
            "SCREEN": "Background Screening Test",
            "TERM": "Termination Process Test",
            "AWARE": "Awareness Program Test",
            "APPROV": "Approval Process Test",
            "RECON": "Reconciliation Test",
            "SEG": "Segregation of Duties Test",
            "AUDIT": "Audit Trail Test",
            "COMP": "Compliance Verification Test",
            "DOC": "Documentation Review Test",
            "REVIEW": "Policy Review Test",
            "GOV": "Governance Test",
            "GEN": "General Compliance Test",
            "PROC": "Process Verification Test"
        }
        
        header = test_headers.get(test_type, f"{test_type} Compliance Test")
        
        # Create comprehensive test procedure
        test_procedure = self._generate_test_procedure(sentence, test_type, department_id)
        
        return {
            "test_type": test_type,
            "header": header,
            "test_procedure": test_procedure
        }
    
    def _generate_test_procedure(self, policy_sentence: str, test_type: str, department_id: str) -> str:
        """Generate detailed test procedure"""
        
        # Base test procedure templates
        test_templates = {
            "TECH": """1. Review technical configuration requirements from policy
2. Obtain system configuration documentation and settings
3. Verify that technical controls are implemented as specified: {policy_requirement}
4. Test system functionality to ensure controls operate effectively
5. Document any configuration deviations or issues identified
6. Obtain screenshots or system reports as evidence of compliance
Acceptance Criteria: Technical configuration matches policy requirements and operates as designed.""",
            
            "ACCESS": """1. Obtain user access reports and permission matrices
2. Review access control policy requirements: {policy_requirement}
3. Select sample of users for access testing (minimum 25 or 10% of population)
4. Verify user access permissions align with job roles and responsibilities  
5. Test authentication mechanisms and access restrictions
6. Document exceptions and ensure appropriate approvals exist
Acceptance Criteria: All tested users have appropriate access levels with proper authorization.""",
            
            "LOG": """1. Identify logging requirements from policy: {policy_requirement}
2. Review system logging configurations and settings
3. Obtain log samples from relevant systems for testing period
4. Verify that required events are being logged completely and accurately
5. Test log integrity, retention, and monitoring procedures
6. Confirm log review processes are operating as designed
Acceptance Criteria: All required events are logged and monitoring is effective.""",
            
            "TRAIN": """1. Review training policy requirements: {policy_requirement}
2. Obtain training completion records for testing period
3. Select sample of employees for training compliance testing
4. Verify required training was completed timely and appropriately documented
5. Review training content for adequacy and relevance
6. Confirm training effectiveness through testing or assessment results
Acceptance Criteria: All selected employees completed required training per policy.""",
            
            "DOC": """1. Identify documentation requirements from policy: {policy_requirement}  
2. Obtain relevant documentation and procedure manuals
3. Review documentation for completeness, accuracy, and currency
4. Verify documentation is properly maintained and accessible
5. Test document control processes including version control and approvals
6. Confirm documentation meets policy requirements and regulatory standards
Acceptance Criteria: All required documentation exists, is current, and meets policy standards.""",

            "GEN": """1. Review general policy requirement: {policy_requirement}
2. Identify applicable controls and procedures for testing
3. Select appropriate sample size for testing activities
4. Execute test procedures to verify policy compliance
5. Document test results and any exceptions identified
6. Follow up on exceptions to ensure proper resolution
Acceptance Criteria: Policy requirements are being followed consistently across tested areas."""
        }
        
        # Get base template
        template = test_templates.get(test_type, test_templates["GEN"])
        
        # Insert policy requirement into template
        formatted_procedure = template.format(policy_requirement=policy_sentence.strip())
        
        return formatted_procedure
    
    def save_generated_tests(self, tests: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Save generated tests to MongoDB in CSV format"""
        try:
            if not tests:
                return {
                    "success": False,
                    "message": "No tests to save"
                }
            
            # Insert tests into database
            result = self.db[self.test_collection].insert_many(tests)
            
            if result.inserted_ids:
                return {
                    "success": True,
                    "tests_saved": len(result.inserted_ids),
                    "inserted_ids": [str(id) for id in result.inserted_ids],
                    "message": f"Successfully saved {len(result.inserted_ids)} new tests"
                }
            else:
                return {
                    "success": False,
                    "message": "Failed to save tests to database"
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": "Error saving tests to database"
            }
    
    def generate_tests_for_multiple_controls(
        self,
        controls: List[Dict[str, Any]],
        policy_content: str,
        query_context: Optional[str] = None
    ) -> Dict[str, Any]:
        """Generate tests for multiple controls at once"""
        try:
            all_tests = []
            generation_summary = {
                "total_controls": len(controls),
                "successful_generations": 0,
                "failed_generations": 0,
                "total_tests_generated": 0
            }
            
            for control in controls:
                control_id = control.get("controlID") or control.get("control_id")
                department_id = control.get("departmentID") or control.get("department_id", "GEN")
                
                if not control_id:
                    generation_summary["failed_generations"] += 1
                    continue
                
                # Generate tests for this control
                result = self.generate_new_tests_from_policy(
                    policy_content=policy_content,
                    control_id=control_id,
                    department_id=department_id,
                    query_context=query_context,
                    max_tests=2  # Limit per control when processing multiple
                )
                
                if result["success"]:
                    all_tests.extend(result["new_tests"])
                    generation_summary["successful_generations"] += 1
                    generation_summary["total_tests_generated"] += result["tests_generated"]
                else:
                    generation_summary["failed_generations"] += 1
            
            return {
                "success": True,
                "summary": generation_summary,
                "all_tests": all_tests,
                "message": f"Generated {generation_summary['total_tests_generated']} tests for {generation_summary['successful_generations']} controls"
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": "Error generating tests for multiple controls"
            }
    
    def get_test_statistics(self) -> Dict[str, Any]:
        """Get statistics about existing tests"""
        try:
            # Get all tests
            all_tests = list(self.db[self.test_collection].find())
            
            stats = {
                "total_tests": len(all_tests),
                "tests_by_department": {},
                "tests_by_control": {},
                "test_types": {},
                "recent_tests": 0
            }
            
            for test in all_tests:
                dept = test.get("DepartmentID", "Unknown")
                control = test.get("ControlID", "Unknown")
                test_id = test.get("TestId", "")
                
                # Department breakdown
                stats["tests_by_department"][dept] = stats["tests_by_department"].get(dept, 0) + 1
                
                # Control breakdown
                stats["tests_by_control"][control] = stats["tests_by_control"].get(control, 0) + 1
                
                # Test type extraction from TestId
                if "-" in test_id:
                    parts = test_id.split("-")
                    if len(parts) >= 2:
                        test_type = parts[1]
                        stats["test_types"][test_type] = stats["test_types"].get(test_type, 0) + 1
            
            return {
                "success": True,
                "statistics": stats,
                "message": f"Retrieved statistics for {stats['total_tests']} tests"
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": "Error retrieving test statistics"
            }

class TestGenerationAgent:
    """
    Test Generation Agent - Creates new tests from policy documents in CSV format
    """
    
    def __init__(self, agent_id: str = "test_generation_agent"):
        self.agent_id = agent_id
        self.toolkit = TestGenerationToolkit()
        
        # Initialize the PhiData agent
        self.agent = Agent(
            name="Test Generation Agent",
            agent_id=agent_id,
            model=Groq(id="llama-3.1-8b-instant"),
            
            tools=[self.toolkit],
            
            memory=AgentMemory(),
            storage=JsonFileAgentStorage(dir_path=f"tmp/{agent_id}_sessions"),
            add_history_to_messages=True,
            num_history_responses=3,
            
            description="""You are a Test Generation Agent specialized in creating NEW 
            compliance test procedures from policy documents. You generate tests in CSV 
            format matching the structure: _id, ControlID, DepartmentID, TestId, TestHeader, Test. 
            All generated tests are unique and don't duplicate existing ones.""",
            
            instructions=[
                "Generate NEW test procedures from policy documents that don't already exist",
                "Follow CSV format: _id, ControlID, DepartmentID, TestId, TestHeader, Test",
                "Create department-specific tests based on policy requirements",
                "Generate unique TestId values following pattern: CONTROLID-TESTTYPE-###",
                "Include comprehensive test procedures with step-by-step instructions",
                "Ensure tests are practical, executable, and include acceptance criteria",
                "Verify tests don't duplicate existing ones before creation"
            ],
            
            markdown=True,
            show_tool_calls=True,
            debug_mode=os.getenv("AGENT_DEBUG_MODE", "False").lower() == "true"
        )
        
        print(f"Test Generation Agent '{agent_id}' initialized successfully")
    
    def generate_tests_request(self, operation: str, **kwargs) -> Dict[str, Any]:
        """
        Main method for test generation operations
        """
        
        operations = {
            "generate": "generate new tests from policy content for specific control",
            "bulk_generate": "generate tests for multiple controls at once",
            "save": "save generated tests to database",
            "stats": "get statistics about existing tests"
        }
        
        prompt = f"""
        **TEST GENERATION REQUEST**
        
        **Operation**: {operation} - {operations.get(operation, 'test generation operation')}
        **Parameters**: {kwargs}
        
        Based on the operation, use the appropriate tool:
        
        - **generate**: Use generate_new_tests_from_policy for single control
        - **bulk_generate**: Use generate_tests_for_multiple_controls for multiple controls  
        - **save**: Use save_generated_tests to store tests in database
        - **stats**: Use get_test_statistics to analyze existing tests
        
        **CSV FORMAT REQUIREMENTS:**
        - _id: MongoDB ObjectId as string
        - ControlID: Control identifier (e.g., IT-001, HR-002)
        - DepartmentID: Department code (IT, HR, FINANCE, LEGAL)
        - TestId: Unique test identifier (ControlID-TESTTYPE-###)
        - TestHeader: Descriptive test name
        - Test: Detailed test procedure with steps and acceptance criteria
        
        **RESPONSE FORMAT:**
        
        ## Test Generation Summary
        [Overview of tests generated]
        
        ## Generated Tests (CSV Format)
        [Detailed test information in CSV structure]
        
        ## Quality Assurance
        [Verification that tests are unique and follow format]
        
        Execute the test generation operation and provide detailed results.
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
            if message.message_type == "generate_tests_from_policy":
                payload = message.payload
                
                result = self.toolkit.generate_new_tests_from_policy(
                    policy_content=payload.get("policy_content", ""),
                    control_id=payload.get("control_id", ""),
                    department_id=payload.get("department_id", "GEN"),
                    query_context=payload.get("query_context"),
                    max_tests=payload.get("max_tests", 3)
                )
                
                return {
                    "success": result["success"],
                    "agent_response": f"Generated {result.get('tests_generated', 0)} new tests in CSV format",
                    "new_tests": result.get("new_tests", []),
                    "message_id": message.message_id
                }
            
            elif message.message_type == "bulk_test_generation":
                payload = message.payload
                
                result = self.toolkit.generate_tests_for_multiple_controls(
                    controls=payload.get("controls", []),
                    policy_content=payload.get("policy_content", ""),
                    query_context=payload.get("query_context")
                )
                
                return {
                    "success": result["success"],
                    "agent_response": f"Generated tests for multiple controls: {result.get('summary', {})}",
                    "all_tests": result.get("all_tests", []),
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
    print("Testing Test Generation Agent...")
    agent = TestGenerationAgent()
    
    test_policy = "IT systems must implement multi-factor authentication and maintain access logs for audit purposes."
    
    result = agent.toolkit.generate_new_tests_from_policy(
        policy_content=test_policy,
        control_id="IT-001",
        department_id="IT",
        query_context="MFA and Audit Logging Policy"
    )
    
    print("Test result:", result["success"])
    if result["success"]:
        print(f"Generated {result['tests_generated']} new tests")
        for test in result["new_tests"]:
            print(f"Test: {test['TestId']} - {test['TestHeader']}")
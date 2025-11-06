#!/usr/bin/env python3
"""
Complete Policy → Control → Test Pipeline
Integrates policy analysis, new control generation, and new test generation
"""

import uuid
from datetime import datetime
from typing import Dict, Any, List

# Import your agents
from agents.policy_agent.policy_interpretation_agent import EnhancedPolicyInterpretationAgent, A2AMessage
from control_generation_agent import ControlGenerationAgent
from test_generation_agent_csv import TestGenerationAgent

class PolicyToControlTestPipeline:
    """Complete pipeline for policy-driven control and test generation"""
    
    def __init__(self):
        # Initialize all agents
        self.policy_agent = EnhancedPolicyInterpretationAgent("policy_agent")
        self.control_generator = ControlGenerationAgent("control_generation_agent")
        self.test_generator = TestGenerationAgent("test_generation_agent")
        
        print("Pipeline initialized with Policy → Control → Test agents")
    
    def process_policy_document(
        self,
        policy_text: str,
        department_id: str,
        query_context: str,
        max_controls: int = 3,
        auto_save: bool = False
    ) -> Dict[str, Any]:
        """
        Complete pipeline: Policy → New Controls → New Tests
        """
        
        print(f"\n{'='*60}")
        print(f"PROCESSING POLICY FOR DEPARTMENT: {department_id}")
        print(f"{'='*60}")
        
        pipeline_results = {
            "policy_analysis": {},
            "new_controls": [],
            "new_tests": [],
            "summary": {}
        }
        
        # Step 1: Analyze policy document
        print("\n1. Analyzing policy document...")
        
        policy_result = self.policy_agent.interpret_policy(
            query=query_context,
            frameworks=["iso_27001", "internal_policy"],
            control_id=None  # We're generating new controls
        )
        
        if policy_result["success"]:
            print("✓ Policy analysis completed")
            pipeline_results["policy_analysis"] = policy_result
        else:
            print(f"✗ Policy analysis failed: {policy_result.get('error')}")
            return pipeline_results
        
        # Step 2: Generate new controls from policy
        print(f"\n2. Generating new controls for department {department_id}...")
        
        control_result = self.control_generator.toolkit.generate_new_controls_from_policy(
            policy_content=policy_text,
            department_id=department_id,
            query_context=query_context,
            max_controls=max_controls
        )
        
        if control_result["success"]:
            print(f"✓ Generated {control_result['controls_generated']} new controls")
            pipeline_results["new_controls"] = control_result["new_controls"]
            
            # Display generated controls
            for i, control in enumerate(control_result["new_controls"], 1):
                print(f"  {i}. {control['controlID']}: {control['controlName']}")
        else:
            print(f"✗ Control generation failed: {control_result.get('error')}")
            return pipeline_results
        
        # Step 3: Generate new tests for each control
        print(f"\n3. Generating new tests for controls...")
        
        all_new_tests = []
        
        for control in pipeline_results["new_controls"]:
            control_id = control["controlID"]
            
            test_result = self.test_generator.toolkit.generate_new_tests_from_policy(
                policy_content=policy_text,
                control_id=control_id,
                department_id=department_id,
                query_context=query_context,
                max_tests=2  # Generate 2 tests per new control
            )
            
            if test_result["success"]:
                all_new_tests.extend(test_result["new_tests"])
                print(f"  ✓ Generated {test_result['tests_generated']} tests for {control_id}")
            else:
                print(f"  ✗ Test generation failed for {control_id}")
        
        pipeline_results["new_tests"] = all_new_tests
        
        # Step 4: Save to database if requested
        if auto_save and pipeline_results["new_controls"]:
            print(f"\n4. Saving to database...")
            
            # Save controls
            control_save_result = self.control_generator.toolkit.save_generated_controls(
                pipeline_results["new_controls"]
            )
            
            if control_save_result["success"]:
                print(f"✓ Saved {control_save_result['controls_saved']} controls")
            
            # Save tests
            if all_new_tests:
                test_save_result = self.test_generator.toolkit.save_generated_tests(all_new_tests)
                
                if test_save_result["success"]:
                    print(f"✓ Saved {test_save_result['tests_saved']} tests")
        
        # Step 5: Generate summary
        pipeline_results["summary"] = {
            "policy_analyzed": policy_result["success"],
            "controls_generated": len(pipeline_results["new_controls"]),
            "tests_generated": len(all_new_tests),
            "department": department_id,
            "query_context": query_context,
            "auto_saved": auto_save,
            "processing_time": datetime.now()
        }
        
        return pipeline_results
    
    def display_pipeline_results(self, results: Dict[str, Any]):
        """Display comprehensive pipeline results"""
        
        print(f"\n{'='*60}")
        print("PIPELINE RESULTS SUMMARY")
        print(f"{'='*60}")
        
        summary = results["summary"]
        print(f"Department: {summary.get('department')}")
        print(f"Query Context: {summary.get('query_context')}")
        print(f"Controls Generated: {summary.get('controls_generated', 0)}")
        print(f"Tests Generated: {summary.get('tests_generated', 0)}")
        
        # Display new controls
        if results["new_controls"]:
            print(f"\n📋 NEW CONTROLS GENERATED:")
            for i, control in enumerate(results["new_controls"], 1):
                print(f"\n  {i}. Control ID: {control['controlID']}")
                print(f"     Name: {control['controlName']}")
                print(f"     Type: {control.get('control_type', 'administrative')}")
                print(f"     Statement: {control['controlStatement'][:100]}...")
        
        # Display new tests  
        if results["new_tests"]:
            print(f"\n🧪 NEW TESTS GENERATED (CSV Format):")
            for i, test in enumerate(results["new_tests"], 1):
                print(f"\n  {i}. Test ID: {test['TestId']}")
                print(f"     Control: {test['ControlID']}")
                print(f"     Header: {test['TestHeader']}")
                print(f"     Department: {test['DepartmentID']}")
                print(f"     Procedure: {test['Test'][:150]}...")

def test_complete_pipeline():
    """Test the complete pipeline with sample data"""
    
    print("TESTING COMPLETE POLICY → CONTROL → TEST PIPELINE")
    print(f"Timestamp: {datetime.now()}")
    
    # Initialize pipeline
    pipeline = PolicyToControlTestPipeline()
    
    # Sample policy content
    sample_policies = {
        "IT": """
        Information Technology systems must implement comprehensive access controls including 
        multi-factor authentication for all privileged accounts. Database access shall be 
        logged and monitored continuously with alerts for suspicious activities. 
        System backups must be performed daily and tested monthly for integrity. 
        All IT equipment must be configured according to security hardening standards.
        """,
        
        "HR": """
        All personnel must complete security awareness training within 30 days of hire 
        and annually thereafter. Background screening shall be conducted for all employees 
        with access to sensitive information. Employee termination procedures must include 
        immediate revocation of system access and return of company property. 
        Confidentiality agreements are required for all staff members.
        """,
        
        "FINANCE": """
        Financial transactions above $10,000 require dual approval from authorized personnel. 
        Monthly account reconciliations must be performed and reviewed by independent parties. 
        Segregation of duties shall be maintained between transaction initiation and approval. 
        All financial records must be retained according to regulatory requirements and 
        protected from unauthorized access.
        """
    }
    
    # Test each department
    all_results = {}
    
    for dept, policy_text in sample_policies.items():
        print(f"\n{'#'*70}")
        print(f"TESTING DEPARTMENT: {dept}")
        print(f"{'#'*70}")
        
        results = pipeline.process_policy_document(
            policy_text=policy_text,
            department_id=dept,
            query_context=f"{dept} Security and Compliance Policy Requirements",
            max_controls=2,  # Generate 2 controls per department
            auto_save=True   # Save to database
        )
        
        all_results[dept] = results
        pipeline.display_pipeline_results(results)
    
    # Overall summary
    print(f"\n{'='*70}")
    print("OVERALL PIPELINE SUMMARY")
    print(f"{'='*70}")
    
    total_controls = sum(len(results["new_controls"]) for results in all_results.values())
    total_tests = sum(len(results["new_tests"]) for results in all_results.values())
    
    print(f"Departments Processed: {len(all_results)}")
    print(f"Total New Controls: {total_controls}")  
    print(f"Total New Tests: {total_tests}")
    
    print(f"\n🎉 PIPELINE TEST COMPLETE!")
    print("Your system can now:")
    print("• Analyze policy documents using vector database")
    print("• Generate NEW controls that don't exist in collections")
    print("• Generate NEW tests in CSV format for each control")
    print("• Save everything to MongoDB with proper field formats")
    print("• Handle department-specific requirements automatically")

def main():
    """Run the complete pipeline test"""
    test_complete_pipeline()

if __name__ == "__main__":
    main()
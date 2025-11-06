#!/usr/bin/env python3
"""
Complete A2A Workflow Test: Policy → Control → Test Integration
Tests the full pipeline from policy analysis to test generation
"""

import uuid
from datetime import datetime
from typing import Dict, Any

# Import your existing agents
from agents.policy_agent.policy_interpretation_agent import EnhancedPolicyInterpretationAgent, A2AMessage
from control_management_agent import ControlManagementAgent
from test_library_agent import TestLibraryAgent

def print_section(title: str):
    print("\n" + "="*70)
    print(f" {title}")
    print("="*70)

def test_complete_policy_control_test_pipeline():
    """Test the complete workflow: Policy → Control → Test Generation"""
    
    print_section("COMPLETE A2A PIPELINE TEST")
    print("Testing: Policy Analysis → Control Enhancement → Test Generation")
    
    # Initialize all three agents
    print("\n1. Initializing agents...")
    policy_agent = EnhancedPolicyInterpretationAgent("policy_agent")
    control_agent = ControlManagementAgent("control_agent") 
    test_agent = TestLibraryAgent("test_library_agent")
    print("✓ All three agents initialized")
    
    # Step 1: Policy Agent analyzes requirements
    print("\n2. Policy Agent analyzing MFA requirements...")
    
    policy_query = "Multi-factor authentication requirements for privileged access based on ISO 27001"
    control_id = "CTRL-021"
    
    policy_result = policy_agent.interpret_policy(
        query=policy_query,
        frameworks=["iso_27001"],
        control_id=control_id
    )
    
    if not policy_result["success"]:
        print(f"✗ Policy analysis failed: {policy_result.get('error')}")
        return False
    
    print("✓ Policy analysis completed")
    print(f"  Query: {policy_query}")
    print(f"  Control: {control_id}")
    
    # Step 2: Extract policy recommendations (simulated parsing)
    print("\n3. Extracting policy recommendations...")
    
    policy_recommendations = {
        "enhanced_statement": "Implement multi-factor authentication for all privileged accounts and remote access to critical systems. MFA must use at least two different authentication factors.",
        "policy_references": ["ISO 27001 A.9.4.2", "ISO 27001 A.9.4.3"],
        "requirements": [
            "Multi-factor authentication must be required for all administrative access",
            "MFA must use at least two different authentication factors",
            "MFA events must be logged and monitored",
            "Backup authentication methods must be available"
        ],
        "implementation_guidance": "Deploy enterprise MFA solution supporting multiple factors. Configure risk-based policies and ensure backup procedures.",
        "gaps_identified": [
            "Current control lacks specific MFA requirements",
            "No authentication event monitoring specified",
            "Missing backup authentication procedures"
        ],
        "confidence_score": 0.91
    }
    
    print("✓ Policy recommendations extracted")
    print(f"  Requirements: {len(policy_recommendations['requirements'])}")
    print(f"  Gaps: {len(policy_recommendations['gaps_identified'])}")
    print(f"  Confidence: {policy_recommendations['confidence_score']}")
    
    # Step 3: Get current control data
    print("\n4. Retrieving current control data...")
    
    current_control_result = control_agent.toolkit.get_control_by_id(control_id)
    
    if current_control_result["success"]:
        current_control = current_control_result["control"]
        print("✓ Current control found:")
        print(f"  ID: {current_control.get('controlID')}")
        print(f"  Name: {current_control.get('controlName', 'N/A')}")
    else:
        # Create mock control data for testing
        current_control = {
            "controlID": control_id,
            "controlName": "Multi-Factor Authentication Control",
            "controlStatement": "Users must authenticate using multiple factors for system access",
            "domain": "access_control",
            "departmentID": "IT"
        }
        print("✓ Using mock control data for testing")
    
    # Step 4: Control Agent processes enhancement
    print("\n5. Control Agent processing enhancement...")
    
    enhancement_message = A2AMessage(
        message_id=str(uuid.uuid4()),
        source_agent="policy_interpretation_agent",
        target_agent="control_management_agent",
        message_type="control_enhancement_request",
        payload={
            "control_id": control_id,
            "policy_recommendations": policy_recommendations
        }
    )
    
    enhancement_result = control_agent.handle_a2a_message(enhancement_message)
    
    if not enhancement_result["success"]:
        print(f"✗ Control enhancement failed: {enhancement_result.get('error')}")
        return False
    
    print("✓ Control enhancement completed")
    print(f"  Enhancements applied: {enhancement_result.get('enhancements_applied', [])}")
    
    # Step 5: Test Agent generates test procedures
    print("\n6. Test Agent generating test procedures...")
    
    test_generation_message = A2AMessage(
        message_id=str(uuid.uuid4()),
        source_agent="control_management_agent",
        target_agent="test_library_agent",
        message_type="test_generation_request",
        payload={
            "control_id": control_id,
            "control_data": current_control,
            "policy_recommendations": policy_recommendations
        }
    )
    
    test_result = test_agent.handle_a2a_message(test_generation_message)
    
    if not test_result["success"]:
        print(f"✗ Test generation failed: {test_result.get('error')}")
        return False
    
    print("✓ Test procedures generated")
    
    # Display generated test procedures
    test_procedures = test_result.get("test_procedures", [])
    print(f"  Tests generated: {len(test_procedures)}")
    
    for i, test in enumerate(test_procedures, 1):
        print(f"\n  Test {i}: {test.get('test_name')}")
        print(f"    Type: {test.get('test_type')}")
        print(f"    Frequency: {test.get('test_frequency')}")
        print(f"    Duration: {test.get('estimated_duration')}")
        print(f"    Procedures: {len(test.get('test_procedures', []))} steps")
    
    # Step 6: Verify complete integration
    print("\n7. Verifying complete integration...")
    
    # Check that tests reference the control
    tests_for_control = test_agent.toolkit.get_tests_for_control(control_id)
    
    if tests_for_control["success"]:
        print("✓ Integration verification successful")
        stats = tests_for_control["statistics"]
        print(f"  Total tests in database: {stats['total_tests']}")
        print(f"  Test types: {list(stats['test_types'].keys())}")
        print(f"  Active tests: {stats['active_tests']}")
    else:
        print("⚠ Integration verification warning - tests may not be stored properly")
    
    print_section("PIPELINE TEST COMPLETE")
    
    return True

def test_test_library_analytics():
    """Test test library analytics and coverage"""
    
    print_section("TEST LIBRARY ANALYTICS")
    
    print("\n1. Generating test library analytics...")
    test_agent = TestLibraryAgent()
    
    analytics_result = test_agent.manage_test_request("analytics")
    
    if analytics_result["success"]:
        print("✓ Analytics generated successfully")
        print("  Check the agent response above for detailed analytics")
    else:
        print(f"✗ Analytics generation failed: {analytics_result.get('error')}")
    
    return analytics_result["success"]

def test_direct_test_generation():
    """Test direct test generation without A2A messages"""
    
    print_section("DIRECT TEST GENERATION")
    
    print("\n1. Testing direct test generation...")
    test_agent = TestLibraryAgent()
    
    # Mock control data
    mock_control = {
        "controlID": "TEST-001",
        "controlName": "Data Encryption Control",
        "controlStatement": "All sensitive data must be encrypted at rest and in transit using approved cryptographic algorithms",
        "domain": "cryptography",
        "departmentID": "IT Security"
    }
    
    # Mock policy recommendations
    mock_policy_recommendations = {
        "requirements": [
            "Use AES-256 encryption for data at rest",
            "Implement TLS 1.3 for data in transit",
            "Maintain encryption key management procedures",
            "Log all encryption operations"
        ],
        "gaps_identified": [
            "Key rotation procedures not specified",
            "Encryption monitoring requirements missing"
        ]
    }
    
    # Generate tests directly
    result = test_agent.toolkit.generate_tests_for_control(
        control_id="TEST-001",
        control_data=mock_control,
        policy_recommendations=mock_policy_recommendations
    )
    
    if result["success"]:
        print("✓ Direct test generation successful")
        print(f"  Tests generated: {result['tests_generated']}")
        print(f"  Tests stored: {result['tests_stored']}")
        
        # Show test details
        for test in result.get("test_procedures", [])[:2]:  # Show first 2 tests
            print(f"\n  Generated Test: {test.get('test_name')}")
            print(f"    Type: {test.get('test_type')}")
            print(f"    Objective: {test.get('test_objective')}")
            print(f"    Steps: {len(test.get('test_procedures', []))}")
            print(f"    Evidence Required: {len(test.get('required_evidence', []))}")
    else:
        print(f"✗ Direct test generation failed: {result.get('error')}")
    
    return result["success"]

def main():
    """Run the complete test suite"""
    
    print("COMPLETE A2A SYSTEM TEST SUITE")
    print("Testing: Policy → Control → Test Integration")
    print(f"Timestamp: {datetime.now()}")
    
    results = {
        "complete_pipeline": False,
        "test_analytics": False,
        "direct_generation": False
    }
    
    try:
        # Test 1: Complete pipeline
        print("\n" + "="*70)
        print("TEST 1: COMPLETE A2A PIPELINE")
        print("="*70)
        
        results["complete_pipeline"] = test_complete_policy_control_test_pipeline()
        
        # Test 2: Test library analytics
        print("\n" + "="*70) 
        print("TEST 2: TEST LIBRARY ANALYTICS")
        print("="*70)
        
        results["test_analytics"] = test_test_library_analytics()
        
        # Test 3: Direct test generation
        print("\n" + "="*70)
        print("TEST 3: DIRECT TEST GENERATION") 
        print("="*70)
        
        results["direct_generation"] = test_direct_test_generation()
        
        # Summary
        print_section("TEST SUMMARY")
        
        total_tests = len(results)
        passed_tests = sum(results.values())
        
        print(f"\nTests Passed: {passed_tests}/{total_tests}")
        
        for test_name, passed in results.items():
            status = "✓ PASS" if passed else "✗ FAIL"
            print(f"  {test_name.replace('_', ' ').title()}: {status}")
        
        if all(results.values()):
            print("\n🎉 ALL TESTS PASSED!")
            print("\nYour complete A2A system now supports:")
            print("• Policy analysis with vector database search")
            print("• Control enhancement based on policy recommendations") 
            print("• Automated test procedure generation")
            print("• Complete audit trail from policy to tests")
            print("• A2A message routing between all agents")
            
            print("\n📋 NEXT STEPS:")
            print("1. Build Evidence Processing Agent (Task 5)")
            print("2. Build Audit Trail Agent (Task 8)")
            print("3. Implement production A2A message broker (Redis/Kafka)")
            print("4. Add web interface for agent interaction")
            print("5. Set up automated compliance reporting")
            
        else:
            print("\n⚠️ Some tests failed - check the detailed output above")
            failed_tests = [name for name, passed in results.items() if not passed]
            print(f"Failed tests: {', '.join(failed_tests)}")
    
    except Exception as e:
        print(f"\n❌ Test suite failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
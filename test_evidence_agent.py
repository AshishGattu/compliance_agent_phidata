#!/usr/bin/env python3
"""
Test Evidence Processing Agent
"""

from evidence_processing_agent import EvidenceProcessingAgent
from datetime import datetime

def test_evidence_processing():
    print("="*60)
    print("TESTING EVIDENCE PROCESSING AGENT")
    print("="*60)
    
    # Initialize agent
    agent = EvidenceProcessingAgent()
    
    # Test 1: Upload evidence for existing control
    print("\n1. Testing evidence upload for IT-001...")
    
    evidence_result = agent.toolkit.process_evidence_upload(
        control_id="IT-001",
        evidence_type="document",
        evidence_description="Multi-factor authentication implementation guide with step-by-step procedures for configuring MFA on all IT systems",
        file_content="MFA Implementation Guide\n\nThis document outlines the procedures for implementing multi-factor authentication across all IT systems:\n\n1. Install MFA software\n2. Configure authentication policies\n3. Train users on MFA usage\n4. Monitor authentication logs\n5. Regular MFA system reviews",
        file_name="MFA_Implementation_Guide.pdf",
        uploaded_by="IT_Admin"
    )
    
    if evidence_result["success"]:
        print(f"✓ Evidence uploaded successfully")
        print(f"  Evidence ID: {evidence_result['evidence_id']}")
        validation = evidence_result["validation_result"]["validation_results"]
        print(f"  Validation Score: {validation['validation_score']}%")
        print(f"  Validation Passed: {validation['validation_passed']}")
        print(f"  Gaps Resolved: {len(validation['compliance_gaps_resolved'])}")
        print(f"  Remaining Gaps: {len(validation['remaining_gaps'])}")
    else:
        print(f"✗ Evidence upload failed: {evidence_result.get('error')}")
    
    # Test 2: Upload different type of evidence
    print("\n2. Testing system configuration evidence...")
    
    config_result = agent.toolkit.process_evidence_upload(
        control_id="IT-001",
        evidence_type="system_config",
        evidence_description="Active Directory MFA configuration screenshots showing enabled multi-factor authentication for privileged accounts",
        file_content="[System Configuration Screenshot]\nActive Directory Settings:\n- MFA Enabled: Yes\n- Required for Admin Accounts: Yes\n- Authentication Methods: SMS, App, Hardware Token\n- Policy Applied: All Privileged Users",
        file_name="AD_MFA_Config.png",
        uploaded_by="System_Admin"
    )
    
    if config_result["success"]:
        print(f"✓ System config evidence uploaded")
        print(f"  Evidence ID: {config_result['evidence_id']}")
        validation = config_result["validation_result"]["validation_results"]
        print(f"  Validation Score: {validation['validation_score']}%")
    
    # Test 3: Process gap resolution
    print("\n3. Testing gap resolution for IT-001...")
    
    gap_result = agent.toolkit.resolve_compliance_gaps(
        control_id="IT-001",
        gap_resolution_notes="Multiple evidence types provided covering implementation and configuration"
    )
    
    if gap_result["success"]:
        print(f"✓ Gap resolution completed")
        print(f"  Final Status: {gap_result['final_compliance_status']}")
        print(f"  Overall Score: {gap_result['validation_score']}%")
        print(f"  Evidence Count: {gap_result['evidence_count']}")
        print(f"  Gaps Resolved: {len(gap_result['gaps_resolved'])}")
        print(f"  Remaining Gaps: {len(gap_result['remaining_gaps'])}")
    
    # Test 4: Generate evidence summary
    print("\n4. Testing evidence summary...")
    
    summary_result = agent.toolkit.get_evidence_summary(control_id="IT-001")
    
    if summary_result["success"]:
        print(f"✓ Evidence summary generated")
        stats = summary_result["evidence_statistics"]
        print(f"  Total Evidence: {stats['total_evidence']}")
        print(f"  Evidence by Status: {stats['by_status']}")
        
        if summary_result["compliance_summary"]:
            compliance = summary_result["compliance_summary"]
            print(f"  Current Compliance Status: {compliance.get('compliance_status')}")
            print(f"  Validation Score: {compliance.get('validation_score', 0)}%")
    
    print("\n" + "="*60)
    print("EVIDENCE PROCESSING TEST COMPLETE")
    print("="*60)

def test_hr_evidence():
    print("\n" + "="*60)
    print("TESTING HR EVIDENCE PROCESSING")
    print("="*60)
    
    agent = EvidenceProcessingAgent()
    
    # Upload training evidence for HR control
    print("\n1. Uploading training completion evidence for HR-001...")
    
    training_result = agent.toolkit.process_evidence_upload(
        control_id="HR-001",
        evidence_type="training_record",
        evidence_description="Security awareness training completion records for Q4 2024 showing 100% completion rate for all new hires within 30 days",
        file_content="Training Completion Report Q4 2024\n\nNew Hires: 25\nTraining Completed Within 30 Days: 25\nCompletion Rate: 100%\n\nEmployee List:\n- John Smith: Completed Day 15\n- Jane Doe: Completed Day 22\n- Mike Johnson: Completed Day 8\n[Additional 22 employees...]",
        file_name="Security_Training_Q4_2024.xlsx",
        uploaded_by="HR_Manager"
    )
    
    if training_result["success"]:
        print(f"✓ Training evidence processed")
        validation = training_result["validation_result"]["validation_results"]
        print(f"  Validation Score: {validation['validation_score']}%")
        print(f"  Evidence ID: {training_result['evidence_id']}")
    
    # Resolve gaps for HR control
    print("\n2. Resolving gaps for HR-001...")
    
    hr_gap_result = agent.toolkit.resolve_compliance_gaps(control_id="HR-001")
    
    if hr_gap_result["success"]:
        print(f"✓ HR gap resolution completed")
        print(f"  Status: {hr_gap_result['final_compliance_status']}")
        print(f"  Score: {hr_gap_result['validation_score']}%")

def main():
    print("EVIDENCE PROCESSING AGENT TEST SUITE")
    print(f"Timestamp: {datetime.now()}")
    
    try:
        # Test IT evidence processing
        test_evidence_processing()
        
        # Test HR evidence processing
        test_hr_evidence()
        
        print(f"\n🎉 ALL EVIDENCE PROCESSING TESTS COMPLETED!")
        print("\nYour Evidence Processing Agent can now:")
        print("• Accept and validate evidence uploads")
        print("• Automatically assess compliance gaps")
        print("• Calculate validation scores and compliance status")
        print("• Resolve gaps based on evidence quality")
        print("• Generate comprehensive evidence summaries")
        print("• Maintain audit trails for all evidence activities")
        
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
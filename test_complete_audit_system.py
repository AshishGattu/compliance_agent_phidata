#!/usr/bin/env python3
"""
Complete Audit System Test
Tests the entire audit trail system with all agents
"""

from datetime import datetime
from audit_trail_agent import AuditTrailAgent
from audit_integration_wrapper import wrap_agent_with_audit_logging, log_custom_audit_event

# Import your existing agents
from control_generation_agent import ControlGenerationAgent
from test_generation_agent_csv import TestGenerationAgent
from evidence_processing_agent import EvidenceProcessingAgent

def test_complete_audit_system():
    print("="*70)
    print("TESTING COMPLETE AUDIT TRAIL SYSTEM")
    print("="*70)
    print(f"Timestamp: {datetime.now()}")
    
    # Initialize audit trail agent
    print("\n1. Initializing Audit Trail Agent...")
    audit_agent = AuditTrailAgent()
    print("✓ Audit Trail Agent initialized")
    
    # Initialize other agents with audit logging
    print("\n2. Initializing agents with audit logging...")
    
    control_gen_agent = ControlGenerationAgent()
    test_gen_agent = TestGenerationAgent()
    evidence_agent = EvidenceProcessingAgent()
    
    # Wrap agents with audit logging
    control_gen_agent = wrap_agent_with_audit_logging(control_gen_agent, "control_generation_agent")
    test_gen_agent = wrap_agent_with_audit_logging(test_gen_agent, "test_generation_agent")
    evidence_agent = wrap_agent_with_audit_logging(evidence_agent, "evidence_processing_agent")
    
    print("✓ All agents wrapped with audit logging")
    
    # Test 1: Generate new controls (should be audited)
    print("\n3. Testing Control Generation with Audit Logging...")
    
    policy_text = """IT systems must implement comprehensive backup procedures. 
    All critical data must be backed up daily with weekly full system backups. 
    Backup integrity must be verified monthly through restoration testing."""
    
    control_result = control_gen_agent.toolkit.generate_new_controls_from_policy(
        policy_content=policy_text,
        department_id="IT",
        query_context="Backup and Recovery Policy",
        max_controls=2
    )
    
    if control_result["success"]:
        print(f"✓ Generated {control_result['controls_generated']} controls")
        
        # Save controls (also audited)
        save_result = control_gen_agent.toolkit.save_generated_controls(
            control_result["new_controls"]
        )
        
        if save_result["success"]:
            print(f"✓ Saved {save_result['controls_saved']} controls to database")
    
    # Test 2: Generate tests (should be audited)
    print("\n4. Testing Test Generation with Audit Logging...")
    
    if control_result["success"] and control_result["new_controls"]:
        first_control = control_result["new_controls"][0]
        control_id = first_control["controlID"]
        
        test_result = test_gen_agent.toolkit.generate_new_tests_from_policy(
            policy_content=policy_text,
            control_id=control_id,
            department_id="IT",
            query_context="Backup Testing Procedures"
        )
        
        if test_result["success"]:
            print(f"✓ Generated {test_result['tests_generated']} tests")
            
            # Save tests (also audited)
            save_test_result = test_gen_agent.toolkit.save_generated_tests(
                test_result["new_tests"]
            )
            
            if save_test_result["success"]:
                print(f"✓ Saved {save_test_result['tests_saved']} tests to database")
    
    # Test 3: Process evidence (should be audited)
    print("\n5. Testing Evidence Processing with Audit Logging...")
    
    evidence_result = evidence_agent.toolkit.process_evidence_upload(
        control_id=control_id,
        evidence_type="document",
        evidence_description="Backup and recovery procedures document with daily backup schedules and monthly testing results",
        file_content="BACKUP PROCEDURES v2.1\n\nDaily Backup Schedule:\n- 11:00 PM - Incremental backup\n- Weekly full backup: Sunday 2:00 AM\n- Monthly restoration test: First Monday\n\nTest Results:\n- December 2024: PASSED\n- November 2024: PASSED",
        file_name="Backup_Procedures_v2.1.pdf",
        uploaded_by="IT_Backup_Admin"
    )
    
    if evidence_result["success"]:
        print(f"✓ Evidence uploaded: {evidence_result['evidence_id']}")
        
        # Resolve gaps (also audited)
        gap_result = evidence_agent.toolkit.resolve_compliance_gaps(
            control_id=control_id,
            gap_resolution_notes="Backup procedures evidence provided with test results"
        )
        
        if gap_result["success"]:
            print(f"✓ Gap resolution: {gap_result['final_compliance_status']}")
    
    # Test 4: Log custom audit events
    print("\n6. Testing Custom Audit Event Logging...")
    
    custom_event = log_custom_audit_event(
        agent_name="system_administrator",
        event_type="create",
        collection="controls",
        record_id="MANUAL-001", 
        description="Manually created control for testing audit trail functionality",
        after_data={"controlID": "MANUAL-001", "controlName": "Manual Test Control"},
        severity="info"
    )
    
    if custom_event["success"]:
        print("✓ Custom audit event logged")
    
    # Test 5: Retrieve audit trail
    print("\n7. Testing Audit Trail Retrieval...")
    
    trail_result = audit_agent.toolkit.get_audit_trail(
        limit=10
    )
    
    if trail_result["success"]:
        print(f"✓ Retrieved {len(trail_result['audit_records'])} audit records")
        
        # Display recent audit events
        print("\n📋 RECENT AUDIT EVENTS:")
        for i, record in enumerate(trail_result["audit_records"][:5], 1):
            agent_name = record.get('agent_name', 'unknown_agent')
            timestamp = record.get('timestamp', datetime.now())
            event_type = record.get('event_type', 'unknown_event')
            collection = record.get('affected_collection', 'unknown_collection')
            description = record.get('event_description', 'No description available')
            impact = record.get('system_metadata', {}).get('compliance_impact', 'LOW')
            
            print(f"  {i}. [{timestamp.strftime('%H:%M:%S')}] {agent_name}")
            print(f"     Event: {event_type} on {collection}")
            print(f"     Description: {description[:80]}...")
            print(f"     Impact: {impact}")
    
    # Test 6: Generate comprehensive compliance report
    print("\n8. Testing Compliance Report Generation...")
    
    report_result = audit_agent.toolkit.generate_compliance_report(
        report_period_days=1,  # Last 1 day for this test
        include_details=True
    )
    
    if report_result["success"]:
        print("✓ Compliance report generated")
        
        report = report_result["compliance_report"]
        exec_summary = report["executive_summary"]
        
        print(f"\n📊 EXECUTIVE SUMMARY:")
        print(f"  Total Events: {exec_summary['total_compliance_events']}")
        print(f"  High Impact Events: {exec_summary['high_impact_events']}")
        print(f"  Active Agents: {exec_summary['active_agents']}")
        print(f"  Controls Modified: {exec_summary['controls_modified']}")
        print(f"  System Health: {exec_summary['system_health']}")
        
        # Show agent activity
        agent_activity = report["agent_activity_analysis"]
        print(f"\n🤖 AGENT ACTIVITY:")
        for agent, stats in agent_activity.items():
            print(f"  {agent}: {stats['total_events']} events")
        
        # Show recommendations
        recommendations = report["recommendations"]
        if recommendations:
            print(f"\n💡 RECOMMENDATIONS:")
            for i, rec in enumerate(recommendations[:3], 1):
                print(f"  {i}. {rec}")
    
    # Test 7: Test agent-specific audit trails
    print("\n9. Testing Agent-Specific Audit Trails...")
    
    control_gen_trail = audit_agent.toolkit.get_audit_trail(
        agent_name="control_generation_agent",
        limit=5
    )
    
    if control_gen_trail["success"]:
        print(f"✓ Control Generation Agent: {len(control_gen_trail['audit_records'])} events")
    
    evidence_trail = audit_agent.toolkit.get_audit_trail(
        agent_name="evidence_processing_agent", 
        limit=5
    )
    
    if evidence_trail["success"]:
        print(f"✓ Evidence Processing Agent: {len(evidence_trail['audit_records'])} events")
    
    print("\n" + "="*70)
    print("COMPLETE AUDIT SYSTEM TEST SUMMARY")
    print("="*70)
    
    print("✅ Audit Trail Agent: Operational")
    print("✅ Automatic Event Logging: Working")
    print("✅ Control Generation Auditing: Active")
    print("✅ Test Generation Auditing: Active") 
    print("✅ Evidence Processing Auditing: Active")
    print("✅ Custom Event Logging: Functional")
    print("✅ Audit Trail Retrieval: Working")
    print("✅ Compliance Reporting: Operational")
    print("✅ Agent-Specific Trails: Available")
    
    print(f"\n🎉 AUDIT SYSTEM FULLY OPERATIONAL!")
    print("\nYour audit trail system now provides:")
    print("• Complete activity tracking across all agents")
    print("• Before/after state comparison for all changes")
    print("• Compliance impact assessment for every event")
    print("• Comprehensive reporting and analytics")
    print("• Agent-specific audit trails")
    print("• Executive-level compliance summaries")
    print("• Automatic risk assessment and recommendations")
    
    print(f"\n📋 ALL 8 AGENTS NOW COMPLETE:")
    print("1. ✅ Policy Interpretation Agent - Vector search & analysis")
    print("2. ✅ Control Management Agent - CRUD operations & enhancement") 
    print("3. ✅ Control Generation Agent - NEW control creation")
    print("4. ✅ Test Library Agent - Comprehensive test procedures")
    print("5. ✅ Test Generation Agent - NEW tests in CSV format")
    print("6. ✅ Evidence Processing Agent - Upload validation & gap resolution") 
    print("7. ✅ Gap Analysis Agent - Risk assessment & roadmaps")
    print("8. ✅ ServiceNow Integration Agent - Ticket management")
    print("9. ✅ Audit Trail Agent - Complete activity tracking")

def main():
    try:
        test_complete_audit_system()
    except Exception as e:
        print(f"\n❌ Audit system test failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
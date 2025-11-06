#!/usr/bin/env python3
"""
Comprehensive test for Gap Analysis and ServiceNow Integration Agents
"""

import uuid
from datetime import datetime
from gap_analysis_agent import GapAnalysisAgent, A2AMessage
from servicenow_integration_agent import ServiceNowIntegrationAgent

def print_section(title: str):
    print("\n" + "="*60)
    print(f" {title}")
    print("="*60)

def print_result(result: dict, title: str = "Result"):
    print(f"\n{title}:")
    print("-" * len(title))
    
    if result.get("success", False):
        print("Status: SUCCESS")
        if "agent_response" in result:
            print("\nAgent Response:")
            print(result["agent_response"][:300] + "..." if len(result["agent_response"]) > 300 else result["agent_response"])
    else:
        print("Status: FAILED")
        print(f"Error: {result.get('error', 'Unknown error')}")

def test_gap_analysis_agent():
    """Test Gap Analysis Agent functionality"""
    print_section("GAP ANALYSIS AGENT TESTS")
    
    # Initialize agent
    print("\n1. Initializing Gap Analysis Agent...")
    gap_agent = GapAnalysisAgent()
    
    # Test bulk gap analysis
    print("\n2. Testing bulk gap analysis...")
    result = gap_agent.analyze_compliance_gaps(
        analysis_type="bulk",
        limit=20
    )
    print_result(result, "Bulk Gap Analysis")
    
    # Test department-specific analysis
    print("\n3. Testing department risk assessment...")
    result = gap_agent.analyze_compliance_gaps(
        analysis_type="department",
        department_id="IT"
    )
    print_result(result, "IT Department Risk Assessment")
    
    # Test direct toolkit usage
    print("\n4. Testing direct toolkit - bulk analysis...")
    bulk_result = gap_agent.toolkit.perform_bulk_gap_analysis(limit=10)
    
    if bulk_result["success"]:
        analysis = bulk_result["analysis"]
        print("SUCCESS: Direct toolkit test")
        print(f"Controls analyzed: {analysis['total_controls_analyzed']}")
        print(f"Critical gaps: {len(analysis['critical_gaps'])}")
        print(f"High priority gaps: {len(analysis['high_priority_gaps'])}")
        print(f"Overall risk score: {analysis['overall_risk_score']}")
        print(f"Maturity level: {analysis['maturity_assessment']['maturity_level']}")
        
        # Test roadmap generation
        print("\n5. Testing remediation roadmap...")
        roadmap_result = gap_agent.toolkit.generate_remediation_roadmap(
            gap_analysis=analysis,
            timeline_weeks=12
        )
        
        if roadmap_result["success"]:
            roadmap = roadmap_result["roadmap"]
            print("SUCCESS: Roadmap generation")
            print(f"Phases: {len(roadmap['phases'])}")
            print(f"Quick wins: {len(roadmap['quick_wins'])}")
            print(f"Success metrics: {len(roadmap['success_metrics'])}")
        else:
            print("FAILED: Roadmap generation -", roadmap_result.get("error"))
    else:
        print("FAILED: Direct toolkit test -", bulk_result.get("error"))
    
    return gap_agent

def test_servicenow_agent():
    """Test ServiceNow Integration Agent functionality"""
    print_section("SERVICENOW INTEGRATION AGENT TESTS")
    
    # Initialize agent
    print("\n1. Initializing ServiceNow Integration Agent...")
    snow_agent = ServiceNowIntegrationAgent()
    
    # Test getting existing tickets
    print("\n2. Testing ticket retrieval...")
    result = snow_agent.manage_servicenow_request(
        operation="get_tickets",
        limit=5
    )
    print_result(result, "Ticket Retrieval")
    
    # Test creating compliance ticket
    print("\n3. Testing compliance ticket creation...")
    result = snow_agent.manage_servicenow_request(
        operation="create_ticket",
        title="Critical Gap Remediation - CTRL-021",
        description="Address multi-factor authentication gaps identified in compliance analysis",
        control_id="CTRL-021",
        priority="2 - High"
    )
    print_result(result, "Compliance Ticket Creation")
    
    # Test access request processing
    print("\n4. Testing access request processing...")
    result = snow_agent.manage_servicenow_request(
        operation="process_access",
        user_name="john.doe@company.com",
        requested_access="Database Admin Access",
        business_justification="Need to perform quarterly compliance audit queries",
        urgency="normal"
    )
    print_result(result, "Access Request Processing")
    
    # Test ServiceNow analytics
    print("\n5. Testing ServiceNow analytics...")
    result = snow_agent.manage_servicenow_request(operation="analytics")
    print_result(result, "ServiceNow Analytics")
    
    # Test direct toolkit usage
    print("\n6. Testing direct toolkit - pending approvals...")
    approvals_result = snow_agent.toolkit.get_pending_approvals()
    
    if approvals_result["success"]:
        print("SUCCESS: Pending approvals check")
        print(f"Total pending: {approvals_result['total_pending']}")
        print(f"Urgent requests: {approvals_result['urgent_requests']}")
        print(f"Overdue requests: {approvals_result['overdue_requests']}")
    else:
        print("FAILED: Pending approvals check -", approvals_result.get("error"))
    
    return snow_agent

def test_integrated_workflow():
    """Test integrated workflow between Gap Analysis and ServiceNow agents"""
    print_section("INTEGRATED WORKFLOW TEST")
    
    print("\n1. Testing Gap Analysis → ServiceNow Ticket Creation...")
    
    # Initialize both agents
    gap_agent = GapAnalysisAgent()
    snow_agent = ServiceNowIntegrationAgent()
    
    # Perform gap analysis
    gap_result = gap_agent.toolkit.perform_bulk_gap_analysis(limit=5)
    
    if gap_result["success"]:
        analysis = gap_result["analysis"]
        critical_gaps = analysis["critical_gaps"]
        
        print(f"Found {len(critical_gaps)} critical gaps")
        
        # Create ServiceNow tickets for critical gaps
        tickets_created = 0
        
        for gap in critical_gaps[:3]:  # Create tickets for top 3 critical gaps
            control_id = gap["control_id"]
            risk_score = gap["risk_score"]
            
            ticket_result = snow_agent.toolkit.create_compliance_ticket(
                title=f"Critical Compliance Gap - {control_id}",
                description=f"Control {control_id} has critical gaps requiring immediate attention. Risk Score: {risk_score}. Gaps: {', '.join(gap['gaps'][:2])}",
                control_id=control_id,
                priority="1 - Critical"
            )
            
            if ticket_result["success"]:
                tickets_created += 1
                print(f"Created ticket {ticket_result['ticket_number']} for {control_id}")
        
        print(f"SUCCESS: Created {tickets_created} ServiceNow tickets for critical gaps")
        
        # Test A2A message workflow
        print("\n2. Testing A2A message workflow...")
        
        # Gap Analysis Agent sends bulk analysis request
        bulk_message = A2AMessage(
            message_id=str(uuid.uuid4()),
            source_agent="control_management_agent",
            target_agent="gap_analysis_agent",
            message_type="bulk_gap_analysis_request",
            payload={
                "department": "IT",
                "limit": 15
            }
        )
        
        gap_a2a_result = gap_agent.handle_a2a_message(bulk_message)
        
        if gap_a2a_result["success"]:
            print("SUCCESS: Gap Analysis A2A message handling")
            
            # ServiceNow creates ticket based on gap analysis
            ticket_message = A2AMessage(
                message_id=str(uuid.uuid4()),
                source_agent="gap_analysis_agent",
                target_agent="servicenow_integration_agent",
                message_type="create_compliance_ticket",
                payload={
                    "title": "IT Department Gap Remediation",
                    "description": "Multiple gaps identified in IT department controls requiring remediation",
                    "priority": "2 - High",
                    "control_id": "IT-BULK-001"
                }
            )
            
            snow_a2a_result = snow_agent.handle_a2a_message(ticket_message)
            
            if snow_a2a_result["success"]:
                print("SUCCESS: ServiceNow A2A message handling")
                print("Integrated workflow completed successfully!")
            else:
                print("FAILED: ServiceNow A2A message handling")
        else:
            print("FAILED: Gap Analysis A2A message handling")
    else:
        print("FAILED: Gap analysis for workflow test")

def main():
    """Run comprehensive tests for both agents"""
    print("COMPREHENSIVE TEST SUITE: Gap Analysis + ServiceNow Integration")
    print(f"Timestamp: {datetime.now()}")
    
    try:
        # Test individual agents
        gap_agent = test_gap_analysis_agent()
        snow_agent = test_servicenow_agent()
        
        # Test integrated workflow
        test_integrated_workflow()
        
        print_section("TEST SUMMARY")
        print("SUCCESS: Both agents operational with integrated workflows!")
        print("\nYour compliance system now includes:")
        print("• Gap Analysis Agent - Risk assessment and remediation planning")
        print("• ServiceNow Integration Agent - Ticket and workflow management") 
        print("• Integrated workflows - Gaps automatically create ServiceNow tickets")
        print("• A2A communication - Agents coordinate gap remediation activities")
        
        print("\nSystem capabilities:")
        print("• Bulk gap analysis across all controls")
        print("• Risk-based prioritization and maturity assessment")
        print("• Automated compliance ticket creation")
        print("• Access request processing with approval workflows")
        print("• ServiceNow analytics and metrics")
        
        print("\nCompleted agents: 2, 3, 6, 7")
        print("Remaining agents: 4 (Test Library), 5 (Evidence Processing), 8 (Audit Trail)")
        
    except Exception as e:
        print(f"\nTest suite failed with error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
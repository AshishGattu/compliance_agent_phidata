#!/usr/bin/env python3
"""
Test ServiceNow Integration Agent with specific queries for your data
"""

from servicenow_integration_agent import ServiceNowIntegrationAgent

def print_section(title: str):
    print("\n" + "="*60)
    print(f" {title}")
    print("="*60)

def test_specific_ticket_queries():
    """Test specific ticket information queries"""
    print_section("SERVICENOW SPECIFIC QUERIES")
    
    agent = ServiceNowIntegrationAgent()
    
    # Test 1: Get specific ticket by ID
    print("\n1. Testing specific ticket lookup...")
    result = agent.toolkit.query_ticket_information(ticket_id="SN-1001")
    
    if result["success"]:
        print("SUCCESS: Found ticket SN-1001")
        ticket = result["tickets"][0] if result["tickets"] else {}
        print(f"User: {ticket.get('UserId')}")
        print(f"Resource: {ticket.get('Resource')}")
        print(f"Action: {ticket.get('Action')}")
        print(f"Status: {ticket.get('Status')}")
        print(f"Approval Manager: {ticket.get('ApprovalManager')}")
    else:
        print("FAILED:", result.get("error"))
    
    # Test 2: Get all tickets for a user
    print("\n2. Testing user access history...")
    result = agent.toolkit.get_user_access_history("UID-002")
    
    if result["success"]:
        history = result["user_history"]
        print(f"SUCCESS: User UID-002 access history")
        print(f"Total requests: {history['total_requests']}")
        print(f"Approval rate: {history['approval_rate']}%")
        print(f"Resources accessed: {len(history['resources_accessed'])}")
        for resource in history["resources_accessed"]:
            print(f"  - {resource['resource']}: {resource['action']} ({resource['status']})")
    else:
        print("FAILED:", result.get("error"))
    
    # Test 3: Get manager's approval workload
    print("\n3. Testing manager approval analysis...")
    result = agent.toolkit.get_manager_approvals("Manager2")
    
    if result["success"]:
        analysis = result["manager_analysis"] 
        print(f"SUCCESS: Manager2 approval analysis")
        print(f"Total approvals: {analysis['total_approvals']}")
        print(f"Approved: {analysis['approved_count']}")
        print(f"Resources managed: {analysis['resources_managed']}")
        print(f"Users served: {analysis['users_served']}")
    else:
        print("FAILED:", result.get("error"))
    
    # Test 4: Query tickets by resource
    print("\n4. Testing resource-based queries...")
    result = agent.toolkit.query_ticket_information(resource="Prod DB")
    
    if result["success"]:
        print(f"SUCCESS: Found {result['insights']['total_matches']} tickets for Prod DB")
        print(f"Users involved: {result['insights']['users_involved']}")
        print(f"Actions requested: {result['insights']['actions_requested']}")
    else:
        print("FAILED:", result.get("error"))
    
    # Test 5: Analyze access patterns
    print("\n5. Testing access pattern analysis...")
    result = agent.toolkit.analyze_access_patterns()
    
    if result["success"]:
        analysis = result["analysis"]
        print(f"SUCCESS: Access pattern analysis")
        print(f"Total requests analyzed: {analysis['total_requests']}")
        print(f"Approval rate: {analysis['approval_rate']}%")
        print("Common patterns:")
        for pattern in analysis["common_patterns"]:
            print(f"  - {pattern}")
    else:
        print("FAILED:", result.get("error"))

def test_agent_queries():
    """Test agent-based natural language queries"""
    print_section("NATURAL LANGUAGE QUERIES")
    
    agent = ServiceNowIntegrationAgent()
    
    queries = [
        {
            "question": "Show me all approved tickets",
            "operation": "query_tickets",
            "params": {"status": "Approved"}
        },
        {
            "question": "What access does UID-001 have?",
            "operation": "user_history", 
            "params": {"user_id": "UID-001"}
        },
        {
            "question": "How many tickets has Manager1 approved?",
            "operation": "manager_approvals",
            "params": {"manager": "Manager1"}
        },
        {
            "question": "Show me all Jenkins access requests",
            "operation": "resource_query",
            "params": {"resource": "Jenkins"}
        }
    ]
    
    for i, query in enumerate(queries, 1):
        print(f"\n{i}. Question: {query['question']}")
        
        # Use the agent's natural language processing
        if query["operation"] == "query_tickets":
            result = agent.manage_servicenow_request(
                operation="get_tickets",
                status=query["params"]["status"]
            )
        elif query["operation"] == "user_history":
            # Direct toolkit call for user history
            result = agent.toolkit.get_user_access_history(query["params"]["user_id"])
            if result["success"]:
                history = result["user_history"]
                print(f"Answer: User {query['params']['user_id']} has {history['total_requests']} requests with {history['approval_rate']}% approval rate")
                continue
        elif query["operation"] == "manager_approvals":
            result = agent.toolkit.get_manager_approvals(query["params"]["manager"])
            if result["success"]:
                analysis = result["manager_analysis"]
                print(f"Answer: Manager {query['params']['manager']} has approved {analysis['approved_count']} out of {analysis['total_approvals']} total tickets")
                continue
        elif query["operation"] == "resource_query":
            result = agent.toolkit.query_ticket_information(resource=query["params"]["resource"])
            if result["success"]:
                print(f"Answer: Found {result['insights']['total_matches']} requests for {query['params']['resource']}")
                continue
        
        if result["success"]:
            print("Answer:", result["agent_response"][:150] + "...")
        else:
            print("Failed to answer:", result.get("error"))

def main():
    """Run ServiceNow specific tests"""
    print("SERVICENOW INTEGRATION AGENT - SPECIFIC DATA QUERIES")
    print("Testing with your actual ServiceNow collection data")
    
    try:
        test_specific_ticket_queries()
        test_agent_queries()
        
        print_section("SUMMARY")
        print("Your ServiceNow Integration Agent can now handle:")
        print("• Specific ticket lookups by ID (SN-1001, SN-1002, etc.)")
        print("• User access history analysis (UID-001, UID-002, etc.)")
        print("• Manager approval workload (Manager1, Manager2, etc.)")
        print("• Resource-based queries (Prod DB, Jenkins, etc.)")
        print("• Access pattern analysis and trends")
        print("• Natural language queries about tickets and approvals")
        
    except Exception as e:
        print(f"Test failed with error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
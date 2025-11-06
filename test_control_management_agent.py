#!/usr/bin/env python3
"""
Simple working test for Control Management Agent
"""

from control_management_agent import ControlManagementAgent

def main():
    print("Control Management Agent Test")
    print("=" * 40)
    
    # Initialize agent
    print("\n1. Initializing agent...")
    agent = ControlManagementAgent()
    
    # Test 1: Get a specific control
    print("\n2. Testing get control...")
    result = agent.manage_control_request("get", control_id="CTRL-001")
    
    if result["success"]:
        print("SUCCESS: Get control worked")
        print("Response preview:", result["agent_response"][:200] + "...")
    else:
        print("FAILED:", result.get("error"))
    
    # Test 2: Search controls
    print("\n3. Testing search controls...")
    result = agent.manage_control_request("search", query="Review", limit=3)
    
    if result["success"]:
        print("SUCCESS: Search controls worked")
        print("Response preview:", result["agent_response"][:200] + "...")
    else:
        print("FAILED:", result.get("error"))
    
    # Test 3: Database statistics
    print("\n4. Testing database stats...")
    result = agent.manage_control_request("stats")
    
    if result["success"]:
        print("SUCCESS: Database stats worked")
        print("Response preview:", result["agent_response"][:200] + "...")
    else:
        print("FAILED:", result.get("error"))
    
    print("\n" + "=" * 40)
    print("Test complete!")

if __name__ == "__main__":
    main()
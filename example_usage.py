#!/usr/bin/env python3
"""
Simple usage example for the Policy Interpretation Agent
"""

from agents.policy_agent.policy_interpretation_agent import PolicyInterpretationAgent

def main():
    # Initialize the agent
    print("Initializing Policy Interpretation Agent...")
    agent = PolicyInterpretationAgent()
    
    # Example 1: Interpret policy for access control
    print("\n" + "="*50)
    print("EXAMPLE 1: Access Control Policy Analysis")
    print("="*50)
    
    result = agent.interpret_policy_document(
        query="What are the multi-factor authentication requirements for accessing financial systems?",
        frameworks=["iso_27001", "rbi"],
        control_id="CTRL-021"
    )
    
    if result["analysis_successful"]:
        print("SUCCESS: Policy analysis completed")
        print("\nAgent Response:")
        print(result["agent_response"])
    else:
        print("FAILED:", result["error"])
    
    # Example 2: Search for specific policy content
    print("\n" + "="*50)
    print("EXAMPLE 2: Semantic Policy Search")
    print("="*50)
    
    search_result = agent.semantic_search_request(
        search_query="data encryption at rest requirements",
        frameworks=["trm", "rbi"],
        max_results=3
    )
    
    if search_result["success"]:
        print("SUCCESS: Semantic search completed")
        print("\nSearch Results:")
        print(search_result["search_results"])
    else:
        print("FAILED:", search_result["error"])
    
    # Example 3: Get control enhancement suggestions
    print("\n" + "="*50)
    print("EXAMPLE 3: Control Enhancement Suggestions")
    print("="*50)
    
    enhancement_result = agent.generate_control_enhancement_suggestions(
        control_id="CTRL-025",
        current_control_text="Users must use strong passwords with minimum 8 characters.",
        target_frameworks=["iso_27001", "rbi"]
    )
    
    if enhancement_result["success"]:
        print("SUCCESS: Enhancement suggestions generated")
        print("\nSuggestions:")
        print(enhancement_result["enhancement_suggestions"])
    else:
        print("FAILED:", enhancement_result["error"])

if __name__ == "__main__":
    main()
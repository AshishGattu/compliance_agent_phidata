#!/usr/bin/env python3
"""
Policy Interpretation Agent Query Script (RAG)
V2: This script now fetches control data from MongoDB *first*,
then passes that data to the agent for analysis.
"""

import sys
import re
from rich.console import Console
from rich.markdown import Markdown

# Import your agent from its file location
from agents.policy_agent.policy_interpretation_agent import EnhancedPolicyInterpretationAgent

def main():
    console = Console()
    console.print("[bold cyan]=== Enhanced Policy Interpretation Agent ===[/bold cyan]")
    
    # Regex to find control IDs like 'CTRL-021' or 'HR-001'
    control_id_pattern = re.compile(r'^([A-Z_]+-\d+)(?:\s*:\s*(.*))?$')
    
    # Initialize the agent
    try:
        agent = EnhancedPolicyInterpretationAgent(agent_id="main_policy_agent")
        # NEW: Get direct access to the agent's toolkit
        toolkit = agent.toolkit
    except Exception as e:
        console.print(f"[bold red]Error initializing agent:[/bold red] {e}")
        console.print("Please ensure Qdrant, Ollama, Groq API key, and MONGODB_URL are set.")
        sys.exit(1)

    console.print("[green]✓ Agent initialized successfully.[/green]")
    console.print("Type your query (e.g., 'CTRL-021' or 'what is access control?')")
    console.print("Type 'exit' or 'quit' to end.")
    
    while True:
        console.print("\n" + "-"*50)
        query_input = console.input("[bold]Your Query: [/bold]")
        
        if query_input.lower() in ['exit', 'quit']:
            console.print("[yellow]Goodbye![/yellow]")
            break
            
        if not query_input:
            continue

        control_id = None
        control_details = None
        query_text = query_input # Default query is the full input
        
        match = control_id_pattern.match(query_input)
        
        # === NEW WORKFLOW: FETCH, THEN THINK ===
        if match:
            control_id = match.group(1)
            console.print(f"[cyan]Fetching details for {control_id} from MongoDB...[/cyan]")
            
            # 1. FETCH DATA FROM MONGO (Direct Python call, no LLM)
            mongo_result = toolkit.get_control_details_from_mongo(control_id)
            
            if mongo_result["success"]:
                control_details = mongo_result
                # Use the *real* control statement as the new query
                query_text = control_details["controlStatement"]
                
                # 2. DISPLAY DATA (Immediately, before LLM)
                console.print("\n" + "="*20 + " [bold]Control Details (from MongoDB)[/bold] " + "="*20)
                console.print(f"[bold]Control ID:[/bold] {control_details['controlID']}")
                console.print(f"[bold]Control Name:[/bold] {control_details['controlName']}")
                console.print(f"[bold]Control Statement:[/bold] {control_details['controlStatement']}")
                console.print("="*60)
                
            else:
                # If Mongo lookup fails, print error and stop
                console.print(f"[bold red]MongoDB Error:[/bold] {mongo_result['error']}")
                continue # Go back to the start of the loop
        
        console.print("\n[cyan]Thinking... (searching Qdrant and analyzing...)[/cyan]")
        
        # 3. CALL AGENT FOR ANALYSIS
        # We pass in the control_details we just fetched
        result = agent.interpret_policy(
            query=query_text,
            control_id=control_id,
            control_details=control_details # Pass the fetched data to the agent
        )
        
        console.print("\n" + "="*20 + " [bold]Agent Compliance Analysis[/bold] " + "="*20)
        if result["success"]:
            md = Markdown(result["agent_response"])
            console.print(md)
        else:
            console.print(f"[bold red]Error processing query:[/bold red] {result.get('error')}")

if __name__ == "__main__":
    main()
import os
import re

AGENT_FILE_PATH = os.path.join("agents", "policy_agent", "policy_interpretation_agent.py")

# The broken code block to find
broken_code = """
                    # Process results
                    for result in search_results:
                        document = result.get("document", {})
                        content = document.get("content", "")
                        meta = document.get("meta", {})
"""

# The correct code block to replace it with
fixed_code = """
                    # Process results
                    for result in search_results:
                        
                        # === START FIX (Applied by fix_my_agent.py) ===
                        # Get the Document object (it's an object, not a dict)
                        document = result.get("document")
                        
                        # Skip if the document is missing
                        if not document:
                            continue

                        # Use dot notation (object.content) to get data
                        content = document.content if hasattr(document, 'content') else ""
                        meta = document.meta if hasattr(document, 'meta') else {}
                        # === END FIX ===
"""

def apply_fix():
    print(f"--- Running Agent Fix Script ---")
    if not os.path.exists(AGENT_FILE_PATH):
        print(f"ERROR: Could not find agent file at: {AGENT_FILE_PATH}")
        print("Please ensure you are running this script from the root 'compliance_agent_phidata' folder.")
        return

    print(f"Reading agent file: {AGENT_FILE_PATH}")
    try:
        with open(AGENT_FILE_PATH, 'r') as f:
            content = f.read()
        
        if fixed_code in content:
            print("✅ Your agent code is already fixed. No changes needed.")
            return

        if broken_code in content:
            print("Found broken code block. Applying fix...")
            new_content = content.replace(broken_code, fixed_code)
            
            with open(AGENT_FILE_PATH, 'w') as f:
                f.write(new_content)
            
            print(f"✅ Successfully patched {AGENT_FILE_PATH}!")
            print("You can now run 'python test_policy_agent.py' again.")
        else:
            print("⚠️  Could not find the specific broken code block.")
            print("Please ask for help, as the file may have been modified.")

    except Exception as e:
        print(f"An error occurred: {e}")

if __name__ == "__main__":
    apply_fix()
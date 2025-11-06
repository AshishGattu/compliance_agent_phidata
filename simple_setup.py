#!/usr/bin/env python3
"""
Simple setup script for Policy Interpretation Agent
Uses only Groq for LLM and Ollama for embeddings
"""

import os
import subprocess
import sys
from pathlib import Path

def check_command(command):
    """Check if a command is available"""
    try:
        subprocess.run([command, "--version"], capture_output=True, check=True)
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        return False

def setup_environment():
    """Setup environment file"""
    env_path = Path(".env")
    
    if not env_path.exists():
        env_content = """# API Keys (only Groq needed)
GROQ_API_KEY=your_groq_api_key_here

# Qdrant Configuration
QDRANT_URL=http://localhost:6333
QDRANT_API_KEY=

# Ollama Configuration (for embeddings)
OLLAMA_HOST=http://localhost:11434

# Agent Configuration
AGENT_DEBUG_MODE=True
CHUNK_SIZE=1000
OVERLAP_SIZE=100
"""
        
        with open(env_path, "w") as f:
            f.write(env_content)
        
        print("✓ Created .env file")
        print("⚠ Please update .env with your actual GROQ_API_KEY")
    else:
        print("✓ .env file already exists")

def check_ollama_setup():
    """Check Ollama setup and models"""
    if not check_command("ollama"):
        print("⚠ Ollama not found. Please install Ollama first:")
        print("  Visit: https://ollama.ai")
        return False
    
    print("✓ Ollama found")
    
    # Check if embedding model is available
    try:
        result = subprocess.run(["ollama", "list"], capture_output=True, text=True)
        if "nomic-embed-text" not in result.stdout:
            print("Installing nomic-embed-text model...")
            subprocess.run(["ollama", "pull", "nomic-embed-text"], check=True)
            print("✓ Installed nomic-embed-text model")
        else:
            print("✓ nomic-embed-text model already available")
    except subprocess.CalledProcessError as e:
        print(f"⚠ Could not setup Ollama model: {e}")
        return False
    
    return True

def check_qdrant():
    """Check if Qdrant is running"""
    import requests
    
    try:
        response = requests.get("http://localhost:6333/health", timeout=5)
        if response.status_code == 200:
            print("✓ Qdrant is running on port 6333")
            return True
    except requests.RequestException:
        pass
    
    try:
        response = requests.get("http://localhost:6333/health", timeout=5)
        if response.status_code == 200:
            print("✓ Qdrant is running on port 6333")
            print("⚠ Please update QDRANT_URL in .env to http://localhost:6333")
            return True
    except requests.RequestException:
        pass
    
    print("⚠ Qdrant not detected. Please start Qdrant:")
    print("  docker run -d -p 6333:6333 --name qdrant-compliance qdrant/qdrant")
    return False

def main():
    """Main setup function"""
    print("=== Policy Interpretation Agent Setup ===")
    print("Using Groq for LLM and Ollama for embeddings")
    
    # Setup environment
    setup_environment()
    
    # Check dependencies
    print("\nChecking dependencies...")
    
    # Check Ollama
    ollama_ok = check_ollama_setup()
    
    # Check Qdrant
    qdrant_ok = check_qdrant()
    
    print("\n=== Setup Summary ===")
    if ollama_ok:
        print("✓ Ollama ready")
    else:
        print("⚠ Ollama needs setup")
    
    if qdrant_ok:
        print("✓ Qdrant ready")
    else:
        print("⚠ Qdrant needs to be started")
    
    print("\nNext steps:")
    print("1. Update .env with your GROQ_API_KEY")
    if not qdrant_ok:
        print("2. Start Qdrant: docker run -d -p 6333:6333 qdrant/qdrant")
    print(f"3. Run test: python test_policy_agent.py")
    
    print("\nThe agent will work with just Groq even if Qdrant/Ollama aren't ready yet!")

if __name__ == "__main__":
    main()
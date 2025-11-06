#!/bin/bash

echo "=== Complete Policy Interpretation Agent Setup ==="
echo "Vector Database Integration with Qdrant + Ollama"

# 1. Setup Docker containers
echo "Setting up Qdrant..."
docker rm -f qdrant-compliance 2>/dev/null
docker run -d -p 6333:6333 --name qdrant-compliance qdrant/qdrant
echo "✓ Qdrant running on port 6333"

# 2. Check Ollama installation
if ! command -v ollama &> /dev/null; then
    echo "Installing Ollama..."
    curl -fsSL https://ollama.ai/install.sh | sh
    echo "✓ Ollama installed"
else
    echo "✓ Ollama already installed"
fi

# 3. Pull embedding model
echo "Setting up embedding model..."
ollama pull nomic-embed-text
echo "✓ nomic-embed-text model ready"

# 4. Install Python dependencies
echo "Installing Python dependencies..."
pip install phidata groq pydantic python-dotenv qdrant-client requests

# 5. Create proper .env file
cat > .env << 'EOF'
# Groq API Key (required)
GROQ_API_KEY=your_groq_api_key_here

# Qdrant Configuration  
QDRANT_URL=http://localhost:6333
QDRANT_API_KEY=

# Ollama Configuration
OLLAMA_HOST=http://localhost:11434

# Agent Configuration
AGENT_DEBUG_MODE=True
EOF

echo "✓ Environment file created"

# 6. Wait for services to be ready
echo "Waiting for services to start..."
sleep 5

echo ""
echo "=== Setup Complete ==="
echo "Next steps:"
echo "1. Update .env with your GROQ_API_KEY"
echo "2. Run: python vector_db_setup.py"
echo "3. Run: python test_enhanced_agent.py"
echo ""
echo "Your policy documents will be processed and stored in Qdrant for semantic search."
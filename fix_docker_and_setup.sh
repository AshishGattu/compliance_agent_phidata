#!/bin/bash

echo "=== Compliance Agent Setup Script ==="

# 1. Stop any existing Qdrant containers
echo "Stopping existing Qdrant containers..."
docker stop $(docker ps -q --filter "ancestor=qdrant/qdrant") 2>/dev/null
docker rm $(docker ps -aq --filter "ancestor=qdrant/qdrant") 2>/dev/null

# 2. Start Qdrant on a different port if 6333 is busy
echo "Starting Qdrant on port 6333..."
docker run -d -p 6333:6333 --name qdrant-compliance qdrant/qdrant

# 3. Install required dependencies
echo "Installing dependencies..."
pip install openai numpy tiktoken sentence-transformers transformers torch

# 4. Create .env file if it doesn't exist
if [ ! -f .env ]; then
    echo "Creating .env file..."
    cat > .env << EOF
# API Keys (replace with your actual keys)
GROQ_API_KEY=your_groq_api_key_here
OPENAI_API_KEY=your_openai_api_key_here

# Qdrant Configuration (using alternate port)
QDRANT_URL=http://localhost:6333
QDRANT_API_KEY=

# Agent Configuration
AGENT_DEBUG_MODE=True
CHUNK_SIZE=1000
OVERLAP_SIZE=100
EOF
    echo "✓ .env file created. Please update it with your API keys."
else
    # Update Qdrant URL to use port 6333
    sed -i.bak 's/QDRANT_URL=http:\/\/localhost:6333/QDRANT_URL=http:\/\/localhost:6333/' .env
    echo "✓ Updated .env to use port 6333"
fi

echo ""
echo "=== Setup Complete ==="
echo "1. Please update your .env file with actual API keys"
echo "2. Qdrant is running on port 6333 (mapped to container port 6333)"
echo "3. Run 'python test_policy_agent.py' to test the agent"
echo ""
echo "To check Qdrant status:"
echo "docker logs qdrant-compliance"
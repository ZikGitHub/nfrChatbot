#!/bin/bash

# Wait for Ollama to be ready
echo "Waiting for Ollama to start at ${OLLAMA_BASE_URL}..."
until curl -s ${OLLAMA_BASE_URL}/api/tags > /dev/null; do
  sleep 2
done

echo "Ollama is up. Checking models..."

# Function to pull model if not exists
# Note: This is a simplified check. Ollama tags can include :latest or version numbers.
pull_model() {
    MODEL=$1
    echo "Ensuring model $MODEL is available..."
    curl -X POST "${OLLAMA_BASE_URL}/api/pull" -d "{\"name\":\"$MODEL\"}"
}

# Pull models if specified
if [ ! -z "$LLM_MODEL" ]; then
    pull_model "$LLM_MODEL"
fi

if [ ! -z "$EMBEDDING_MODEL" ]; then
    pull_model "$EMBEDDING_MODEL"
fi

echo "Starting FastAPI application..."
exec uvicorn app.main:app --host 0.0.0.0 --port 8000

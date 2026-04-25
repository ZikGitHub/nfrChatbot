FROM python:3.11-slim

WORKDIR /app

# Install system dependencies for Ollama
RUN apt-get update && apt-get install -y \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install Ollama
RUN curl -fsSL https://ollama.com/install.sh | sh

# Copy requirements first for caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY app/ ./app/
COPY .env.example .env

# Create data directory
RUN mkdir -p /app/data/vectorstore

# Expose port
EXPOSE 8000

# Set environment variables
ENV OLLAMA_BASE_URL=http://ollama:11434

# Start Ollama server first, then run the FastAPI app
CMD ollama serve & sleep 3 && uvicorn app.main:app --host 0.0.0.0 --port 8000
FROM python:3.11-slim

WORKDIR /app

# Install only necessary system packages
RUN apt-get update && apt-get install -y \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code, frontend and entrypoint
COPY app/ ./app/
COPY frontend/ ./frontend/
COPY entrypoint.sh .
RUN chmod +x entrypoint.sh

# Create data directory
RUN mkdir -p /app/data/vectorstore

# Expose port
EXPOSE 8000

# Start via entrypoint script (handles model pulling and app start)
ENTRYPOINT ["./entrypoint.sh"]
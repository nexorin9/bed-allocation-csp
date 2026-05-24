# Python Solver Docker Image
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Install OR-Tools (includes CP-SAT solver)
RUN pip install --no-cache-dir ortools

# Copy source code
COPY src/ ./src/
COPY data/ ./data/

# Create logs directory
RUN mkdir -p logs

# Environment variables
ENV PYTHONUNBUFFERED=1
ENV SOLVER_TIMEOUT=60

# Expose port (for future HTTP API)
EXPOSE 8000

# Default command runs Python solver
CMD ["python", "-m", "src.cli", "--help"]
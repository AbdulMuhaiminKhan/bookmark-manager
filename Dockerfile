# Dockerfile
FROM python:3.11-slim

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libpq-dev \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy project code
COPY . .

# Create a non-root user
# staticfiles and media must exist here: new Docker volumes copy their owner from the image.
RUN mkdir -p staticfiles media && useradd -m appuser && chown -R appuser:appuser /app
USER appuser

# Collect static files and run migrations via entrypoint script later
# We'll use docker-compose command for that.
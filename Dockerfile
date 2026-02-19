# Lead Agents Studio - Acquisition Pipeline
FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY . .

# Expose port for API
EXPOSE 8000

# Default: run API
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]

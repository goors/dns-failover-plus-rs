FROM python:3.11-slim

WORKDIR /app

# Install dependencies
RUN pip install --no-cache-dir requests

# Copy the script
COPY failover.py .

# Run the script
CMD ["python", "-u", "failover.py"]
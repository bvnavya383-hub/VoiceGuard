
# Use a lightweight Python image
FROM python:3.12.3-slim

WORKDIR /app

COPY . /app

ENV PYTHONPATH=/app/src
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

# Render provides the PORT environment variable
EXPOSE 8000

# Start the VoiceGuard web dashboard
CMD ["python", "-m", "vsafe.webapp"]

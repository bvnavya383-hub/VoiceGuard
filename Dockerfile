
# Pinned base image; the project has ZERO third-party dependencies (stdlib only).
FROM python:3.12.3-slim

WORKDIR /app
COPY . /app

ENV PYTHONPATH=/app/src PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1

CMD ["sh", "-c", "python -m unittest discover -s tests -t . && python -m vsafe run"]


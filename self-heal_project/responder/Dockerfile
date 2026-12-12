FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /srv

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY *.py ./

# Runs as root ONLY so it can use the mounted Docker socket.
# Blast radius is limited in code: strict action allowlist + opt-in container label + cooldowns (see remediation.py).
EXPOSE 5001
CMD ["python", "server.py"]

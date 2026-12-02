FROM python:3.12-slim

WORKDIR /app

COPY main.py config.json ./

ENV PYTHONUNBUFFERED=1

ENTRYPOINT ["python", "main.py"]

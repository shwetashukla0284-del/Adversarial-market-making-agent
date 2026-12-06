FROM python:3.12.16-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src

WORKDIR /app
COPY run.py /app/run.py
COPY src/ /app/src/
COPY tests/ /app/tests/

USER 65532:65532

CMD ["python", "run.py"]

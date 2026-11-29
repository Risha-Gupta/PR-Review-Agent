FROM python:3.11-slim
ENV PYTHONUNBUFFERED=1 DB_PATH=/data/agent.db
RUN useradd -m app && mkdir /data && chown app /data
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY pr_agent ./pr_agent
USER app
VOLUME /data
EXPOSE 8000
CMD ["uvicorn", "pr_agent.api:app", "--host", "0.0.0.0", "--port", "8000"]
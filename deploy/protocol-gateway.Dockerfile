FROM python:3.12-slim
WORKDIR /app
COPY services/protocol-gateway/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt
COPY services/protocol-gateway ./services/protocol-gateway
COPY catalog/protocol-mapping.json ./catalog/protocol-mapping.json
ENV PYTHONPATH=/app/services/protocol-gateway
CMD ["python", "-m", "gateway.main"]

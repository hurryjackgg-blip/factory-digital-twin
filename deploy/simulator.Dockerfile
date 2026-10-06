FROM python:3.12-slim
WORKDIR /app
COPY services/device-simulator/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt
COPY services/device-simulator ./services/device-simulator
ENV PYTHONPATH=/app/services/device-simulator
CMD ["python", "-m", "simulator.main"]

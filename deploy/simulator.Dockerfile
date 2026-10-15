FROM python:3.12-slim
WORKDIR /app
COPY services/device-simulator/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt
COPY services/device-simulator ./services/device-simulator
# 设备清单是模拟器与后端/前端的共享契约，容器里必须一起带上
COPY catalog ./catalog
ENV PYTHONPATH=/app/services/device-simulator
ENV SIM_CATALOG_PATH=/app/catalog/device-catalog.json
CMD ["python", "-m", "simulator.main"]

FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1
WORKDIR /app
COPY semana-11/laboratorio/requirements.txt requirements-grpc.txt
COPY semana-13/laboratorio/requirements-colas.txt .
RUN pip install --no-cache-dir -r requirements-grpc.txt -r requirements-colas.txt
COPY semana-11/laboratorio/servicio_pb2*.py semana-11/laboratorio/dominio.py semana-11/laboratorio/servidor_grpc.py ./
COPY semana-13/laboratorio/cola.py .
COPY evaluacion5/api.py evaluacion5/procesador.py evaluacion5/transporte.py ./

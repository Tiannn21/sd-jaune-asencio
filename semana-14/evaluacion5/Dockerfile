FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1
WORKDIR /app
COPY semana-11/laboratorio/requirements.txt requirements-grpc.txt
COPY semana-14/laboratorio/requirements-colas.txt .
RUN pip install --no-cache-dir -r requirements-grpc.txt -r requirements-colas.txt
COPY semana-11/laboratorio/servicio_pb2*.py semana-11/laboratorio/dominio.py semana-11/laboratorio/servidor_grpc.py ./
COPY semana-07/laboratorio/cliente_http.py ./
COPY semana-14/laboratorio/cola.py semana-14/laboratorio/topico.py ./
COPY semana-14/evaluacion5/api.py semana-14/evaluacion5/procesador.py semana-14/evaluacion5/transporte.py ./

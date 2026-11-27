FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY API/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copiar código de la API
COPY API/app/ ./app/
COPY API/entrypoint.sh ./
RUN chmod +x entrypoint.sh

# Copiar el script de ingesta y el esquema
COPY ["Base de datos/job_ingesta_ofertas.py", "./job_ingesta_ofertas.py"]
COPY ["Base de datos/schema.sql", "./schema.sql"]

# Copiar el modelo y los datos necesarios para la ingesta
COPY emparejamiento-semantico/models /modelo/models
COPY emparejamiento-semantico/data /modelo/data

ENV MODELO_ROOT=/modelo
ENV PYTHONUNBUFFERED=1

EXPOSE 8000

ENTRYPOINT ["./entrypoint.sh"]

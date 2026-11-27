"""
Configuración de la API de emparejamiento semántico.
Ajusta las rutas y la conexión a la BD según tu entorno.
"""
import os
from pathlib import Path

# Ruta base al proyecto del modelo
MODELO_ROOT = Path(os.getenv(
    "MODELO_ROOT",
    r"C:\Users\Usuario\Desktop\ESTUDIOS  ARCHIVOS\UPC CICLO 10\TP1\Solucion\emparejamiento-semantico"
))

# Rutas derivadas (el modelo sigue siendo necesario)
RUTA_MODELO = MODELO_ROOT / "models" / "finetuned_final"

# Conexión a PostgreSQL (misma BD de la ingesta)
DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "5432")),
    "dbname": os.getenv("DB_NAME", "emparejamiento_semantico"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD", "postgres"),  # cambia por tu contraseña
}

# Parámetros del servicio
TOP_K_DEFAULT = 10
MAX_SEQ_LENGTH = 256
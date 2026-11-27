"""
job_ingesta_ofertas.py
----------------------
Ingesta del catálogo MTPE a la tabla `ofertas` (RF-08).

Qué hace:
1. Lee ofertas_consolidadas.csv
2. Arma el texto canónico de cada oferta
3. Usa el caché de embeddings ya generado (.npy) para no recalcular
4. Inserta / actualiza en PostgreSQL (tabla ofertas)

Uso:
    python job_ingesta_ofertas.py

Requisitos:
    pip install psycopg2-binary pandas numpy
"""

import os
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import psycopg2
from psycopg2.extras import execute_values

# ---------------------------------------------------------------------------
# CONFIGURACIÓN — usa variables de entorno (funciona en local y en Docker)
# ---------------------------------------------------------------------------
MODELO_ROOT = Path(os.getenv(
    "MODELO_ROOT",
    r"C:\Users\Usuario\Desktop\ESTUDIOS  ARCHIVOS\UPC CICLO 10\TP1\Solucion\emparejamiento-semantico"
))

RUTA_CSV = MODELO_ROOT / "data" / "raw" / "ofertas_consolidadas.csv"
RUTA_CACHE_EMB = MODELO_ROOT / "models" / "cache_embeddings_ofertas.npy"
RUTA_CACHE_IDS = MODELO_ROOT / "models" / "cache_avisoids.npy"

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "5432")),
    "dbname": os.getenv("DB_NAME", "emparejamiento_semantico"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD", "postgres"),
}

# Tamaño de lote para inserts
BATCH_SIZE = 1000


def armar_texto_canonico(row) -> str:
    """
    Plantilla canónica de la oferta (según Memoria Técnica y playground):
    TÍTULO. Sector: … Ocupacion: … Competencias: …
    Omite secciones vacías.
    """
    partes = []
    titulo = str(row.get("NOMBREAVISO", "") or "").strip()
    if titulo:
        partes.append(titulo)

    sector = str(row.get("SECTOR", "") or "").strip()
    if sector:
        partes.append(f"Sector: {sector}")

    ocupacion = str(row.get("ESCO", "") or "").strip()
    if ocupacion:
        partes.append(f"Ocupacion: {ocupacion}")

    # Competencias: si el CSV tiene una columna específica, úsala.
    # Si no, el TEXTO_OFERTA ya las incluye; aquí usamos lo que haya.
    competencias = str(row.get("COMPETENCIAS", "") or "").strip()
    if competencias:
        partes.append(f"Competencias: {competencias}")

    return ". ".join(partes) if partes else ""


def main():
    print("=== Job de ingesta de ofertas (RF-08) ===")

    # 1. Verificar archivos
    for p in (RUTA_CSV, RUTA_CACHE_EMB, RUTA_CACHE_IDS):
        if not p.exists():
            print(f"ERROR: no se encontró {p}")
            sys.exit(1)

    # 2. Cargar CSV y caché
    print("Cargando CSV y caché de embeddings…")
    df = pd.read_csv(RUTA_CSV, encoding="utf-8-sig")
    df["AVISOID"] = df["AVISOID"].astype(int)

    embeddings = np.load(RUTA_CACHE_EMB)
    avisoids_cache = np.load(RUTA_CACHE_IDS)

    if len(df) != len(avisoids_cache) or not (df["AVISOID"].values == avisoids_cache).all():
        print("ERROR: el orden/tamaño del CSV no coincide con el caché de embeddings.")
        print("Vuelve a generar el caché con probar_modelo.py o verifica los archivos.")
        sys.exit(1)

    print(f"Ofertas a ingresar: {len(df):,}")

    # 3. Conectar a PostgreSQL
    print("Conectando a PostgreSQL…")
    try:
        conn = psycopg2.connect(**DB_CONFIG)
    except Exception as e:
        print(f"ERROR de conexión: {e}")
        print("Revisa host, puerto, usuario y contraseña en DB_CONFIG.")
        sys.exit(1)

    cur = conn.cursor()

    # 4. Preparar filas
    print("Preparando datos…")
    rows = []
    for i, row in df.iterrows():
        texto = armar_texto_canonico(row)
        emb = embeddings[i].tolist()          # float4[]
        rows.append((
            int(row["AVISOID"]),
            str(row.get("NOMBREAVISO", "") or "")[:500],
            str(row.get("SECTOR", "") or "")[:200],
            str(row.get("ESCO", "") or "")[:200] or None,
            str(row.get("COMPETENCIAS", "") or "")[:2000] or None,
            texto,
            emb,
            "MTPE",
        ))

    # 5. Insertar / actualizar en lotes
    sql = """
        INSERT INTO ofertas (
            id, titulo, sector, ocupacion, competencias,
            texto_canonico, embedding, fuente
        ) VALUES %s
        ON CONFLICT (id) DO UPDATE SET
            titulo = EXCLUDED.titulo,
            sector = EXCLUDED.sector,
            ocupacion = EXCLUDED.ocupacion,
            competencias = EXCLUDED.competencias,
            texto_canonico = EXCLUDED.texto_canonico,
            embedding = EXCLUDED.embedding,
            fuente = EXCLUDED.fuente,
            fecha_ingesta = NOW()
    """

    print(f"Insertando en lotes de {BATCH_SIZE}…")
    for start in range(0, len(rows), BATCH_SIZE):
        batch = rows[start:start + BATCH_SIZE]
        execute_values(cur, sql, batch, page_size=BATCH_SIZE)
        conn.commit()
        print(f"  → {min(start + BATCH_SIZE, len(rows)):,} / {len(rows):,}")

    # 6. Verificación
    cur.execute("SELECT COUNT(*) FROM ofertas")
    total = cur.fetchone()[0]
    print(f"\nIngesta terminada. Total en tabla ofertas: {total:,}")

    cur.close()
    conn.close()
    print("Listo.")


if __name__ == "__main__":
    main()

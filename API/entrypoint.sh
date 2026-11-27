#!/bin/sh
set -e

echo "Esperando a que PostgreSQL esté listo..."
python - <<'PY'
import time, psycopg2, os, subprocess, sys

for i in range(40):
    try:
        conn = psycopg2.connect(
            host=os.getenv("DB_HOST", "db"),
            dbname=os.getenv("DB_NAME", "emparejamiento_semantico"),
            user=os.getenv("DB_USER", "postgres"),
            password=os.getenv("DB_PASSWORD", "postgres"),
        )
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM information_schema.tables WHERE table_name = 'ofertas'")
        exists = cur.fetchone()[0] > 0
        if not exists:
            print("Creando esquema...")
            if os.path.exists("/app/schema.sql"):
                with open("/app/schema.sql") as f:
                    cur.execute(f.read())
                conn.commit()
                print("Esquema creado.")
            else:
                print("ADVERTENCIA: schema.sql no encontrado.")
        cur.execute("SELECT COUNT(*) FROM ofertas")
        count = cur.fetchone()[0]
        print(f"Ofertas actuales en BD: {count}")
        conn.close()
        if count == 0:
            print("Tabla ofertas vacía. Ejecutando ingesta...")
            # El script de ingesta se copia en la imagen
            if os.path.exists("/app/job_ingesta_ofertas.py"):
                subprocess.run([sys.executable, "/app/job_ingesta_ofertas.py"], check=True)
            else:
                print("ADVERTENCIA: job_ingesta_ofertas.py no encontrado.")
        break
    except Exception as e:
        print(f"Intento {i+1}/40: {e}")
        time.sleep(2)
else:
    print("No se pudo conectar a la BD. Continuando de todos modos...")
PY

echo "Iniciando API..."
exec uvicorn app.main:app --host 0.0.0.0 --port 8000

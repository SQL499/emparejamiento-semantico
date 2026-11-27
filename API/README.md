# API — Núcleo de emparejamiento semántico

Servicio FastAPI que carga el modelo fine-tuned y expone el ranking.
**Los embeddings de ofertas se leen desde PostgreSQL** (tabla `ofertas`).

## Requisitos previos

- Python 3.10+
- Modelo fine-tuned en `emparejamiento-semantico/models/finetuned_final/`
- Base de datos `emparejamiento_semantico` con la tabla `ofertas` ya poblada (job de ingesta).

## Configuración

1. Edita `app/config.py`:
   - Ajusta `MODELO_ROOT` si es necesario.
   - Ajusta `DB_CONFIG` (usuario y contraseña de PostgreSQL).

2. O usa variables de entorno: `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `MODELO_ROOT`.

## Instalación y ejecución

```bash
cd API
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install -r requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Al arrancar verás un mensaje indicando cuántas ofertas se cargaron desde la BD.

## Endpoints

- `GET /health` — estado del modelo y de los embeddings en BD.
- `POST /register` — registro de postulante (devuelve JWT).
- `POST /login` — login (devuelve JWT).
- `POST /perfil` — guarda/actualiza el perfil del usuario autenticado (requiere Bearer token).
- `GET /perfil` — obtiene el perfil del usuario autenticado.
- `POST /match` — ranking. Requiere autenticación. Si no envías formacion/experiencia, usa el perfil guardado.  
  **Además guarda el ranking en la tabla `resultados_consulta`.**
- `GET /resultados` — devuelve el último ranking guardado del usuario (sin recalcular el modelo).

### Ejemplo de flujo

1. `POST /register` con email y password → obtienes `access_token`.
2. En Swagger, clic en **Authorize** y pega el token.
3. `POST /perfil` con formacion y experiencia.
4. `POST /match` (puedes dejar formacion/experiencia vacíos para usar el perfil guardado).

Ejemplo de body:

```json
{
  "formacion": "CONTABILIDAD (9 Ciclo)",
  "experiencia": "Emisión de comprobantes de pago, registro contable en SIAF",
  "top_k": 10
}
```

Documentación interactiva: http://127.0.0.1:8000/docs
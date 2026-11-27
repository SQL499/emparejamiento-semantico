"""
Carga del modelo fine-tuned y funciones de ranking.
Los embeddings de ofertas se leen desde PostgreSQL.
"""
import numpy as np
import psycopg2
from sentence_transformers import SentenceTransformer
from .config import RUTA_MODELO, MAX_SEQ_LENGTH, DB_CONFIG

_model = None
_embeddings = None
_avisoids = None
_ofertas_meta = None   # dict avisoid -> {titulo, sector, ocupacion}


def get_model() -> SentenceTransformer:
    """Carga el modelo una sola vez (singleton)."""
    global _model
    if _model is None:
        if not RUTA_MODELO.exists():
            raise FileNotFoundError(f"No se encontró el modelo en: {RUTA_MODELO}")
        _model = SentenceTransformer(str(RUTA_MODELO))
        _model.max_seq_length = MAX_SEQ_LENGTH
    return _model


def cargar_embeddings_desde_bd():
    """
    Carga embeddings + metadatos de la tabla ofertas.
    Se ejecuta una sola vez y se mantiene en memoria.
    """
    global _embeddings, _avisoids, _ofertas_meta
    if _embeddings is not None:
        return _embeddings, _avisoids, _ofertas_meta

    print("Cargando embeddings desde PostgreSQL…")
    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor()
    cur.execute("""
        SELECT id, titulo, sector, ocupacion, embedding
        FROM ofertas
        WHERE activo = TRUE AND embedding IS NOT NULL
        ORDER BY id
    """)
    rows = cur.fetchall()
    cur.close()
    conn.close()

    if not rows:
        raise RuntimeError("La tabla ofertas está vacía o no tiene embeddings.")

    avisoids = []
    embeddings = []
    meta = {}
    for avisoid, titulo, sector, ocupacion, emb in rows:
        avisoids.append(avisoid)
        embeddings.append(np.array(emb, dtype=np.float32))
        meta[avisoid] = {
            "titulo": titulo or "",
            "sector": sector or "",
            "ocupacion": ocupacion or "",
        }

    _avisoids = np.array(avisoids)
    _embeddings = np.vstack(embeddings)
    _ofertas_meta = meta
    print(f"Embeddings cargados: {len(_avisoids):,} ofertas.")
    return _embeddings, _avisoids, _ofertas_meta


def encode_perfil(formacion: str, experiencia: str) -> np.ndarray:
    """Genera el embedding del perfil con la plantilla canónica."""
    texto = f"Formacion: {formacion}. Experiencia: {experiencia}".strip()
    model = get_model()
    return model.encode(texto, normalize_embeddings=True)


def rankear(embedding_perfil: np.ndarray, top_k: int = 10):
    """
    Calcula el ranking contra el corpus de ofertas (desde BD).
    Devuelve lista de dicts con avisoid, score y metadatos.
    """
    embeddings, avisoids, meta = cargar_embeddings_desde_bd()
    scores = embeddings @ embedding_perfil
    top_idx = np.argsort(-scores)[:top_k]

    resultados = []
    for i in top_idx:
        aid = int(avisoids[i])
        m = meta.get(aid, {})
        resultados.append({
            "avisoid": aid,
            "score": float(scores[i]),
            "titulo": m.get("titulo", ""),
            "sector": m.get("sector", ""),
            "ocupacion": m.get("ocupacion", ""),
        })
    return resultados

"""
API FastAPI del núcleo de emparejamiento semántico.
Incluye autenticación (RF-01) y gestión de perfil (RF-02).
Los embeddings se leen desde PostgreSQL.
"""
import time
from typing import Optional
from fastapi import FastAPI, HTTPException, Depends
from .schemas import (
    PerfilRequest, RankingResponse, OfertaResultado, HealthResponse,
    UsuarioRegistro, UsuarioLogin, TokenResponse, PerfilCreate, PerfilResponse,
)
from .model import get_model, encode_perfil, rankear, cargar_embeddings_desde_bd
from .auth import (
    get_current_user, hash_password, verify_password, create_access_token, get_db,
)
from .config import TOP_K_DEFAULT, DB_CONFIG
import psycopg2

app = FastAPI(
    title="Emparejamiento Semántico API",
    description="API del modelo de embeddings para matching perfil-oferta (MVP)",
    version="0.3.0",
)


@app.on_event("startup")
def startup():
    try:
        get_model()
        cargar_embeddings_desde_bd()
    except Exception as e:
        print(f"[WARN] No se pudo pre-cargar todo al inicio: {e}")


# ---------------------------------------------------------------------------
# Health
# ---------------------------------------------------------------------------
@app.get("/health", response_model=HealthResponse)
def health():
    modelo_ok = False
    emb_ok = False
    n = None
    try:
        get_model()
        modelo_ok = True
    except Exception:
        pass
    try:
        emb, ids, _ = cargar_embeddings_desde_bd()
        emb_ok = True
        n = len(ids)
    except Exception:
        pass
    return HealthResponse(
        status="ok" if (modelo_ok and emb_ok) else "parcial",
        modelo_cargado=modelo_ok,
        embeddings_cargados=emb_ok,
        num_ofertas=n,
    )


# ---------------------------------------------------------------------------
# Auth (RF-01)
# ---------------------------------------------------------------------------
@app.post("/register", response_model=TokenResponse)
def register(data: UsuarioRegistro):
    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor()
    try:
        cur.execute("SELECT id FROM usuarios WHERE email = %s", (data.email,))
        if cur.fetchone():
            raise HTTPException(status_code=400, detail="El email ya está registrado")
        pwd_hash = hash_password(data.password)
        cur.execute(
            "INSERT INTO usuarios (email, password_hash, nombre) VALUES (%s, %s, %s) RETURNING id",
            (data.email, pwd_hash, data.nombre),
        )
        user_id = cur.fetchone()[0]
        conn.commit()
    finally:
        cur.close()
        conn.close()

    token = create_access_token({"sub": str(user_id)})
    return TokenResponse(access_token=token)


@app.post("/login", response_model=TokenResponse)
def login(data: UsuarioLogin):
    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor()
    try:
        cur.execute(
            "SELECT id, password_hash FROM usuarios WHERE email = %s AND activo = TRUE",
            (data.email,),
        )
        row = cur.fetchone()
        if not row or not verify_password(data.password, row[1]):
            raise HTTPException(status_code=401, detail="Email o contraseña incorrectos")
        user_id = row[0]
    finally:
        cur.close()
        conn.close()

    token = create_access_token({"sub": str(user_id)})
    return TokenResponse(access_token=token)


# ---------------------------------------------------------------------------
# Perfil (RF-02)
# ---------------------------------------------------------------------------
@app.post("/perfil", response_model=PerfilResponse)
def guardar_perfil(data: PerfilCreate, current_user: dict = Depends(get_current_user)):
    texto = f"Formacion: {data.formacion}. Experiencia: {data.experiencia}"
    emb = encode_perfil(data.formacion, data.experiencia).tolist()

    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor()
    try:
        cur.execute(
            """
            INSERT INTO perfiles (usuario_id, formacion, experiencia, embedding)
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (usuario_id) DO UPDATE SET
                formacion = EXCLUDED.formacion,
                experiencia = EXCLUDED.experiencia,
                embedding = EXCLUDED.embedding,
                updated_at = NOW()
            RETURNING formacion, experiencia, texto_canonico, updated_at
            """,
            (current_user["id"], data.formacion, data.experiencia, emb),
        )
        row = cur.fetchone()
        conn.commit()
    finally:
        cur.close()
        conn.close()

    return PerfilResponse(
        formacion=row[0],
        experiencia=row[1],
        texto_canonico=row[2],
        updated_at=str(row[3]) if row[3] else None,
    )


@app.get("/perfil", response_model=PerfilResponse)
def obtener_perfil(current_user: dict = Depends(get_current_user)):
    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor()
    try:
        cur.execute(
            "SELECT formacion, experiencia, texto_canonico, updated_at FROM perfiles WHERE usuario_id = %s",
            (current_user["id"],),
        )
        row = cur.fetchone()
    finally:
        cur.close()
        conn.close()

    if not row:
        raise HTTPException(status_code=404, detail="Aún no tienes un perfil guardado")
    return PerfilResponse(
        formacion=row[0],
        experiencia=row[1],
        texto_canonico=row[2],
        updated_at=str(row[3]) if row[3] else None,
    )


# ---------------------------------------------------------------------------
# Matching
# ---------------------------------------------------------------------------
@app.post("/match", response_model=RankingResponse)
def match(
    req: Optional[PerfilRequest] = None,
    current_user: dict = Depends(get_current_user),
):
    """
    Ranking. Si no se envían formacion/experiencia (o no hay body), usa el perfil guardado del usuario.
    """
    formacion = None
    experiencia = None
    top_k = TOP_K_DEFAULT

    if req is not None:
        formacion = req.formacion
        experiencia = req.experiencia
        top_k = req.top_k or TOP_K_DEFAULT

    if not formacion or not experiencia:
        conn = psycopg2.connect(**DB_CONFIG)
        cur = conn.cursor()
        try:
            cur.execute(
                "SELECT formacion, experiencia FROM perfiles WHERE usuario_id = %s",
                (current_user["id"],),
            )
            row = cur.fetchone()
        finally:
            cur.close()
            conn.close()
        if not row or not row[0] or not row[1]:
            raise HTTPException(
                status_code=400,
                detail="Debes enviar formacion y experiencia, o tener un perfil guardado",
            )
        formacion, experiencia = row[0], row[1]

    t0 = time.perf_counter()
    try:
        emb_perfil = encode_perfil(formacion, experiencia)
        ranking = rankear(emb_perfil, top_k=top_k)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error en matching: {e}")

    resultados = [
        OfertaResultado(
            rank=rank,
            avisoid=item["avisoid"],
            score=round(item["score"], 4),
            titulo=item["titulo"][:120] if item["titulo"] else None,
            sector=item["sector"][:80] if item["sector"] else None,
            ocupacion=item["ocupacion"][:80] if item["ocupacion"] else None,
        )
        for rank, item in enumerate(ranking, 1)
    ]

    ms = (time.perf_counter() - t0) * 1000
    texto = f"Formacion: {formacion}. Experiencia: {experiencia}"

    # Persistir resultados en la tabla resultados_consulta (RF-07 / Data Object Resultados)
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cur = conn.cursor()
        # Obtener perfil_id
        cur.execute("SELECT id FROM perfiles WHERE usuario_id = %s", (current_user["id"],))
        perfil_row = cur.fetchone()
        if perfil_row:
            perfil_id = perfil_row[0]
            # Limpiar resultados anteriores de este perfil (opcional: solo guardar el último)
            cur.execute("DELETE FROM resultados_consulta WHERE perfil_id = %s", (perfil_id,))
            # Insertar el nuevo ranking
            for r in resultados:
                cur.execute(
                    """
                    INSERT INTO resultados_consulta (perfil_id, oferta_id, score, rank)
                    VALUES (%s, %s, %s, %s)
                    """,
                    (perfil_id, r.avisoid, r.score, r.rank),
                )
            conn.commit()
        cur.close()
        conn.close()
    except Exception as e:
        print(f"[WARN] No se pudieron persistir los resultados: {e}")

    return RankingResponse(
        texto_canonico=texto,
        tiempo_ms=round(ms, 1),
        resultados=resultados,
    )


@app.get("/resultados", response_model=RankingResponse)
def obtener_resultados(current_user: dict = Depends(get_current_user)):
    """
    Devuelve el último ranking guardado del usuario (sin recalcular).
    """
    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor()
    try:
        cur.execute("SELECT id FROM perfiles WHERE usuario_id = %s", (current_user["id"],))
        perfil_row = cur.fetchone()
        if not perfil_row:
            raise HTTPException(status_code=404, detail="No tienes un perfil guardado")
        perfil_id = perfil_row[0]

        cur.execute(
            """
            SELECT rc.rank, rc.oferta_id, rc.score, o.titulo, o.sector, o.ocupacion
            FROM resultados_consulta rc
            JOIN ofertas o ON o.id = rc.oferta_id
            WHERE rc.perfil_id = %s
            ORDER BY rc.rank
            """,
            (perfil_id,),
        )
        rows = cur.fetchall()
    finally:
        cur.close()
        conn.close()

    if not rows:
        raise HTTPException(status_code=404, detail="Aún no tienes un ranking guardado")

    resultados = [
        OfertaResultado(
            rank=row[0],
            avisoid=row[1],
            score=float(row[2]),
            titulo=row[3][:120] if row[3] else None,
            sector=row[4][:80] if row[4] else None,
            ocupacion=row[5][:80] if row[5] else None,
        )
        for row in rows
    ]

    return RankingResponse(
        texto_canonico="(ranking previamente guardado)",
        tiempo_ms=0.0,
        resultados=resultados,
    )

"""
Schemas Pydantic para request/response de la API.
"""
from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional


# ---------- Auth ----------
class UsuarioRegistro(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=6)
    nombre: Optional[str] = None


class UsuarioLogin(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


# ---------- Perfil ----------
class PerfilCreate(BaseModel):
    formacion: str = Field(..., description="Formación académica")
    experiencia: str = Field(..., description="Experiencia laboral")


class PerfilResponse(BaseModel):
    formacion: Optional[str] = None
    experiencia: Optional[str] = None
    texto_canonico: Optional[str] = None
    updated_at: Optional[str] = None


# ---------- Matching ----------
class PerfilRequest(BaseModel):
    formacion: Optional[str] = None
    experiencia: Optional[str] = None
    top_k: int = Field(10, ge=1, le=50)


class OfertaResultado(BaseModel):
    rank: int
    avisoid: int
    score: float
    titulo: Optional[str] = None
    sector: Optional[str] = None
    ocupacion: Optional[str] = None


class RankingResponse(BaseModel):
    texto_canonico: str
    tiempo_ms: float
    resultados: List[OfertaResultado]


class HealthResponse(BaseModel):
    status: str
    modelo_cargado: bool
    embeddings_cargados: bool
    num_ofertas: Optional[int] = None

# -*- coding: utf-8 -*-
"""
probar_modelo.py — Playground interactivo del modelo de emparejamiento semántico.

USO (desde la raíz del proyecto, con el venv activado):
    python probar_modelo.py            → modo semántico (modelo fine-tuned)
    python probar_modelo.py --bm25     → además muestra el top-10 de BM25 (comparación)

La primera corrida codifica las 53,233 ofertas (~2 min en GPU) y guarda un caché
(.npy) para que las siguientes corridas sean instantáneas.

NOTA DE DISCIPLINA: esto es EXPLORACIÓN. Nada de lo que observes aquí entra a la
tesis como resultado; los resultados oficiales son los de results/E4_final.
"""
import sys, os, time, re, unicodedata, argparse
import numpy as np
import pandas as pd

try:
    sys.stdout.reconfigure(encoding="utf-8")   # consola Windows
except Exception:
    pass

RUTA_MODELO   = "models/finetuned_final"
RUTA_OFERTAS  = "data/raw/ofertas_consolidadas.csv"
CACHE_EMB     = "models/cache_embeddings_ofertas.npy"
CACHE_IDS     = "models/cache_avisoids.npy"
RUTA_STOPW    = "src/resources/stopwords_es.txt"
TOP_K = 10

def cargar_ofertas():
    df = pd.read_csv(RUTA_OFERTAS, encoding="utf-8-sig")
    df["AVISOID"] = df["AVISOID"].astype(int)
    return df.reset_index(drop=True)

def cargar_modelo():
    from sentence_transformers import SentenceTransformer
    m = SentenceTransformer(RUTA_MODELO)
    m.max_seq_length = 256
    return m

def embeddings_corpus(model, df):
    if os.path.exists(CACHE_EMB) and os.path.exists(CACHE_IDS):
        ids = np.load(CACHE_IDS)
        if len(ids) == len(df) and (ids == df["AVISOID"].values).all():
            print("· Caché de embeddings encontrado — carga instantánea.")
            return np.load(CACHE_EMB)
        print("· Caché no coincide con el CSV — se recalcula.")
    print(f"· Codificando {len(df):,} ofertas (una sola vez; ~2 min en GPU)…")
    t0 = time.time()
    emb = model.encode(df["TEXTO_OFERTA"].astype(str).tolist(),
                       batch_size=256, normalize_embeddings=True,
                       show_progress_bar=True)
    np.save(CACHE_EMB, emb); np.save(CACHE_IDS, df["AVISOID"].values)
    print(f"· Listo en {time.time()-t0:.0f} s. Caché guardado.")
    return emb

# ---------- BM25 opcional (misma tubería léxica §4.1 del protocolo) ----------
def _norm_lex(s):
    s = str(s).lower()
    s = unicodedata.normalize("NFD", s)
    s = "".join(c for c in s if unicodedata.category(c) != "Mn" or c == "\u0303")
    s = unicodedata.normalize("NFC", s)
    return s

def preparar_bm25(df):
    from rank_bm25 import BM25Okapi
    try:
        from nltk.stem import SnowballStemmer
        stem = SnowballStemmer("spanish").stem
    except Exception:
        stem = lambda w: w
        print("· (aviso) NLTK no disponible: BM25 sin stemming.")
    if os.path.exists(RUTA_STOPW):
        stop = set(open(RUTA_STOPW, encoding="utf-8").read().split())
    else:
        stop = set()
        print("· (aviso) stopwords_es.txt no encontrado: BM25 sin stopwords.")
    tok = lambda s: [stem(w) for w in re.findall(r"[a-z0-9ñ]+", _norm_lex(s)) if w not in stop]
    print("· Construyendo índice BM25 sobre el corpus (una vez por corrida, ~1 min)…")
    t0 = time.time()
    corpus_tok = [tok(t) for t in df["TEXTO_OFERTA"].astype(str)]
    bm25 = BM25Okapi(corpus_tok, k1=1.5, b=0.75, epsilon=0.25)
    print(f"· Índice listo en {time.time()-t0:.0f} s.")
    return bm25, tok

def mostrar(df, idxs, scores, titulo):
    print(f"\n===== {titulo} =====")
    for r, (i, s) in enumerate(zip(idxs, scores), 1):
        fila = df.iloc[i]
        esco = str(fila.get("ESCO", ""))[:45]
        print(f"{r:>2}. [{s:7.4f}] {str(fila['NOMBREAVISO'])[:62]}")
        print(f"      Sector: {str(fila.get('SECTOR',''))[:38]:38s} | Ocup.: {esco}")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bm25", action="store_true", help="mostrar también el top-10 léxico")
    args = ap.parse_args()

    df = cargar_ofertas()
    model = cargar_modelo()
    emb = embeddings_corpus(model, df)
    bm25 = None
    if args.bm25:
        bm25, tok = preparar_bm25(df)

    print("\n" + "=" * 70)
    print("PLAYGROUND — escribe un perfil y mira el top-10 de vacantes reales")
    print("(Enter vacío en 'Formación' usa un perfil de ejemplo; Ctrl+C sale)")
    print("=" * 70)
    while True:
        try:
            formacion = input("\nFormación (ej. 'CONTABILIDAD (9 Ciclo)'): ").strip()
            if not formacion:
                formacion = "CONTABILIDAD (9 Ciclo)"
                experiencia = ("Emisión de comprobantes de pago, registro contable en SIAF, "
                               "conciliaciones bancarias y apoyo en cierres mensuales")
                print(f"· Ejemplo → Formación: {formacion} | Experiencia: {experiencia[:60]}…")
            else:
                experiencia = input("Experiencia (texto libre): ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nHasta luego."); break

        # Plantilla canónica: el modelo fue entrenado/evaluado con este formato
        texto_perfil = f"Formacion: {formacion}. Experiencia: {experiencia}"
        q = model.encode(texto_perfil, normalize_embeddings=True)
        t0 = time.time()
        scores = emb @ q
        top = np.argsort(-scores)[:TOP_K]
        ms = (time.time() - t0) * 1000
        mostrar(df, top, scores[top], f"SEMÁNTICO (fine-tuned) — {ms:.1f} ms sobre 53,233 vacantes")

        if bm25 is not None:
            qs = np.array(bm25.get_scores(tok(texto_perfil)))
            topb = np.argsort(-qs)[:TOP_K]
            mostrar(df, topb, qs[topb], "BM25 (léxico) — para comparar dónde coinciden y dónde no")

        print("\nRecordatorio de lectura: el score semántico es similitud del coseno,")
        print("RELATIVA — sirve para ordenar, no es una probabilidad de compatibilidad.")

if __name__ == "__main__":
    main()

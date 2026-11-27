# Emparejamiento semántico entre perfiles laborales y ofertas de empleo

Aplicación web que ordena ofertas de trabajo del Perú según la afinidad semántica con el perfil de un postulante. El núcleo es un modelo de lenguaje ajustado sobre datos abiertos del Ministerio de Trabajo y Promoción del Empleo (MTPE). La aplicación es el vehículo que carga ese modelo, persiste el catálogo y muestra el ranking.

**Autores:** José Fernando Céspedes Ticona y José Guillermo Melgar Puertas  
**Programa:** Ciencias de la Computación, Universidad Peruana de Ciencias Aplicadas  
**Objetivo:** desarrollar un modelo de embeddings de oraciones para el emparejamiento semántico entre perfiles laborales y ofertas de empleo en el Perú, e integrarlo en una aplicación web que sirve de vehículo de demostración.

## Contenido

1. [Enlaces del entregable](#enlaces-del-entregable)
2. [Qué hace la solución](#qué-hace-la-solución)
3. [Cómo ejecutarla](#cómo-ejecutarla)
4. [Recorrido de una consulta](#recorrido-de-una-consulta)
5. [Mapa del repositorio](#mapa-del-repositorio)
6. [Frontend](#frontend)
7. [API](#api)
8. [Base de datos](#base-de-datos)
9. [Ingesta del catálogo](#ingesta-del-catálogo)
10. [Docker](#docker)
11. [El modelo](#el-modelo)
12. [Datos](#datos)
13. [Diseño experimental](#diseño-experimental)
14. [Resultados](#resultados)
15. [Código del experimento](#código-del-experimento)
16. [Preguntas que el diseño ya responde](#preguntas-que-el-diseño-ya-responde)
17. [Qué no está en este repositorio](#qué-no-está-en-este-repositorio)

## Enlaces del entregable

| Pieza | Enlace |
|---|---|
| Código, datos, resultados y memorias | https://github.com/SQL499/emparejamiento-semantico |
| Docker Compose | https://github.com/SQL499/emparejamiento-semantico/blob/main/Dockerizacion/docker-compose.yml |
| Imagen de la API (modelo y catálogo de ingesta) | https://hub.docker.com/r/sql499/emparejamiento-api |
| Imagen del frontend | https://hub.docker.com/r/sql499/emparejamiento-frontend |
| Modelo base, revisión usada en los experimentos | https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2/commit/e8f8c211226b894fcb81acc59f3b34ba3efd5f42 |

La primera descarga de la imagen de la API pesa varios GB: incluye el modelo entrenado y los archivos que la ingesta necesita. El arranque posterior es más corto.

## Qué hace la solución

Un postulante registra su formación y su experiencia. El sistema arma el texto con la misma plantilla con la que se entrenó el modelo, lo convierte en un vector de 384 dimensiones y lo compara con los vectores ya calculados de **53 233** ofertas. Devuelve las ofertas ordenadas por afinidad. El score es una similitud de coseno: sirve para ordenar, y no es una probabilidad de compatibilidad.

La arquitectura es un monolito modular de cuatro capas:

| Capa | Tecnología | Responsabilidad |
|---|---|---|
| Presentación | React 18 y Vite | Registro, perfil y ranking |
| Servicios | FastAPI | Autenticación, perfil, emparejamiento y resultados guardados |
| Modelo | Sentence Transformers | Codificar el perfil y ordenar ofertas |
| Persistencia | PostgreSQL 17 | Usuarios, perfiles, catálogo con embeddings y último ranking |

Hay una sola base de datos y un solo servicio de API. El perfil lo escribe el usuario en la interfaz. El catálogo de ofertas entra por un job por lotes.

Requerimientos funcionales, con el texto del diseño y el lugar donde el código los materializa. RF-03 a RF-06 son el aporte del modelo. RF-01, RF-02 y RF-07 habilitan la interacción. RF-08 es la ingesta del catálogo.

| ID | Requerimiento | Dónde queda |
|---|---|---|
| RF-01 | Registro y autenticación de postulantes | `POST /register`, `POST /login` |
| RF-02 | Ingresar el perfil en campos estructurados de formación y experiencia | pantallas `/perfil` y `/`, `POST /perfil`, `GET /perfil` |
| RF-03 | Procesar y normalizar el texto de perfiles y ofertas antes del análisis | plantilla canónica y colapso de espacios |
| RF-04 | Generar embeddings de perfiles y ofertas con un modelo Transformer | `SentenceTransformer`, 384 dimensiones |
| RF-05 | Calcular la compatibilidad semántica entre un perfil y un conjunto de ofertas | producto punto sobre vectores normalizados |
| RF-06 | Generar un ranking de ofertas ordenado por afinidad semántica | `POST /match` |
| RF-07 | Presentar al usuario los resultados del emparejamiento de forma comprensible | pantallas `/ranking` y `/resultados` |
| RF-08 | Persistir y servir el catálogo de ofertas del MTPE, ingerido fuera de la interfaz | `job_ingesta_ofertas.py` y tabla `ofertas` |

Requerimientos no funcionales, alineados a ISO/IEC 25010:

| ID | Requerimiento | Característica | Cómo se aborda |
|---|---|---|---|
| RNF-01 | Ejecutar el emparejamiento y devolver un ranking consistente con el perfil ingresado | Adecuación funcional | La misma plantilla y el mismo modelo en cada consulta |
| RNF-02 | Devolver el resultado en un tiempo razonable para la interacción | Eficiencia de desempeño | Medición en `results/E5_eficiencia/efficiency.json`: 72.2 ms de mediana en CPU |
| RNF-03 | Permitir ingresar el perfil y consultar resultados de manera clara | Usabilidad | Formulario de dos campos y lista ordenada de ofertas |
| RNF-04 | Proteger la información personal y laboral mediante autenticación y control de acceso | Seguridad | Contraseña con bcrypt y JWT en las rutas de perfil y ranking |
| RNF-05 | Organizar la arquitectura en componentes desacoplados: frontend, backend, modelo y base de datos | Mantenibilidad | Tres contenedores. El modelo vive dentro del backend |
| RNF-06 | Desplegarse de forma reproducible en distintos entornos mediante contenedores | Portabilidad | `Dockerizacion/docker-compose.yml` |

## Cómo ejecutarla

Requisito: Docker Desktop. No hace falta GPU. El modelo corre en CPU.

1. Clona el repositorio, o descarga solo `Dockerizacion/docker-compose.yml`.
2. Abre una terminal en la carpeta donde está ese archivo.
3. Ejecuta:

```bash
docker compose up
```

4. Abre http://localhost:5173.

La primera vez, si la tabla de ofertas está vacía, el contenedor de la API crea el esquema y carga las 53 233 ofertas. PostgreSQL usa el usuario `postgres`, la contraseña `postgres` y la base `emparejamiento_semantico`. Esos valores son los del entorno local de demostración.

Para detener:

```bash
docker compose down
```

`docker compose down -v` borra también los datos de PostgreSQL.

Puertos publicados:

| Servicio | Contenedor | Imagen | Puerto en la máquina |
|---|---|---|---|
| Base de datos | `emparejamiento-db` | `postgres:17` | 5432 |
| API | `emparejamiento-api` | `sql499/emparejamiento-api:latest` | 8000 |
| Frontend | `emparejamiento-frontend` | `sql499/emparejamiento-frontend:latest` | 5173 |

La documentación interactiva de la API queda en http://localhost:8000/docs.

Un texto de prueba, también guardado en `Ejemplo demostracion.txt`:

```text
Formacion: CIENCIAS DE LA COMPUTACION (9 Ciclo). Experiencia: Analisis de datos, desarrollo de dashboards en power BI, ciencia de datos, administracion de bases de datos
```

En la pantalla de perfil, la formación y la experiencia van en campos separados. La API los une con la plantilla canónica.

## Recorrido de una consulta

1. El navegador habla con nginx en el puerto 5173. Las rutas `/api/...` se reenvían al contenedor de la API, sin el prefijo `/api`.
2. El postulante se registra o inicia sesión. La API guarda la contraseña con bcrypt y devuelve un JWT válido 24 horas. El navegador lo conserva en `localStorage` y lo envía como `Authorization: Bearer <token>`.
3. Al guardar el perfil, PostgreSQL arma solo la columna `texto_canonico`: `Formacion: …. Experiencia: …`. Si un campo viene vacío, esa sección no aparece.
4. `POST /match` carga el modelo una sola vez (`SentenceTransformer` sobre `models/finetuned_final`, `max_seq_length = 256`) y codifica el perfil con vectores normalizados.
5. Los embeddings de las ofertas ya están en memoria. Se leyeron de la tabla `ofertas` al arrancar: 53 233 vectores de 384 dimensiones, solo filas activas y con embedding.
6. El score de cada oferta es el producto punto entre su vector y el del perfil. Con vectores normalizados, ese producto es la similitud de coseno.
7. La API devuelve el top 10 por defecto, con `avisoid`, score, título, sector y ocupación.
8. Antes de guardar, borra el ranking anterior de ese perfil e inserta el nuevo en `resultados_consulta`. `GET /resultados` lo devuelve sin volver a ejecutar el modelo.

## Mapa del repositorio

```text
Solucion/
├── README.md                      este documento
├── Ejemplo demostracion.txt       perfil de prueba
├── API/                           FastAPI y su Dockerfile
├── Frontend/                      React y nginx
├── Base de datos/                 schema.sql y el job de ingesta
├── Dockerizacion/                 docker-compose.yml
└── emparejamiento-semantico/      datos, experimento E0–E5, resultados y modelo
    ├── data/raw/                  seis CSV canónicos
    ├── models/finetuned_final/    configuración del modelo entrenado
    ├── models/MODEL_INFO.txt      revisión exacta del modelo base
    ├── models/cache_*.npy         embeddings precalculados de la ingesta
    ├── src/                       librería del experimento
    ├── scripts/                   e0_prep.py … e5_efficiency.py
    ├── tests/                     pruebas del harness de métricas
    └── results/                   métricas, rankings y logs de cada experimento
```

## Frontend

Aplicación React 18 con Vite y React Router. No usa una librería de componentes adicional. Consume la API por el prefijo `/api`.

En Docker, nginx sirve el build y hace de proxy hacia `http://api:8000`. En desarrollo local, Vite escucha en el puerto 5173 y reescribe `/api` hacia `http://127.0.0.1:8000`.

| Ruta | Pantalla | Acceso |
|---|---|---|
| `/login` | Inicio de sesión | Público |
| `/register` | Registro (correo, contraseña, nombre) | Público |
| `/` | Tablero. Muestra el texto canónico del perfil | Con token |
| `/perfil` | Edición de formación y experiencia | Con token |
| `/ranking` | Pide el ranking a `POST /match` | Con token |
| `/resultados` | Último ranking guardado, sin recalcular | Con token |
| `/oferta/:avisoid` | Detalle de una oferta | Con token |
| `/acerca` | Qué hace la herramienta y qué es ESCO | Público |

Desarrollo sin Docker, con la API ya corriendo en el puerto 8000:

```bash
cd Frontend
npm install
npm run dev
```

Node.js 18 o superior.

## API

Servicio FastAPI 0.3.0. Al arrancar intenta cargar el modelo y los embeddings. Si la base todavía está vacía, escribe una advertencia y sigue: el entrypoint de Docker corre la ingesta antes de levantar Uvicorn.

Estructura:

```text
API/
├── app/
│   ├── main.py       endpoints
│   ├── model.py      carga del modelo y ranking
│   ├── auth.py       bcrypt y JWT
│   ├── schemas.py    contratos Pydantic
│   └── config.py     rutas y conexión
├── Dockerfile
├── entrypoint.sh     espera a PostgreSQL, crea el esquema e ingesta si hace falta
└── requirements.txt
```

| Método | Ruta | Qué hace | Token |
|---|---|---|---|
| GET | `/health` | Estado del modelo y cantidad de embeddings en memoria | No |
| POST | `/register` | Crea el postulante y devuelve el JWT | No |
| POST | `/login` | Devuelve el JWT | No |
| POST | `/perfil` | Crea o actualiza formación y experiencia | Sí |
| GET | `/perfil` | Devuelve el perfil, incluido `texto_canonico` | Sí |
| POST | `/match` | Calcula el ranking y lo guarda | Sí |
| GET | `/resultados` | Devuelve el último ranking guardado | Sí |

Si `POST /match` no recibe formación ni experiencia, usa el perfil guardado. Un cuerpo típico:

```json
{
  "formacion": "CONTABILIDAD (9 Ciclo)",
  "experiencia": "Emisión de comprobantes de pago, registro contable en SIAF",
  "top_k": 10
}
```

Variables de entorno: `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `MODELO_ROOT`. En Docker, `MODELO_ROOT=/modelo` y el modelo queda en `/modelo/models/finetuned_final`. Fuera de Docker, `config.py` trae una ruta local de desarrollo: hay que apuntar `MODELO_ROOT` a la carpeta `emparejamiento-semantico`.

El conflicto de `passlib` con bcrypt 4.1 o superior está fijado en `requirements.txt` con `bcrypt<4.1`. Sin ese tope, `POST /register` respondía 500.

Evolución del servicio:

| Fecha | Cambio |
|---|---|
| 2026-10-16 | Primera versión. El ranking leía un caché `.npy` |
| 2026-10-19 | Los embeddings pasan a leerse desde PostgreSQL |
| 2026-10-20 | Autenticación, perfil y persistencia del ranking |
| 2026-10-20 | Tope de bcrypt |

Flujos probados con Swagger y Postman: registro, perfil, matching con datos del cuerpo y con el perfil guardado, y lectura del ranking persistido.

Arranque manual, además de tener PostgreSQL con el catálogo ya cargado y el archivo de pesos del modelo:

```bash
cd API
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Python 3.10 o superior. El clon de GitHub no incluye `model.safetensors`. Sin ese archivo, el arranque manual no encuentra el modelo. La imagen de Docker sí lo trae.

## Base de datos

PostgreSQL 17, base `emparejamiento_semantico`. El script es `Base de datos/schema.sql`. Materializa los objetos de la arquitectura lógica: usuarios, perfil, ofertas, vectores y resultados. El sistema es transaccional. La normalización es práctica: el embedding vive en la misma fila de la oferta para no juntar 53 233 filas en cada consulta. No se usa `pgvector` en este MVP. El cálculo de similitud ocurre en la API, sobre la matriz cargada en memoria. `pgvector` queda como evolución si el catálogo crece o si la búsqueda debe hacerse dentro de la base.

| Tabla | Para qué | Relación |
|---|---|---|
| `usuarios` | Correo único, hash de contraseña, nombre, activo | — |
| `perfiles` | Formación, experiencia y `texto_canonico` generado | 1:1 con `usuarios`. Si se borra el usuario, se borra el perfil |
| `ofertas` | Aviso del MTPE, texto canónico y embedding `FLOAT4[]` de 384 | La clave es el `AVISOID` original |
| `resultados_consulta` | Posición, score y fecha del último ranking | N:1 con `perfiles` y con `ofertas` |

`texto_canonico` de `perfiles` es una columna `GENERATED ALWAYS AS … STORED`. La plantilla no puede desviarse de la del entrenamiento aunque alguien escriba el texto a mano. La ocupación de una oferta puede ser nula: el 14.9 % del catálogo no trae ocupación ESCO, y la plantilla omite la sección vacía. Dos triggers actualizan `updated_at` en `usuarios` y `perfiles`.

De `resultados_consulta` se conserva solo el último ranking de cada perfil. Al calcular uno nuevo, la API borra el anterior. Alcanza para el MVP y para revisar qué se le mostró al usuario.

## Ingesta del catálogo

`Base de datos/job_ingesta_ofertas.py` hace lo siguiente:

1. Lee `emparejamiento-semantico/data/raw/ofertas_consolidadas.csv`.
2. Arma el texto canónico de cada oferta: título, sector, ocupación y competencias, omitiendo secciones vacías.
3. Toma los embeddings ya calculados de `models/cache_embeddings_ofertas.npy` y los identificadores de `models/cache_avisoids.npy`. No vuelve a codificar las 53 233 ofertas.
4. Inserta o actualiza la tabla `ofertas` por lotes de 1 000, con conflicto sobre el `AVISOID`.

Esas dos matrices `.npy` sí están en el repositorio. El caché de embeddings pesa 78 MB. GitHub avisa a partir de 50 MB y acepta el archivo porque está debajo de 100 MB. La ingesta completa se ejecutó el 19 de octubre de 2026. Dentro de Docker, `entrypoint.sh` la dispara solo cuando `ofertas` está vacía.

## Docker

`Dockerizacion/docker-compose.yml` levanta los tres servicios. La API espera a que PostgreSQL pase el healthcheck. El frontend espera a la API.

El `Dockerfile` de la API parte de `python:3.11-slim`, instala las dependencias, copia el código, `schema.sql`, el job de ingesta, la carpeta de modelos y `data/`. `MODELO_ROOT` queda en `/modelo`. La imagen publicada ya contiene ese resultado: el revisor no arma la imagen ni descarga el modelo aparte.

La imagen del frontend es el build de Vite servido por nginx.

## El modelo

El modelo final es `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` con ajuste fino supervisado. La revisión del modelo base, registrada en `models/MODEL_INFO.txt` y en `results/env.txt`, es `e8f8c211226b894fcb81acc59f3b34ba3efd5f42`.

La configuración ganadora es **B2**: `CosineSimilarityLoss`, 2 épocas, lote de 16, tasa de aprendizaje `2e-5`, calentamiento del 10 %, semilla 42, reentrenada sobre los 800 pares de entrenamiento. El criterio de adopción estaba escrito antes de ver la evaluación y se cumplió en los cinco pliegues de validación cruzada. El detalle está en [Resultados](#resultados).

Carpetas y archivos:

| Pieza | Dónde está | En GitHub |
|---|---|---|
| Configuración y tokenizador | `emparejamiento-semantico/models/finetuned_final/` | Sí, salvo el archivo de pesos |
| Pesos `model.safetensors` (449 MB) | La misma carpeta en la máquina de desarrollo, y dentro de la imagen Docker | No. GitHub rechaza archivos de más de 100 MB |
| Copias locales del modelo base (ONNX, OpenVINO, TensorFlow, PyTorch, unos 4.4 GB) | `models/paraphrase-multilingual-MiniLM-L12-v2/` | No. Se vuelven a obtener con la revisión de Hugging Face |

Carga mínima:

```python
from sentence_transformers import SentenceTransformer

model = SentenceTransformer("models/finetuned_final")
model.max_seq_length = 256
perfil = model.encode(
    "Formacion: CONTABILIDAD (9 Ciclo). Experiencia: registro contable en SIAF",
    normalize_embeddings=True,
)
```

Las dos plantillas son obligatorias para obtener el mismo comportamiento que en la evaluación:

- Perfil: `Formacion: …. Experiencia: …`
- Oferta: `TÍTULO. Sector: …. Ocupacion: …. Competencias: …`, omitiendo cualquier sección vacía.

`max_seq_length = 256` cubre cerca del percentil 99. El límite por defecto de 128 tokens cortaba entre el 9 % y el 14 % de los textos, y en las ofertas cortaba las competencias, que van al final. La entrada del transformer solo normaliza espacios. Se conservan mayúsculas, tildes y la estructura de la plantilla. Quitar stopwords o aplicar stemming empeora a este tipo de modelo.

El score ordena. En la evaluación hubo rankings correctos cuyo score más alto rondaba 0.31. Una diferencia de unas centésimas entre dos ofertas vecinas es ruido. Lo informativo es la cabecera del ranking y las brechas grandes. La interfaz debe hablar de afinidad relativa, no de un porcentaje de compatibilidad. Calibrar el score como probabilidad queda fuera del MVP.

`probar_modelo.py` permite consultar el modelo en local contra las 53 233 ofertas, con el caché de embeddings y, si se pide, la comparación con BM25.

## Datos

Fuente: conjuntos abiertos del MTPE en la Plataforma Nacional de Datos Abiertos, licencia Open Data Commons Attribution. El corpus de ofertas tiene 53 233 vacantes de cobertura nacional. 45 317 (85.1 %) traen ocupación ESCO. 7 916 (14.9 %) no la traen.

Cada par une un perfil con una oferta candidata y una etiqueta de compatibilidad 0 o 1. Los perfiles de entrenamiento y de evaluación no se comparten. Compartir algunas vacantes entre particiones es el caso normal de un buscador: la pregunta es el perfil y el documento es la vacante. Veinte vacantes aparecen en ambas particiones. Su efecto se midió en el análisis S1 y no infla el resultado.

El etiquetado aplicó tres reglas, con una justificación escrita por cada uno de los 1 088 pares:

1. Pesa más la experiencia demostrable que la carrera en curso.
2. Una carrera en curso habilita solo en ciclos avanzados, del 7 al 10.
3. La afinidad ocupacional tiene que ser sustancial. Compartir una palabra como «ventas» no alcanza.

Dos expertos en contratación laboral recibieron la misma muestra de pares y ambos declararon válido el etiquetado. Las tres reglas de ese criterio son: prioridad a la experiencia demostrable, formación en curso solo en ciclos avanzados (7 a 10 de 10) y afinidad ocupacional sustancial, sin dar por compatible una coincidencia de términos sueltos.

| Partición | Pares | Perfiles | Compatibles | Perfiles utilizables |
|---|---:|---:|---:|---:|
| Entrenamiento | 800 | 160 | 272 (34.0 %) | 109 |
| Evaluación | 288 | 48 | 48 (16.7 %) | 32 |

Un perfil utilizable es el que tiene al menos una oferta compatible entre sus candidatas. Los 16 perfiles de evaluación sin ningún compatible quedan fuera de las métricas: en una lista sin relevantes no hay un orden correcto que premiar. En los 32 utilizables hay 20 perfiles con un compatible, 8 con dos y 4 con tres. La media es 1.50.

Huellas SHA-256 de los seis CSV en `emparejamiento-semantico/data/raw/`. La lectura es `utf-8-sig` porque los archivos traen BOM. Cada script de experimento vuelve a comprobar estas huellas y aborta si no coinciden.

| Archivo | SHA-256 |
|---|---|
| `ETIQUETADO_FINAL_TRAIN_v2.csv` | `476653352b2227f138fb42c01aa040b1da5e9607e12dd6b4a3107b2ab036fb9d` |
| `ETIQUETADO_FINAL_VALIDATION_v2.csv` | `a0f890eafda0e293c8539f09c02375b2346898f05bf967a25e54c8d3e2a57a2c` |
| `ofertas_consolidadas.csv` | `22e495ffc0562a36f9b27dae0bb3ab81365680c9ef1af3eead5bb8352b333e37` |
| `perfiles_consolidados.csv` | `c95322ca4416389dddc2e59c020f807cf0ea35d869ff28856d5de0b57e5364ee` |
| `JUSTIFICACIONES_FINAL_TRAIN_v2.csv` | `e96c84c755624ec673e70d5708ff3204e84a9af06800cdcca8054dc3dce6b6f8` |
| `JUSTIFICACIONES_FINAL_VALIDATION_v2.csv` | `e55871d062526fa8ef037c5406ecea5211c3be39246fd982dfe02c1ae8cfe1b2` |

Aserciones que el código exige en entrenamiento: 800 filas, 160 perfiles, 5 candidatas por perfil, 272 compatibles, 109 perfiles utilizables. En evaluación: 288 filas, 48 perfiles, 6 candidatas por perfil, 48 compatibles, 32 utilizables, 16 sin relevante. La intersección de perfiles entre particiones es cero. Todo `AVISOID` existe en el consolidado de ofertas y todo postulante existe en el consolidado de perfiles.

El texto del perfil que entra al modelo es el de los archivos de pares, porque es el texto que vio quien etiquetó. Diecisiete perfiles (13 de entrenamiento y 4 de evaluación) tienen una versión más larga en `perfiles_consolidados.csv`. El efecto sobre los utilizables de evaluación se midió en R1 y el agregado se mueve en menos de 0.005. El texto de la oferta se toma de `ofertas_consolidadas.csv` por `AVISOID`. La columna `TIPO_CANDIDATA` es metadato del muestreo y ningún modelo la recibe.

Las etiquetas son construidas. El MTPE no publica qué postulante fue contratado en qué vacante. El alcance es este corpus, en español peruano.

## Diseño experimental

Métricas, valores de K, baseline, preprocesamiento, rejilla y criterio de adopción se fijaron antes de ejecutar. El conjunto de evaluación no se usa para elegir modelo ni hiperparámetros. Cada experimento de evaluación se registra una sola vez.

**Hipótesis.** Si se implementa un modelo de embeddings de oraciones ajustado sobre pares perfil-oferta construidos con datos abiertos del MTPE, es posible generar rankings que capturen la afinidad semántica cuando la coincidencia léxica falla por falta de palabras en común, con un desempeño comparable al de un baseline léxico en las métricas de ranking sobre los perfiles de evaluación.

**Validación (OE4).** Medir NDCG@K, Precision@K y MRR frente a un método de coincidencia léxica, medir el tiempo de respuesta y comprobar que la aplicación web opera el modelo.

Cada perfil utilizable se evalúa ordenando sus 6 candidatas. Por eso K no pasa de 5. Precision@3 tiene un techo de 0.500, porque 20 perfiles solo pueden acertar una de tres posiciones. Las métricas primarias son NDCG@3, MRR y P@1. Las secundarias son NDCG@5 y P@3. El promedio es macro: cada perfil pesa igual. El empate se rompe por score descendente y, si persiste, por `AVISOID` ascendente, para que dos corridas produzcan el mismo orden.

El azar, simulado con 20 000 permutaciones y semilla 42 sobre la estructura real, ya obtiene estos valores. Toda tabla los incluye, porque con listas de 6 un MRR de 0.75 está a medio camino entre el azar y el acierto perfecto.

| Métrica | Azar | Techo |
|---|---:|---:|
| P@1 | 0.250 | 1.000 |
| P@3 | 0.250 | 0.500 |
| NDCG@3 | 0.393 | 1.000 |
| NDCG@5 | 0.544 | 1.000 |
| MRR | 0.489 | 1.000 |

Hay dos preparaciones de texto, a propósito distintas. BM25 pasa a minúsculas, pliega tildes, tokeniza con `[a-z0-9ñ]+`, quita las stopwords en español guardadas en `src/resources/stopwords_es.txt` y aplica el stemmer Snowball. Así «venta», «ventas» y «vendedora» cuentan como la misma familia. El modelo semántico no recibe ese tratamiento.

BM25 es `BM25Okapi` con los parámetros de biblioteca: `k1 = 1.5`, `b = 0.75`, `epsilon = 0.25`, sin ajustarlos. El IDF se calcula sobre las 53 233 ofertas. Calcularlo sobre las 6 candidatas de un perfil dejaría el baseline artificialmente débil. El ranking sí se restringe a esas 6 candidatas.

El ajuste fino usa `GroupKFold` de 5 pliegues agrupados por postulante, sobre los 160 perfiles de entrenamiento. Un perfil no puede estar a la vez en el entrenamiento y en la validación de un pliegue, porque sus cinco pares comparten el mismo texto. La métrica de selección es NDCG@3 macro, con desempate por MRR. El modelo sin ajuste se mide en los mismos pliegues.

| Configuración | Pérdida | Datos | Lote | Épocas |
|---|---|---|---:|---:|
| A1, A2, A3 | MultipleNegativesRankingLoss | Solo pares compatibles del pliegue. Los negativos salen del lote | 32 | 1, 2 y 3 |
| B1, B2, B3 | CosineSimilarityLoss | Todos los pares del pliegue, etiqueta 1.0 o 0.0 | 16 | 1, 2 y 3 |

Tasa de aprendizaje `2e-5` y calentamiento del 10 % en las seis. Son 30 corridas. No se amplió la rejilla: con 160 perfiles, probar muchas combinaciones hace que alguna gane por azar.

**GO** si la mejor configuración tiene NDCG@3 medio estrictamente mayor que el modelo sin ajuste y mejora en al menos 3 de los 5 pliegues. Si no, el modelo final es el que no fue ajustado. Cuando hay GO, esa configuración se reentrena con los 160 perfiles.

La incertidumbre se reporta con un intervalo bootstrap del 95 % (10 000 remuestreos de perfiles, semilla 42) y con un test de permutación pareado bilateral (10 000 permutaciones de signo, convención de Phipson y Smyth, α = 0.05) para NDCG@3, MRR y P@1. Con 32 perfiles la potencia es limitada, y así se declara.

Orden de ejecución, que no se reordena: E0 preparación, E1 BM25, E2 modelo sin ajuste, E3 ajuste fino y decisión, E4 una sola pasada del modelo final, E5 eficiencia. Medir BM25 antes que el modelo semántico evita calibrar el baseline después de ver al rival.

## Resultados

Todo se ejecutó el 20 de julio de 2026. Los números de cada corrida están en `emparejamiento-semantico/results/`: `E3_finetune/cv_results.csv` y `gonogo.json` para la selección, `E4_final/metrics.json` para la evaluación, `E5_eficiencia/efficiency.json` para la latencia y `E4_final/analisis_cualitativo_datos.md` para los casos.

| Experimento | Duración | Resultado |
|---|---:|---|
| E0 Preparación | 0.9 s, después de corregir el bug de verificación de textos | Hashes, aserciones y 8 pruebas del harness en verde |
| E1 BM25 | 2.3 s | Baseline registrado |
| E2 Sin ajuste | 10.4 s | Queda por debajo de BM25 |
| E3 Ajuste fino | 572.6 s, más 25 s del reentrenamiento final | GO para B2 |
| E4 Pasada única | 23.0 s | Tabla final, R1, S1 y análisis de casos |
| E5 Eficiencia | 159.9 s | Latencia compatible con el uso interactivo |

Validación cruzada, NDCG@3 medio. El modelo sin ajuste, en los mismos pliegues, obtiene 0.7463.

| Configuración | NDCG@3 | MRR |
|---|---:|---:|
| B2, CosineSimilarityLoss, 2 épocas | **0.8705** | **0.9032** |
| B1, 1 época | 0.8634 | 0.8801 |
| B3, 3 épocas | 0.8563 | 0.8901 |
| A3, MNRL, 3 épocas | 0.8398 | 0.8816 |
| A2, MNRL, 2 épocas | 0.8365 | 0.8857 |
| A1, MNRL, 1 época | 0.8131 | 0.8680 |

B2 mejora al modelo sin ajuste en los cinco pliegues. La decisión es GO. La familia B usa los 528 pares no compatibles. La familia A solo ve compatibles y fabrica negativos dentro del lote. Cuando dos compatibles del mismo perfil caen en el mismo lote, ese negativo es en realidad un compatible. Con tan pocos datos, la tercera época ya empeora: el modelo empieza a memorizar pares. La media de validación cruzada de B2 (0.8705) anticipó el NDCG@3 de evaluación (0.8803).

Evaluación final. Macro sobre 32 perfiles. Entre corchetes, el intervalo bootstrap del 95 %.

| Método | P@1 | P@3 | NDCG@3 | NDCG@5 | MRR |
|---|---:|---:|---:|---:|---:|
| Aleatorio | 0.250 | 0.250 | 0.393 | 0.544 | 0.489 |
| BM25 | 0.9062 [0.781, 1.000] | 0.4583 [0.396, 0.531] | 0.9244 [0.863, 0.975] | 0.9527 [0.907, 0.989] | 0.9479 [0.885, 1.000] |
| Sin ajuste | 0.5938 [0.438, 0.781] | 0.4062 [0.333, 0.479] | 0.7310 [0.618, 0.838] | 0.7899 [0.695, 0.877] | 0.7536 [0.644, 0.859] |
| **Ajustado B2** | **0.7812 [0.625, 0.906]** | **0.4583 [0.396, 0.531]** | **0.8803 [0.813, 0.943]** | **0.9062 [0.851, 0.957]** | **0.8854 [0.807, 0.953]** |

Diferencia pareada del método semántico menos BM25:

| Contraste | Métrica | Δ | IC 95 % | p |
|---|---|---:|---|---:|
| Sin ajuste − BM25 | NDCG@3 | −0.1934 | [−0.311, −0.081] | 0.0018 |
| Sin ajuste − BM25 | MRR | −0.1943 | [−0.305, −0.088] | 0.0014 |
| Sin ajuste − BM25 | P@1 | −0.3125 | [−0.500, −0.125] | 0.0058 |
| Ajustado − BM25 | NDCG@3 | −0.0441 | [−0.121, +0.035] | 0.2722 |
| Ajustado − BM25 | MRR | −0.0625 | [−0.156, +0.031] | 0.2771 |
| Ajustado − BM25 | P@1 | −0.1250 | [−0.281, +0.031] | 0.2847 |

Lectura, alineada con la hipótesis del trabajo. El modelo sin ajuste queda por debajo de BM25 en las tres métricas primarias: esa diferencia se distingue de cero. El ajuste fino recupera 0.1493 de NDCG@3 y 0.1318 de MRR frente a esa versión sin ajuste. El modelo final, que es el ajustado, no muestra frente a BM25 una diferencia que el test distinga de cero. Con 32 perfiles el intervalo de NDCG@3 va de una desventaja de 0.12 a una ventaja de 0.03, así que el resultado se informa como desempeño comparable al baseline léxico, que es lo que la hipótesis pedía, y no como una prueba de que ambos métodos sean idénticos. Donde no hay palabras en común, el modelo ajustado sí ordena la oferta compatible por encima del método léxico. El tiempo de una consulta completa es 18.7 ms de mediana en la GPU de desarrollo y 72.2 ms en CPU.

Robustez R1. Tres perfiles utilizables de evaluación tienen el texto truncado respecto del consolidado. Al usar el texto completo, NDCG@3 pasa de 0.8803 a 0.8833. El cambio agregado queda en 0.005 o menos en todas las métricas. Los cambios de cada perfil se compensan.

Sensibilidad S1. Doce de los 32 perfiles tienen entre sus candidatas alguna de las 20 vacantes compartidas. En los otros 20, NDCG@3 es 0.8872, por encima del conjunto completo. La fuga de documentos no infla el resultado.

El 62 % de las candidatas no relevantes tiene score BM25 igual a cero. El instrumento, con distractores en su mayoría aleatorios, favorece al método léxico. Al separar el origen de la candidata compatible, los 29 aciertos de BM25 en el primer puesto provienen de las candidatas plausibles (29 de 29). De las 19 compatibles de origen aleatorio, BM25 no coloca ninguna en el primer puesto. El modelo ajustado coloca 21 de 29 plausibles y 4 de 19 aleatorias. Perfil a perfil, en NDCG@3 el modelo ajustado gana en 3, empata en 21 y pierde en 8.

Dónde aporta cada método, con los casos desarrollados en `results/E4_final/analisis_cualitativo_datos.md`:

- El modelo reconoce sinonimia ocupacional sin palabras en común. En el perfil de secretariado y apoyo a un bróker de seguros, BM25 asigna 0 a la vacante compatible de asistente administrativo y la deja tercera por el desempate. El modelo la pone primera.
- BM25 cae en falsos amigos: comparte vocabulario comercial con una vacante de capacitación y la pone primera, aunque el perfil es de promotor de ventas. El modelo ajustado corrige dos de los tres fallos de este tipo.
- BM25 acierta cuando hay una frase rara y exacta («personas con discapacidad», nombres de cultivos, «asistente de almacén»).
- Parte de la etiqueta viene de la regla de formación avanzada, que ninguno de los dos métodos puede leer en el texto. Si la vacante no se parece al perfil, el embedding no tiene cómo aplicar esa regla.

Eficiencia, con embeddings ya calculados. Cincuenta mediciones después de cinco de calentamiento. Consulta de prueba tomada del entrenamiento, para no volver a tocar la evaluación. Hardware: Windows 11, Intel Alder Lake (12 núcleos físicos), 63.8 GB de RAM, NVIDIA GeForce RTX 4060 de 8 GB.

| Paso | GPU, mediana / p95 | CPU, mediana / p95 |
|---|---|---|
| Codificar un perfil | 18.2 / 19.2 ms | 18.0 / 21.7 ms |
| Similitud contra 53 233 vectores y top 10 | 0.47 / 0.53 ms | 2.29 / 2.64 ms |
| Extremo a extremo | **18.7 / 20.3 ms** | **72.2 / 86.2 ms** |
| BM25 sobre el corpus completo, referencia | — | 343 / 365 ms |

El precálculo de las 53 233 ofertas tardó 121.2 segundos en GPU. La imagen de producción no necesita GPU: 72 ms en CPU entra en un uso interactivo. En el contenedor, el modelo se carga una vez al arrancar.

La decisión de adoptar el ajuste fino está en `results/E3_finetune/gonogo.json`. E4 deja el marcador `results/E4_final/E4_EJECUTADO.marker`, que impide una segunda pasada salvo un bug documentado con re-ejecución completa.

## Código del experimento

```text
emparejamiento-semantico/
├── config.yaml
├── requirements.txt
├── src/data.py            carga, aserciones y textos canónicos
├── src/preprocess.py      tubería léxica y tubería semántica
├── src/metrics.py         P@K, NDCG@K, MRR y desempate
├── src/bm25_baseline.py
├── src/semantic_model.py
├── src/finetune.py        pliegues, rejilla y GO
├── src/evaluate.py        rankings, bootstrap, permutación, R1 y S1
├── src/efficiency.py
├── scripts/e0_prep.py … scripts/e5_efficiency.py
└── tests/test_metrics.py
```

Cada script abre comprobando las huellas y las aserciones. Si fallan, se detiene. No corrige datos ni relaja una aserción. Las salidas de cada experimento son `metrics.json`, `per_profile.csv`, una copia de `config.yaml`, el log y `run_meta.json`, bajo `results/E0_preparacion` … `results/E5_eficiencia`.

El harness se prueba antes de medir cualquier método. Tres rankings calculados a mano, con tolerancia de 0.0005, fijan el significado de NDCG. El caso A, relevancia `[0, 1, 0, 0, 1, 0]`, tiene NDCG@3 = 0.3869. Un perfil sin relevantes debe lanzar una excepción, no devolver cero en silencio. `pytest` sobre `tests/test_metrics.py` pasa los 8 casos.

Semilla 42 en `PYTHONHASHSEED`, `random`, NumPy y PyTorch, con cuDNN determinista. El entrenamiento en GPU puede conservar una diferencia residual. La evaluación, las métricas, el bootstrap y las permutaciones quedan fijos. El entorno de la corrida está en `results/env.txt`: Python 3.12.1, torch 2.11.0+cu128, sentence-transformers 5.6.0, rank-bm25 0.2.2.

Para repetir la fase experimental hace falta el entorno de `emparejamiento-semantico/requirements.txt`, el modelo base en la revisión citada y una GPU si se quiere la misma duración. E3 tardó unos 9.5 minutos en la RTX 4060. El bug B1, corregido antes de evaluar métodos, estaba en la verificación de `TEXTO_OFERTA`: el patrón exigía las cuatro secciones, y el consolidado omite la sección cuando el campo viene vacío.

Antes de ejecutar se fijaron estas lecturas: las métricas usan 32 perfiles utilizables, no 33; el p-valor suma uno en el numerador y en el denominador para no poder valer cero; «mejora en un pliegue» se lee como mejora estricta; los pesos binarios no se versionan en git, y la trazabilidad del modelo base es el hash de revisión.

## Preguntas que el diseño ya responde

**¿Por qué el aporte es el modelo y no la página?** La aplicación usa piezas habituales. El objetivo del trabajo es el modelo: representar perfiles y ofertas del MTPE en un espacio común y ordenarlas por afinidad, también cuando no comparten palabras.

**¿Por qué BM25 sale tan alto?** El baseline se construyó para competir: stemming, stopwords y un IDF calculado sobre todo el corpus. Además, el 62 % de los distractores no comparte ninguna palabra con el perfil, así que BM25 los separa con un score de cero. En un buscador real, el usuario compite contra miles de vacantes del mismo oficio, que es el régimen donde la sinonimia importa.

**¿El ajuste fino se decidió después de ver la evaluación?** No. La evaluación no entra en E3. La regla exigía superar la media del modelo sin ajuste y mejorar en al menos tres pliegues. B2 mejoró en los cinco. Recién entonces se reentrenó y se midió una sola vez en E4.

**¿Se puede decir que el modelo empató con BM25?** El test no distingue la diferencia de cero, y tampoco demuestra que la diferencia sea cero. Por eso el resultado se informa como desempeño comparable al baseline léxico, que es la hipótesis del trabajo, y no como identidad entre los dos métodos.

**¿Sirve en una aplicación real, sin GPU?** Sí para la latencia medida: 72 ms de mediana en CPU para codificar un perfil y compararlo con las 53 233 ofertas ya vectorizadas. El contenedor publicado no pide GPU.
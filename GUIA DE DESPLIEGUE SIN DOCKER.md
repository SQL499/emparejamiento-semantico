# Guía para levantar la solución sin Docker

Esta guía deja corriendo las tres partes del sistema en la misma máquina: PostgreSQL, la API y el frontend. Al terminar se abre http://localhost:5173, se registra un postulante y se obtiene un ranking de ofertas.

No hace falta GPU. El modelo corre en CPU.

## Qué hay que tener instalado

| Programa | Versión | Para qué |
|---|---|---|
| Git | cualquiera reciente | Clonar el repositorio |
| Python | 3.10 o superior | API e ingesta del catálogo |
| Node.js | 18 o superior | Frontend |
| PostgreSQL | 15 o superior. El proyecto usa la 17 | Guardar usuarios, perfiles y las 53 233 ofertas |

Durante la instalación de PostgreSQL anota la contraseña del usuario `postgres`. Más adelante esa contraseña se escribe en una variable. Si puedes elegirla, usa `postgres`: es el valor que el proyecto trae por defecto.

Comprueba las tres instalaciones en PowerShell:

```powershell
python --version
node --version
psql --version
```

Si `psql` no se reconoce, PostgreSQL está instalado pero su carpeta `bin` no está en el PATH. Se puede seguir con pgAdmin, como se indica en el paso 3.

## 1. Clonar el repositorio

```powershell
git clone https://github.com/SQL499/emparejamiento-semantico.git
cd emparejamiento-semantico
```

Todas las órdenes siguientes se ejecutan dentro de esta carpeta, salvo que el paso diga lo contrario.

El clon trae el código, los CSV y los embeddings ya calculados de las ofertas. No trae el archivo de pesos del modelo (`model.safetensors`, 449 MB). Ese archivo se descarga en el paso 4.

## 2. Decirle al proyecto dónde está todo

La API y el job de ingesta leen la carpeta del modelo desde la variable `MODELO_ROOT`. Si esa variable no existe, buscan una ruta de la máquina donde se desarrolló el proyecto y no encuentran los archivos.

En la misma ventana de PowerShell:

```powershell
$env:MODELO_ROOT = (Resolve-Path ".\emparejamiento-semantico").Path
$env:DB_HOST = "localhost"
$env:DB_PORT = "5432"
$env:DB_NAME = "emparejamiento_semantico"
$env:DB_USER = "postgres"
$env:DB_PASSWORD = "postgres"
```

Si la contraseña de PostgreSQL no es `postgres`, escribe la tuya en `DB_PASSWORD`.

Estas variables viven solo en esa ventana. Si la cierras, hay que volver a escribirlas antes de la ingesta y antes de arrancar la API. Para comprobarlo:

```powershell
echo $env:MODELO_ROOT
```

Tiene que imprimir la ruta completa de la carpeta `emparejamiento-semantico` que acabas de clonar.

## 3. Crear la base de datos

Abre el servicio de PostgreSQL. En Windows suele arrancar solo con el sistema. Si no, ábrelo desde «Servicios» con el nombre `postgresql-x64-17` (el número cambia con la versión).

Crea la base y aplica el esquema:

```powershell
psql -U postgres -c "CREATE DATABASE emparejamiento_semantico ENCODING 'UTF8';"
psql -U postgres -d emparejamiento_semantico -f "Base de datos\schema.sql"
```

`psql` pide la contraseña del paso 2. El esquema crea cuatro tablas: `usuarios`, `perfiles`, `ofertas` y `resultados_consulta`. En este momento `ofertas` está vacía. Llenarla es el paso 5.

Si `psql` no se reconoce, abre pgAdmin:

1. Conéctate al servidor local con el usuario `postgres`.
2. Clic derecho en Databases → Create → Database. Nombre: `emparejamiento_semantico`.
3. Abre Query Tool sobre esa base.
4. Abre el archivo `Base de datos\schema.sql`, pega su contenido y ejecútalo.

Si la base ya existía de un intento anterior, el primer comando avisa `already exists`. Se puede ignorar y ejecutar solo el segundo.

## 4. Descargar el modelo entrenado

El clon ya tiene la configuración y el tokenizador en `emparejamiento-semantico\models\finetuned_final\`. Falta el archivo de pesos.

```powershell
py -m pip install -U huggingface_hub
hf download SQL499/emparejamiento-finetuned --local-dir "emparejamiento-semantico\models\finetuned_final"
```

Al terminar, esa carpeta debe contener `model.safetensors`. Sin ese archivo la API arranca, pero `GET /health` responde que el modelo no está cargado y el ranking no se puede calcular.

La descarga es pública. No hace falta token de Hugging Face.

## 5. Instalar las librerías de Python y cargar las ofertas

Crea un entorno virtual en la raíz del clon e instala lo que pide la API. La primera instalación descarga PyTorch y puede tardar varios minutos.

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r API\requirements.txt
```

Si PowerShell bloquea `Activate.ps1`, ejecuta esto una vez y vuelve a intentar la activación:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

Con el entorno activado (el prompt muestra `(.venv)`) y con las variables del paso 2 todavía definidas, carga el catálogo:

```powershell
python "Base de datos\job_ingesta_ofertas.py"
```

El job lee `ofertas_consolidadas.csv` y los embeddings de `models\cache_embeddings_ofertas.npy`. No vuelve a calcular los 53 233 vectores. Inserta de mil en mil e imprime el avance. El final correcto es:

```text
Ingesta terminada. Total en tabla ofertas: 53,233
Listo.
```

Si dice que no encuentra el CSV o el `.npy`, `MODELO_ROOT` no apunta a la carpeta `emparejamiento-semantico` del clon. Repite el paso 2 en esa misma ventana y vuelve a lanzar el job.

## 6. Levantar la API

Sigue en la misma ventana, con `(.venv)` activo y las variables definidas:

```powershell
cd API
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

La primera vez tarda un poco: carga el modelo y lee los 53 233 embeddings desde PostgreSQL. Deja esta ventana abierta. Cuando imprima que Uvicorn está en el puerto 8000, abre en el navegador:

http://127.0.0.1:8000/health

La respuesta correcta se parece a esto:

```json
{
  "status": "ok",
  "modelo_cargado": true,
  "embeddings_cargados": true,
  "num_ofertas": 53233
}
```

Si `status` es `parcial`:

- `modelo_cargado` en false: falta `model.safetensors` o `MODELO_ROOT` apunta a otra carpeta. Revisa el paso 4, define otra vez la variable y reinicia Uvicorn.
- `embeddings_cargados` en false o `num_ofertas` en 0: la ingesta no terminó o la API está mirando otra base. Revisa `DB_PASSWORD`, `DB_NAME` y el paso 5.

La documentación de los endpoints queda en http://127.0.0.1:8000/docs.

## 7. Levantar el frontend

Abre una segunda ventana de PowerShell. La de la API se queda como está.

```powershell
cd RUTA\DEL\CLON\Frontend
npm install
npm run dev
```

Sustituye `RUTA\DEL\CLON` por la carpeta donde hiciste el `git clone`. `npm install` solo hace falta la primera vez.

Cuando Vite indique que está listo, abre:

http://localhost:5173

El frontend llama a la API por `/api`. Vite reenvía esas rutas a http://127.0.0.1:8000. Por eso las dos ventanas tienen que seguir abiertas: una con Uvicorn y otra con Vite.

## 8. Probar el recorrido

1. Entra en **Registrarse**. El correo debe tener formato de correo y la contraseña al menos 6 caracteres.
2. Abre **Perfil**. Escribe la formación y la experiencia en campos separados. Por ejemplo:
   - Formación: `CIENCIAS DE LA COMPUTACION (9 Ciclo)`
   - Experiencia: `Analisis de datos, desarrollo de dashboards en power BI, ciencia de datos, administracion de bases de datos`
3. Guarda. El tablero muestra el texto que recibirá el modelo, con la forma `Formacion: …. Experiencia: …`.
4. Abre **Ranking** y pide el resultado. Aparece una lista ordenada de ofertas con un puntaje de afinidad.
5. Abre **Resultados**. Muestra el mismo ranking guardado, sin volver a calcularlo.

El puntaje ordena las ofertas. No es una probabilidad de contratación.

## 9. Cómo apagarlo

En la ventana del frontend, `Ctrl+C`. En la ventana de la API, `Ctrl+C`. PostgreSQL puede seguir encendido: es un servicio del sistema y no estorba.

La próxima vez no hay que repetir la ingesta ni `npm install`. Sí hay que volver a definir las variables del paso 2, activar `.venv` y lanzar Uvicorn y Vite.

## Si algo falla

| Qué se ve | Qué revisar |
|---|---|
| `No se encontró el archivo` del CSV o del `.npy` | `MODELO_ROOT` en esa misma ventana. Tiene que terminar en `emparejamiento-semantico` |
| `connection refused` o `password authentication failed` | Que el servicio de PostgreSQL esté encendido, y que `DB_PASSWORD` sea la contraseña real |
| `/health` con `modelo_cargado: false` | Que exista `emparejamiento-semantico\models\finetuned_final\model.safetensors` |
| `/health` con `num_ofertas: 0` | Volver a ejecutar `job_ingesta_ofertas.py` con las variables definidas |
| La página abre pero el registro falla | Que la ventana de Uvicorn siga en el puerto 8000 |
| El navegador no entra a `localhost:5173` | Que `npm run dev` siga corriendo en la otra ventana |

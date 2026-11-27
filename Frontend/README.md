# Frontend — Emparejamiento Semántico

Aplicación React (Vite) que consume la API del backend.

## Requisitos

- Node.js 18+
- API FastAPI corriendo en `http://127.0.0.1:8000`

## Instalación y ejecución

```bash
cd Frontend
npm install
npm run dev
```

Abre http://localhost:5173

## Pantallas

- `/login` — Inicio de sesión
- `/register` — Registro
- `/` — Dashboard (muestra el texto canónico del perfil)
- `/perfil` — Edición de perfil con chips/tags
- `/ranking` — Ranking de ofertas (llama a `/match`)
- `/resultados` — Último ranking guardado
- `/acerca` — Explicación de la herramienta y de ESCO

El proxy de Vite redirige `/api/*` al backend en el puerto 8000.

# Voice Command API at 4Geeks Academy

<!-- hide -->

By [@ehiber](https://github.com/ehiber) and [other contributors](https://github.com/4GeeksAcademy/voice-command-api/graphs/contributors) at [4Geeks Academy](https://4geeksacademy.com/)

[![build by developers](https://img.shields.io/badge/build_by-Developers-blue)](https://4geeks.com)
[![4Geeks Academy](https://img.shields.io/twitter/follow/4geeksacademy?style=social&logo=x)](https://x.com/4geeksacademy)

_These instructions are also available in [Spanish](./README.es.md)._

**Project background**: This submission follows the [4Geeks Academy coding project](https://4geeks.com/lesson/how-to-start-a-project) template.

> This project template is built and maintained in collaboration with contributors. For template issues, please contribute and/or report them.

<!-- endhide -->

---

## 🎯 Academic submission

This is the completed student implementation of the **Voice Command API** academic project, based on the starter template maintained by 4Geeks Academy.

The frontend provided by the academy records up to **20 seconds** of audio in the browser, sends that audio to the backend, and shows:

- the transcription returned by the API
- the final task response returned by the API

The backend implementation, documentation, and automated tests are complete. Real Groq integration could not be verified because of the externally reported access restriction described below.

## Project status and technologies

This repository contains a FastAPI/Pydantic backend, a provided TypeScript/Vite frontend, an in-memory task store, and configured Groq integrations for instruction routing and audio transcription. No database or file persistence is used for tasks. The defaults are `llama-3.1-8b-instant` for routing and `whisper-large-v3-turbo` for speech-to-text; provider execution is not verified due to the access limitation below. Both model names can be configured through environment variables.

**Implementation is complete and ready for academic submission; live Groq integration could not be verified because of geographic access restrictions.**

## Estado de entrega y limitación de acceso a Groq

### Contexto

El estudiante confirmó que Groq restringe la disponibilidad desde su país de residencia, lo que le impide utilizar el servicio y acceder a Groq Console. Durante las pruebas reales de integración, las solicitudes al catálogo de modelos y de interpretación devolvieron **HTTP 403 Forbidden**. La respuesta observada no incluyó un código estructurado que identificara la política exacta del proveedor. Por tanto, la restricción geográfica comunicada por el estudiante debe distinguirse del 403 observado: este último, por sí solo, no determina la causa precisa.

### Funcionalidades implementadas

- API FastAPI con los cinco endpoints CRUD (`GET`, `POST`, `PUT`, `PATCH`, `DELETE` en `/tasks`).
- Almacenamiento de tareas exclusivamente en memoria.
- `POST /instruction` integrado con el SDK Groq, system prompt y validación estricta del enrutamiento.
- `POST /transcribe` para audio y texto manual.
- Ejecución de operaciones permitidas mediante un despachador interno con allowlist.
- Frontend Vite proporcionado por la academia; su código no fue modificado.
- Configuración mediante variables de entorno.
- Protección de `GROQ_API_KEY` con `SecretStr` y exclusión de `.env` mediante `.gitignore`.

### Evidencias verificadas localmente

- 48/48 pruebas automatizadas aprobadas; las llamadas al proveedor se simulan mediante mocks.
- Validación local del CRUD.
- Respuestas HTTP y rutas de OpenAPI comprobadas.
- CORS comprobado para origen permitido y no permitido.
- Compilación de producción del frontend completada correctamente.
- Validación mediante mocks y manejo controlado de errores del proveedor.

### Limitación externa

No pudo verificarse con el servicio real la interpretación de instrucciones mediante Groq, la transcripción de audio con Whisper, la ejecución completa de instrucciones naturales desde la interfaz ni el flujo de voz con micrófono real. Las pruebas simuladas no son pruebas reales del proveedor. Tampoco fue posible producir el video o GIF de voz real solicitado por la plantilla; no se presenta ninguna demostración simulada. Las evidencias alternativas anteriores son complementarias y no sustituyen automáticamente un requisito obligatorio; la aceptación de esta excepción corresponde a 4Geeks Academy.

### Reproducción futura

En un entorno donde Groq esté autorizado:

1. Configurar una clave API válida en `.env`; no publicarla.
2. Verificar qué modelos puede usar la cuenta.
3. Iniciar el backend usando el comando a continuación.
4. Iniciar el frontend usando el comando a continuación.
5. Verificar el flujo de texto y, con permiso de micrófono, el flujo de voz.

No es necesario modificar la lógica CRUD para estas verificaciones.

### Nota académica

> El proyecto se entrega con la implementación del backend, documentación y pruebas automatizadas completadas. La validación real de los servicios de Groq y la demostración de voz a acción no pudieron realizarse debido a restricciones geográficas de acceso al proveedor desde el país de residencia del estudiante. Se adjuntan las evidencias técnicas disponibles y se solicita considerar esta limitación externa durante la evaluación.

---

## How the project works

The frontend uses a single public entry point:

- `POST /transcribe`

The frontend does **not** resolve intents with the Web Speech API. It only captures audio (up to 20 seconds), sends the file to `POST /transcribe`, and shows the backend transcription to make debugging easier.

The implemented endpoint is designed to:

1. receive recorded audio from the frontend
2. transcribe it to text
3. reuse the same routing logic as `POST /instruction`
4. execute the corresponding task action in memory
5. return the transcription, the instruction payload, and the final result

The implemented backend also exposes:

- `POST /instruction`
- `GET /tasks`
- `POST /tasks`
- `PUT /tasks/{task_id}`
- `PATCH /tasks/{task_id}`
- `DELETE /tasks/{task_id}`

Important:

- Use **in-memory storage only**. No database and no files.
- The frontend was provided by the academy and remains unchanged.
- `POST /instruction` is implemented to interpret natural-language text and return a validated route without executing it; live provider behavior is not verified.
- `POST /transcribe` is implemented to accept audio or manual text, transcribe audio when provided, reuse the same Groq routing service, and execute only a validated task operation against the shared in-memory CRUD store. The real Groq flow is not verified.

---

## Repository structure

```text
voice-command-api/
|-- .devcontainer/           # Codespaces setup
|-- frontend/                # Academy-provided frontend
|   |-- public/
|   `-- src/
|-- src/
|   `-- app/
|       |-- api/routes/      # /transcribe, /instruction, /tasks
|       |-- core/            # Settings and config
|       |-- schemas/         # Request and response contracts
|       |-- services/        # Provider and dispatch services
|       `-- utils/
|-- pyproject.toml
|-- README.md
`-- README.es.md
```

---

## 🌱 How to start the project

You can open this project in [GitHub Codespaces](https://codespaces.new/4GeeksAcademy/voice-command-api) or clone it locally.

If you use Codespaces, the repository already includes a `.devcontainer` prepared for Python, Node, FastAPI, and Vite.

### Option A: GitHub Codespaces

1. Open the repository in Codespaces.
2. Wait for the dev container to finish installing dependencies.
3. Create `.env` from `.env.example`.
4. Create `frontend/.env` from `frontend/.env.example`.
5. Run the backend and frontend from the terminal tabs.

### Option B: Local setup

```bash
git clone https://github.com/joaquin4446/voice-command-api.git
cd voice-command-api
```

### Backend setup

In an environment where Groq is authorized, create a local `.env` file from `.env.example` and set a permitted Groq API key. Do not commit `.env`, paste its contents into chat, or put the key in frontend variables. `.env` is ignored by Git and the application stores the key as a Pydantic `SecretStr`.

PowerShell example (from the repository root):

```powershell
uv sync
Copy-Item .env.example .env  # only if .env does not already exist
# Edit .env locally; never publish the key.
uv run uvicorn src.main:app --reload --host 127.0.0.1 --port 8000
```

The API documentation is at `http://127.0.0.1:8000/docs`.

If the project virtual environment and dependencies already exist, run Uvicorn with that environment's Python. The automated tests can be run from the repository root with:

```bash
uv run python -m unittest discover -s tests -q
uv run python -m compileall -q src tests
```

### Frontend setup

Create ignored `frontend/.env` from the tracked `frontend/.env.example`; its default `VITE_API_BASE_URL` is `http://127.0.0.1:8000`. Keep the browser origin consistent with the backend `ALLOWED_ORIGINS` setting.

Run the frontend:

```bash
cd frontend
npm install
npm run dev
```

The default Vite address is `http://localhost:5173`; for local microphone testing, use a supported browser and grant microphone permission. Vite's localhost origin is allowed by the default CORS configuration. If using another host or port, add that exact origin to `ALLOWED_ORIGINS` in the backend `.env` and restart the API.

---

## 💻 Implemented requirements

- [x] A module-level `tasks` list with `id`, `title`, and `done` is implemented with unique incremental IDs.
- [x] `GET /tasks`, `POST /tasks`, `PUT /tasks/{task_id}`, `PATCH /tasks/{task_id}`, and `DELETE /tasks/{task_id}` are implemented using in-memory state.
- [x] `POST /instruction` receives `{ "transcription": "..." }`, requests Groq routing, and returns **only** validated routing JSON (no task execution). The real provider response is not verified; this is an illustrative API-contract example:

```json
{
  "endpoint": "/tasks",
  "method": "POST",
  "params": { "title": "Buy groceries" }
}
```

- [x] `POST /transcribe` accepts audio and manual text, reuses the instruction interpretation service, executes only an allowlisted action, and returns `transcription`, `instruction`, and `result`. Live Groq execution is not verified.
- [x] Intent routing is not hardcoded with manual rules such as `if "add" in text`; routing is requested from the model and validated before dispatch.

The task list exists only in process memory and resets when the backend restarts. The implementation is configured for audio transcription with `GROQ_TRANSCRIPTION_MODEL` (default `whisper-large-v3-turbo`) and instruction routing with `GROQ_MODEL` (default `llama-3.1-8b-instant`, JSON Object Mode); live behavior was not verified. In an authorized environment, configure `GROQ_API_KEY` in a local `.env` file (never commit it). `REQUEST_TIMEOUT_SECONDS` controls provider timeouts and `ALLOWED_ORIGINS` configures CORS. No real API key or network access is required to run tests: provider SDK calls are mocked.

## API endpoints

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/tasks` | List tasks. |
| POST | `/tasks` | Create `{ "title": "...", "done": false }`; returns 201. |
| PUT | `/tasks/{task_id}` | Replace a task with `title` and `done`. |
| PATCH | `/tasks/{task_id}` | Change a non-empty `title`, `done`, or both. |
| DELETE | `/tasks/{task_id}` | Delete a task and return a JSON confirmation. |
| POST | `/instruction` | Ask Groq for a strictly validated route; does not execute it. |
| POST | `/transcribe` | Transcribe audio or accept manual text, route it, execute an allowlisted task action, and return the transcription, instruction, and result. |

Example CRUD requests (API contract):

```http
POST /tasks
Content-Type: application/json

{"title":"Comprar leche"}
```

```http
PATCH /tasks/1
Content-Type: application/json

{"done":true}
```

`POST /instruction` takes `{"transcription":"Agrega comprar leche a mi lista"}`. Its response contract has exactly `endpoint`, `method`, and `params`; the examples below are illustrative and were not captured from a real Groq request. `/transcribe` accepts that same JSON transcription, or multipart form data containing `file` and optional `language`. Its designed response contract is `{"transcription":"...","instruction":{"endpoint":"...","method":"...","params":{}},"result":...}`; live provider execution is not verified.

The routing system prompt instructs Groq to return JSON only. The backend validates the JSON structure, allowed path/method combinations, IDs, and operation-specific parameters before dispatch. It does not classify intent using keyword matching. Unsupported routes, malformed model output, ambiguous intent, and provider failures are rejected without executing a task mutation.

## Local verification and API contract

The recorded local validation includes 48/48 automated backend tests, CRUD smoke tests, HTTP/OpenAPI checks, CORS checks, and a successful frontend production build. Groq calls in automated tests are mocked. No successful live Groq interpretation, Whisper transcription, complete natural-language UI flow, or real microphone flow is claimed. The real-service checks previously returned HTTP 403, as described in the delivery note above.

Run the automated suite from the repository root with `python -m unittest discover -s tests -q` (or `uv run python -m unittest discover -s tests -q` when using `uv`). Run `python -m compileall -q src tests` to check Python compilation. For frontend production compilation, run `npm run build` from `frontend/`.

```http
POST /instruction
Content-Type: application/json

{"transcription": "Añade comprar leche a mi lista"}
```

Example contract response (illustrative; not a captured response from a real Groq call):

```json
{"endpoint": "/tasks", "method": "POST", "params": {"title": "Comprar leche"}}
```

`POST /instruction` only interprets and validates routing; it does not run the task operation. `POST /transcribe` supports both frontend payload forms:

Example manual-text request (API contract):

```http
POST /transcribe
Content-Type: application/json

{"transcription": "Agrega comprar leche a mi lista"}
```

or `multipart/form-data` with `file` (audio) and optional `language` (for example `es`). The frontend records up to 20 seconds and currently selects WebM/Opus, MP4, or Ogg/Opus where supported by the browser. The API accepts compatible Groq audio formats up to 25 MiB.

Both request forms are designed to return the same `{ "transcription": "...", "instruction": {...}, "result": ... }` contract. Audio is transcribed first; manual text skips speech-to-text. Both then use the Groq instruction service and internal allowlisted task dispatcher. This dispatcher reuses the same CRUD handlers and in-memory list as `/tasks`. The examples in this document describe API contracts; they are not evidence of a successful real provider response.

Automated tests validate the contract, mocked Groq integration, and operation dispatch without making real provider calls. The requested real-provider voice video/GIF could not be produced because of the reported geographic access restriction. Alternative local evidence is documented above; 4Geeks Academy determines whether it can be accepted in place of any required demonstration.

⚠️ **IMPORTANT:** The frontend does not resolve intents with Web Speech API. It only captures audio (up to 20 seconds), sends it to `POST /transcribe`, and shows backend transcription to debug STT vs. routing issues. Manual fallback sends JSON to that same endpoint and skips audio transcription.

Illustrative response contract (not a real Groq result):

```json
{
  "transcription": "add buy groceries to my list",
  "instruction": {
    "endpoint": "/tasks",
    "method": "POST",
    "params": {
      "title": "Buy groceries"
    }
  },
  "result": {
    "id": 1,
    "title": "Buy groceries",
    "done": false
  }
}
```

---

## Debugging tip

If the transcription shown in the frontend is already wrong, the problem is in the audio capture or speech-to-text step.

If the transcription is correct but the action is wrong, the problem is in `/instruction`.

---

## ✅ Implemented and locally verified

- [x] `POST /transcribe` accepts audio or manual text, reuses `/instruction` routing logic, and dispatches allowlisted operations; live Groq execution is not verified.
- [x] `POST /instruction` validates routing JSON without executing task operations.
- [x] All five CRUD endpoints operate on in-memory state and are covered by automated tests.
- [x] The frontend contract displays backend transcription; the real-provider end-to-end voice flow is not verified.

---

## 📦 Submission evidence

Submission repository: [github.com/joaquin4446/voice-command-api](https://github.com/joaquin4446/voice-command-api).

The template requests a video or GIF of recording, transcription, and task execution. A real demonstration could not be produced because of the reported geographic access restriction to Groq; no recording has been fabricated or simulated. Complementary evidence includes automated test results, local CRUD, OpenAPI documentation, frontend build, and error-validation tests. This evidence does not automatically replace any mandatory evaluation requirement; 4Geeks Academy determines whether the exception is acceptable.

---

This and many other projects are built by students as part of the [Coding Bootcamps](https://4geeksacademy.com/) at 4Geeks Academy. Learn more about the [Full-Stack Software Developer](https://4geeksacademy.com/en/career-programs/full-stack), [Data Science & Machine Learning](https://4geeksacademy.com/en/career-programs/data-science-ml), [Cybersecurity](https://4geeksacademy.com/en/career-programs/cybersecurity), and [AI Engineering](https://4geeksacademy.com/en/career-programs/ai-engineering) programs.

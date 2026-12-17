# Voice Command API at 4Geeks Academy

<!-- hide -->

By [@ehiber](https://github.com/ehiber) and [other contributors](https://github.com/4GeeksAcademy/voice-command-api/graphs/contributors) at [4Geeks Academy](https://4geeksacademy.com/)

[![build by developers](https://img.shields.io/badge/build_by-Developers-blue)](https://4geeks.com)
[![4Geeks Academy](https://img.shields.io/twitter/follow/4geeksacademy?style=social&logo=x)](https://x.com/4geeksacademy)

_Estas instrucciones tambien estan disponibles en [espanol](./README.es.md)._

**Before you start**: Read the [how to start a coding project](https://4geeks.com/lesson/how-to-start-a-project) guide before writing code.

> We need you! These exercises are built and maintained in collaboration with people like you. If you find any bug 🐞 or typo, please contribute and/or report it.

<!-- endhide -->

---

## 🎯 Your challenge

This repository is the starter template for the **Voice Command API** project.

The frontend is already built. It records up to **20 seconds** of audio in the browser, sends that audio to your backend, and shows:

- the transcription returned by the API
- the final task response returned by the API

Your job is to implement the backend so the full voice-to-action flow works end to end.

## Project status and technologies

This repository contains a FastAPI/Pydantic backend, a provided TypeScript/Vite frontend, an in-memory task store, and Groq integrations for instruction routing and audio transcription. No database or file persistence is used for tasks. Groq uses `llama-3.1-8b-instant` for routing and `whisper-large-v3-turbo` for speech-to-text by default; both can be configured through environment variables.

The automated suite and frontend production build pass. During the latest real-service check, Groq returned HTTP 403 for the model catalogue. The SDK exposed only a generic forbidden response (no structured provider code or category), so the account-level cause and model availability cannot be determined. Successful real routing/transcription and the end-to-end frontend task flow are **not verified**. The browser reached the backend, but the manual text flow displayed a sanitized 502 provider error. See “Integration validation” below; do not interpret mocked tests as proof of a working Groq credential.

---

## How the project works

The frontend uses a single public entry point:

- `POST /transcribe`

The frontend does **not** resolve intents with the Web Speech API. It only captures audio (up to 20 seconds), sends the file to `POST /transcribe`, and shows the backend transcription to make debugging easier.

That endpoint must:

1. receive recorded audio from the frontend
2. transcribe it to text
3. reuse the same routing logic as `POST /instruction`
4. execute the corresponding task action in memory
5. return the transcription, the instruction payload, and the final result

Your backend must also expose:

- `POST /instruction`
- `GET /tasks`
- `POST /tasks`
- `PUT /tasks/{task_id}`
- `PATCH /tasks/{task_id}`
- `DELETE /tasks/{task_id}`

Important:

- Use **in-memory storage only**. No database and no files.
- The frontend is provided and should not be modified as part of the exercise.
- `POST /instruction` interprets natural-language text and returns a validated route without executing it.
- `POST /transcribe` accepts audio or manual text, transcribes audio when provided, reuses the same Groq routing service, and executes only the validated task operation against the shared in-memory CRUD store.

---

## Repository structure

```text
voice-command-api/
|-- .devcontainer/           # Codespaces setup
|-- frontend/                # Ready-made frontend
|   |-- public/
|   `-- src/
|-- src/
|   `-- app/
|       |-- api/routes/      # /transcribe, /instruction, /tasks
|       |-- core/            # Settings and config
|       |-- schemas/         # Request and response contracts
|       |-- services/        # Your implementation goes here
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
git clone https://github.com/4GeeksAcademy/voice-command-api
cd voice-command-api
```

Create your own repository and update the remote:

```bash
git remote set-url origin https://github.com/YOUR_USERNAME/YOUR_REPOSITORY
```

### Backend setup

Create a local `.env` file from `.env.example`, then replace the placeholder with a Groq API key from your own account. Do not commit `.env`, paste its contents into chat, or put the key in frontend variables. `.env` is ignored by Git and the application stores the key as a Pydantic `SecretStr`.

PowerShell example (from the repository root):

```powershell
py -m venv .venv
& .\.venv\Scripts\Activate.ps1
python -m pip install -e .
Copy-Item .env.example .env
# Edit .env locally and set GROQ_API_KEY without sharing it.
python -m uvicorn src.main:app --reload --host 127.0.0.1 --port 8000
```

If the virtual environment and dependencies already exist, activate it and start Uvicorn directly. The API documentation is at `http://127.0.0.1:8000/docs`.

Alternatively, when `uv` is installed, use the existing project configuration:

```bash
uv sync
uv run uvicorn src.main:app --reload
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

## 💻 What you need to do

- [x] Create a module-level `tasks` list with `id`, `title`, and `done`, using unique incremental IDs.
- [x] Implement `GET /tasks`, `POST /tasks`, `PUT /tasks/{task_id}`, `PATCH /tasks/{task_id}`, and `DELETE /tasks/{task_id}` using in-memory state.
- [x] Implement `POST /instruction` to receive `{ "transcription": "..." }`, call Groq, and return **only** routing JSON (no task execution):

```json
{
  "endpoint": "/tasks",
  "method": "POST",
  "params": { "title": "Buy groceries" }
}
```

- [x] Implement `POST /transcribe` for audio and manual text, reuse the `/instruction` interpretation service, execute the selected action, and return `transcription`, `instruction`, and `result`.
- [ ] Do not hardcode intent matching with manual rules such as `if "add" in text`.

The task list exists only in process memory and resets when the backend restarts. Groq performs audio transcription with `GROQ_TRANSCRIPTION_MODEL` (default `whisper-large-v3-turbo`) and instruction routing with `GROQ_MODEL` (default `llama-3.1-8b-instant`, JSON Object Mode). Configure `GROQ_API_KEY` in your local `.env` file (never commit it). `REQUEST_TIMEOUT_SECONDS` controls provider timeouts and `ALLOWED_ORIGINS` configures CORS. No real API key or network access is required to run tests: provider SDK calls are mocked.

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

Example CRUD requests:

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

`POST /instruction` takes `{"transcription":"Agrega comprar leche a mi lista"}`. A successful response has exactly `endpoint`, `method`, and `params`, for example `{"endpoint":"/tasks","method":"POST","params":{"title":"Comprar leche"}}`. `/transcribe` accepts that same JSON transcription, or multipart form data containing `file` and optional `language`. Its successful response shape is `{"transcription":"...","instruction":{"endpoint":"...","method":"...","params":{}},"result":...}`.

The routing system prompt instructs Groq to return JSON only. The backend validates the JSON structure, allowed path/method combinations, IDs, and operation-specific parameters before dispatch. It does not classify intent using keyword matching. Unsupported routes, malformed model output, ambiguous intent, and provider failures are rejected without executing a task mutation.

## Integration validation

Latest local validation (2026-12-16):

- **Automated backend tests:** 48/48 passed. These mock Groq and verify application behavior; they do not prove live provider integration.
- **Backend/OpenAPI:** FastAPI started on `127.0.0.1:8000`; `/docs` returned 200 and all CRUD, `/instruction`, and `/transcribe` operations appeared in OpenAPI.
- **CORS:** preflight from `http://127.0.0.1:5173` returned 200 with the expected allow-origin/method/header fields. An unlisted origin was rejected (400, no allow-origin header).
- **Frontend:** Vite loaded at `http://127.0.0.1:5173`; TypeScript/Vite production build passed. The browser manual-text request reached `/transcribe` but showed a sanitized 502 after Groq returned 403. Therefore frontend create/list/update/delete through natural-language flow has not been verified against the real LLM.
- **Direct CRUD smoke test:** create, list, PUT, PATCH, delete, missing-ID 404, and empty-text 422 were checked against the local server. The task was removed after the check. An invalid text request did not change the task list.
- **Groq live checks (2026-12-16):** one controlled model-list request returned HTTP 403 (`PermissionDeniedError`). The SDK exposed no structured error code/category; the response was only classifiable as a generic forbidden response, so the exact cause (credential, account/project permissions, or another provider policy) is **undetermined**. No retry with an alternate model was made because the account could not be verified and further external calls would not safely distinguish model retirement from account-level denial. The configured model names could not be confirmed as available to this account. Check the key's project/account association, account/API access, and model access in Groq Console; then retry the catalogue and live endpoint checks. No credentials or mock keys should be used to claim success.
- **Audio/microphone:** no successful live Whisper transcription or real microphone-to-task flow was verified. To finish this check, start backend and frontend, open the Vite URL in a browser, grant microphone permission, choose Spanish, record a spoken command for a few seconds, stop or wait for the 20-second cap, then confirm visible transcription and task result. The recording endpoint accepts up to 25 MiB and supported audio formats.
- **Frontend dependencies:** `npm audit fix` updated only `frontend/package-lock.json`; the build still passes and `npm audit` reports 0 vulnerabilities. Frontend source files were not changed.

For a manual text-flow check after Groq access is fixed: use the frontend fallback to create a task, then issue list, complete/update, rename, and delete commands. Verify every displayed transcription/instruction/result and confirm the task list after each operation. Repeat with an actual microphone recording. Do not call the project fully end-to-end verified until these real-provider and microphone checks succeed.

Run all automated tests with `python -m unittest discover -s tests -v` (or `uv run python -m unittest discover -s tests -v` when using `uv`).

Example request:

```http
POST /instruction
Content-Type: application/json

{"transcription": "Añade comprar leche a mi lista"}
```

Example response:

```json
{"endpoint": "/tasks", "method": "POST", "params": {"title": "Comprar leche"}}
```

`POST /instruction` only interprets and validates routing; it does not run the task operation. `POST /transcribe` supports both frontend payload forms:

```http
POST /transcribe
Content-Type: application/json

{"transcription": "Agrega comprar leche a mi lista"}
```

or `multipart/form-data` with `file` (audio) and optional `language` (for example `es`). The frontend records up to 20 seconds and currently selects WebM/Opus, MP4, or Ogg/Opus where supported by the browser. The API accepts compatible Groq audio formats up to 25 MiB.

Both request forms return the same `{ "transcription": "...", "instruction": {...}, "result": ... }` contract. Audio is transcribed first; manual text skips speech-to-text. Both then call the existing Groq instruction service and the internal allowlisted task dispatcher. This dispatcher reuses the same CRUD handlers and in-memory list as `/tasks`.

Automated tests validate the contract, mocked Groq integration, and operation dispatch without making real provider calls. Real audio quality/provider behavior and the full browser/microphone integration still need validation; the project is not declared fully finished until that manual browser check is reviewed.

⚠️ **IMPORTANT:** The frontend does not resolve intents with Web Speech API. It only captures audio (up to 20 seconds), sends it to `POST /transcribe`, and shows backend transcription to debug STT vs. routing issues. Manual fallback sends JSON to that same endpoint and skips audio transcription.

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

## ✅ What we will evaluate

- [ ] `POST /transcribe` accepts audio, transcribes it, and reuses `/instruction` routing logic.
- [ ] `POST /instruction` receives plain text and returns only routing JSON (no action execution).
- [ ] `GET /tasks`, `POST /tasks`, `PUT /tasks/{task_id}`, `PATCH /tasks/{task_id}`, and `DELETE /tasks/{task_id}` work correctly with in-memory state.
- [ ] The frontend displays the transcription returned by the backend to help distinguish STT errors from routing errors.

---

## 📦 How to submit this project

1. Push your solution to your GitHub repository.
2. Make sure backend and frontend are included and runnable locally.
3. Share the repository URL and a short video/GIF showing:
   - audio recording (20 seconds max),
   - transcription visible in the frontend,
   - correct task action execution.

---

This and many other projects are built by students as part of the [Coding Bootcamps](https://4geeksacademy.com/) at 4Geeks Academy. Learn more about the [Full-Stack Software Developer](https://4geeksacademy.com/en/career-programs/full-stack), [Data Science & Machine Learning](https://4geeksacademy.com/en/career-programs/data-science-ml), [Cybersecurity](https://4geeksacademy.com/en/career-programs/cybersecurity), and [AI Engineering](https://4geeksacademy.com/en/career-programs/ai-engineering) programs.

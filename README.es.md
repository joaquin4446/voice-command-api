# Voice Command API en 4Geeks Academy

<!-- hide -->

Por [@ehiber](https://github.com/ehiber) y [otros contribuidores](https://github.com/4GeeksAcademy/voice-command-api/graphs/contributors) en [4Geeks Academy](https://4geeksacademy.com/)

[![build by developers](https://img.shields.io/badge/build_by-Developers-blue)](https://4geeks.com)
[![4Geeks Academy](https://img.shields.io/twitter/follow/4geeksacademy?style=social&logo=x)](https://x.com/4geeksacademy)

_Estas instrucciones también están disponibles en [inglés](./README.md)._

**Antes de empezar**: Lee la guia de [como comenzar un proyecto de programacion](https://4geeks.com/lesson/how-to-start-a-project) antes de escribir codigo.

> ¡Te necesitamos! Estos ejercicios se construyen y mantienen en colaboracion con personas como tu. Si encuentras algun error 🐞 o falta de ortografia, por favor contribuye y/o reportalo.

<!-- endhide -->

---

## 🎯 Entrega académica

Este repositorio contiene la implementación estudiantil final del proyecto académico **Voice Command API**, basada en la plantilla mantenida por 4Geeks Academy.

El frontend proporcionado por la academia graba hasta **20 segundos** de audio en el navegador, envia ese audio al backend y muestra:

- la transcripcion devuelta por la API
- la respuesta final de tareas devuelta por la API

La implementación del backend, la documentación y las pruebas automatizadas están completadas. La integración real con Groq no pudo verificarse por la restricción externa de acceso descrita a continuación.

**Implementación finalizada y preparada para entrega académica, con integración real de Groq no verificada por restricciones geográficas de acceso.**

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

1. Configura una clave API válida en `.env` local; no la publiques.
2. Verifica qué modelos permite la cuenta.
3. Inicia el backend con el comando indicado abajo.
4. Inicia el frontend con el comando indicado abajo.
5. Comprueba el flujo de texto y, con permiso de micrófono, el flujo de voz.

No es necesario modificar la lógica CRUD para estas verificaciones.

### Nota académica

> El proyecto se entrega con la implementación del backend, documentación y pruebas automatizadas completadas. La validación real de los servicios de Groq y la demostración de voz a acción no pudieron realizarse debido a restricciones geográficas de acceso al proveedor desde el país de residencia del estudiante. Se adjuntan las evidencias técnicas disponibles y se solicita considerar esta limitación externa durante la evaluación.

---

## Cómo funciona el proyecto

El frontend usa un unico punto de entrada publico:

- `POST /transcribe`

El frontend **no** decide intenciones con Web Speech API. Solo captura audio (hasta 20 segundos), envia el archivo a `POST /transcribe` y muestra la transcripcion devuelta por el backend para depurar mejor.

La implementación de ese endpoint está diseñada para:

1. recibir el audio grabado desde el frontend
2. transcribirlo a texto
3. reutilizar la misma logica de routing que `POST /instruction`
4. ejecutar la accion correspondiente sobre las tareas en memoria
5. devolver la transcripcion, la instruccion y el resultado final

El backend implementado expone:

- `POST /instruction`
- `GET /tasks`
- `POST /tasks`
- `PUT /tasks/{task_id}`
- `PATCH /tasks/{task_id}`
- `DELETE /tasks/{task_id}`

Importante:

- Usa **solo almacenamiento en memoria**. No base de datos ni archivos.
- El frontend fue proporcionado por la academia y no fue modificado.
- El backend de este repositorio está implementado; los resultados de las pruebas se resumen en la sección de entrega.

---

## Estructura del repositorio

```text
voice-command-api/
|-- .devcontainer/           # Configuracion para Codespaces
|-- frontend/                # Frontend proporcionado por la academia
|   |-- public/
|   `-- src/
|-- src/
|   `-- app/
|       |-- api/routes/      # /transcribe, /instruction, /tasks
|       |-- core/            # Configuracion
|       |-- schemas/         # Contratos de request y response
|       |-- services/        # Servicios de proveedor y despachador
|       `-- utils/
|-- pyproject.toml
|-- README.md
`-- README.es.md
```

---

## 🌱 Cómo iniciar el proyecto

Puedes abrir este proyecto en [GitHub Codespaces](https://codespaces.new/4GeeksAcademy/voice-command-api) o clonarlo localmente.

Si usas Codespaces, el repositorio ya incluye un `.devcontainer` preparado para Python, Node, FastAPI y Vite.

### Opción A: GitHub Codespaces

1. Abre el repositorio en Codespaces.
2. Espera a que el dev container termine de instalar dependencias.
3. Crea `.env` a partir de `.env.example`.
4. Crea `frontend/.env` a partir de `frontend/.env.example`.
5. Ejecuta el backend y el frontend desde la terminal.

### Opción B: Configuración local

```bash
git clone https://github.com/joaquin4446/voice-command-api.git
cd voice-command-api
```

### Configuración del backend

En un entorno donde Groq esté autorizado, crea un archivo `.env` a partir de `.env.example` y configura una clave API válida localmente. No compartas ni publiques la clave; `.env` está excluido de Git.

Desde la raíz del repositorio, instala dependencias y ejecuta la API:

```bash
uv sync
uv run uvicorn src.main:app --reload
```

### Configuración del frontend

Crea `frontend/.env` a partir de `frontend/.env.example`. Para las pruebas locales, asegúrate de que `ALLOWED_ORIGINS` incluya el origen exacto del frontend.

Ejecuta el frontend:

```bash
cd frontend
npm install
npm run dev
```

---

## 💻 Requisitos implementados

- [x] Se implementó una lista `tasks` a nivel de módulo con `id`, `title` y `done`, usando IDs únicos e incrementales.
- [x] Se implementaron `GET /tasks`, `POST /tasks`, `PUT /tasks/{task_id}`, `PATCH /tasks/{task_id}` y `DELETE /tasks/{task_id}` con almacenamiento en memoria.
- [x] Se implementó `POST /instruction` para recibir `{ "transcription": "..." }`, solicitar routing a Groq y devolver **solo** JSON de routing validado (sin ejecutar tareas). La respuesta real del proveedor no está verificada; este es un ejemplo ilustrativo de contrato:

```json
{
  "endpoint": "/tasks",
  "method": "POST",
  "params": { "title": "Buy groceries" }
}
```

- [x] Se implementó `POST /transcribe` para aceptar audio y texto manual, reutilizar el servicio de interpretación, ejecutar solo una acción permitida y devolver `transcription`, `instruction` y `result`. La ejecución real con Groq no está verificada.
- [x] El routing no está hardcodeado con reglas manuales como `if "add" in text`; se solicita al modelo y se valida antes de despacharlo.

⚠️ **IMPORTANTE:** El frontend no decide intenciones con Web Speech API. Solo captura audio (hasta 20 segundos), envia a `POST /transcribe` y muestra la transcripcion del backend para depurar STT vs. routing.

Ejemplo ilustrativo del contrato de respuesta (no es una ejecución real de Groq):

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

## Tip para depurar

Si la transcripcion que se ve en el frontend ya esta mal, el problema esta en la captura de audio o en el speech-to-text.

Si la transcripcion esta bien pero la accion sale mal, el problema esta en `/instruction`.

---

## ✅ Qué se implementó y verificó

- [x] `POST /transcribe` admite audio y texto manual, reutiliza la lógica de `/instruction` y despacha operaciones permitidas; el proveedor real no se pudo comprobar.
- [x] `POST /instruction` valida el routing y no ejecuta acciones CRUD.
- [x] Los cinco endpoints CRUD operan sobre memoria del proceso y cuentan con pruebas.
- [x] El contrato del frontend expone la transcripción devuelta por el backend; el flujo natural de extremo a extremo con Groq real no está verificado.

---

## 📦 Evidencia de entrega

Repositorio de entrega: [github.com/joaquin4446/voice-command-api](https://github.com/joaquin4446/voice-command-api).

La plantilla solicita un video o GIF de grabación, transcripción y ejecución de tareas. Esa demostración real no pudo producirse por la restricción geográfica de acceso a Groq; no se ha fabricado ni simulado una grabación. Como evidencia complementaria se dispone de los resultados de las pruebas automatizadas, CRUD local, documentación OpenAPI, compilación del frontend y pruebas de validación de errores. Estas evidencias no sustituyen automáticamente un requisito obligatorio de evaluación; corresponde a 4Geeks Academy aceptar o no la excepción.

Ejecuta desde la raíz del repositorio `uv run python -m unittest discover -s tests -q` y `uv run python -m compileall -q src tests` para reproducir las comprobaciones de backend. La suite usa mocks para Groq y no realiza llamadas reales al proveedor. Para compilar el frontend, ejecuta `npm run build` desde `frontend/`.

---

Este y muchos otros proyectos son construidos por estudiantes como parte de los [Coding Bootcamps](https://4geeksacademy.com/) de 4Geeks Academy. Encuentra mas acerca de los cursos de [Full-Stack Software Developer](https://4geeksacademy.com/es/programas-de-carrera/desarrollo-full-stack), [Data Science & Machine Learning](https://4geeksacademy.com/en/career-programs/data-science-ml), [Ciberseguridad](https://4geeksacademy.com/es/programas-de-carrera/ciberseguridad) e [Ingeniería de IA](https://4geeksacademy.com/es/programas-de-carrera/ingenieria-ia).
# Mental Health Chatbot

Comprehensive documentation for the Mental Health Chatbot project. This repo contains three main parts:

- `ai-service/` — FastAPI-based Python service powering the chatbot backend (AI integration, context store).
- `client/` — Frontend built with Vite + React (JSX) for the user interface.
- `server/` — Simple Node server for session/auth and serving the client in production (local file-based storage under `server/db`).

This README explains how to install dependencies, run the project locally (Windows PowerShell), use Docker for the AI service, and common troubleshooting steps.

## Quick overview

- Development: run the three parts independently (AI service, Node server, and frontend). This keeps each piece fast to iterate.
- Production: you can containerize the AI service (`ai-service/Dockerfile`) and serve the built client via the `server/` app or a static hosting provider.

## Repository structure

Top-level layout (important files/folders):

- `ai-service/`
  - `fastapi_app.py` — FastAPI application entrypoint
  - `config.py` — configuration and environment variable keys (check this file for exact names)
  - `requirements.txt` — Python dependencies for the AI service
  - `Dockerfile` — Dockerfile to build the ai-service image
- `client/` — Vite React frontend (see `package.json` for scripts)
- `server/` — Node server and simple JSON file storage under `server/db`

## Requirements

- Python 3.10+ (3.11/3.12 recommended when available)
- Node.js 16+ and npm (or pnpm/yarn) for frontend and server
- Docker (optional — only for containerizing the AI service)

## Setup and run (Windows PowerShell)

The instructions below target Windows PowerShell (your default shell). Run separate terminals for each service.

### 1) AI service (FastAPI)

1. Open PowerShell and go to the ai-service folder:

```powershell
cd .\ai-service
```

2. Create and activate a virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks script execution, you can temporarily allow local scripts:

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

3. Install Python dependencies:

```powershell
pip install --upgrade pip
pip install -r requirements.txt
```

4. Run the FastAPI app for development:

```powershell
uvicorn fastapi_app:app --reload --host 0.0.0.0 --port 8000
```

Notes:
- The FastAPI app module is `fastapi_app.py` at the `ai-service` root; the `uvicorn` command above assumes you're inside `ai-service`.
- If your environment uses a different entrypoint name, check `ai-service/fastapi_app.py` or `ai-service/config.py`.

### 2) Frontend (client)

Open another PowerShell terminal and run:

```powershell
cd .\client
npm install
npm run dev
```

This will start Vite's dev server (commonly on `http://localhost:5173`). Check `client/package.json` for exact script names.

### 3) Node server

Open another PowerShell terminal and run:

```powershell
cd .\server
npm install
npm start
```

If the `start` script is not present, you can run the server directly with:

```powershell
node server.js
```

## Environment variables

The AI service likely requires one or more API keys (for example an OpenAI key) and possibly other settings. Check `ai-service/config.py` for the exact variables. Common examples:

- `OPENAI_API_KEY` — API key for the LLM provider
- `OPENAI_API_BASE` — Optional API base URL
- `PORT` — Port to run the service on (default in examples is `8000`)
- `SECRET_KEY` — App secret used for signing or session encryption (if applicable)

Create a `.env` file in `ai-service/` or set variables in your host environment. Example `.env` (replace values with real ones):

```
OPENAI_API_KEY=sk-REPLACE_WITH_KEY
PORT=8000
SECRET_KEY=replace-with-a-secret
```

Tip: Use `python-dotenv` or check `ai-service/config.py` to see whether `.env` is loaded automatically.

## Docker (optional)

The `ai-service` folder contains a `Dockerfile`. To build and run the AI service as a container:

```powershell
# from repository root
docker build -t mental-health-ai .\ai-service

# run container, map port 8000, and pass env var
docker run -e OPENAI_API_KEY="sk-..." -p 8000:8000 mental-health-ai
```

Adjust ports and environment variables as needed. If you supply a `.env` file, you can use `--env-file` with `docker run`.

## Common troubleshooting

- PowerShell refuses to run activation script: run `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser` (may require admin rights); or use the `.\.venv\Scripts\Activate.ps1` command in an elevated prompt.
- `uvicorn` not found: ensure your venv is activated and `pip install -r requirements.txt` completed. You can also run `python -m uvicorn fastapi_app:app --reload`.
- Port conflicts: make sure ports 8000 (ai-service) and 5173 (Vite default) are free or change them via command arguments.
- Missing env var names: open `ai-service/config.py` to verify exact variable names used by the service and update your `.env` accordingly.

## Tests and data

- The `server/db/data/` folder contains JSON files used for local storage during development (users, sessions, messages, resources, feedback). Back these up before resetting data.

## Contribution and development notes

- Keep front-end and back-end services separate in development. It simplifies debugging and hot-reload.
- If you add new environment variables, document them in `ai-service/config.py` and update this README.
- Suggested workflow: create a feature branch, add tests if you change backend logic, and open a PR with a short description.

## Next steps / optional improvements

- Add a sample `.env.example` file with placeholder keys for each required environment variable.
- Add a `Makefile` or `dev.ps1` script to start the whole stack with one command for convenience.
- Add a `docker-compose.yml` to run `ai-service`, `server`, and optionally a local webserver for the client together.

## License

Add your preferred license here (e.g., MIT). If you'd like, I can add an SPDX header and `LICENSE` file.

----

If anything in the instructions above doesn't match the actual filenames or variable names in your copy of the project, tell me and I will update the README to match exactly (I purposely left some env names generic — I'll read `ai-service/config.py` and `fastapi_app.py` and update the README if you want precise variable names and script commands).

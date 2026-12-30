# ConveyAIassist

ConveyAIassist is a residential conveyancing document review assistant for England and Wales. It helps conveyancers organise matters, review PDF and Word documents, and trace findings back to their sources. It is a review aid, not a substitute for professional judgement or legal advice.

## What it does

- **Homepage and accounts:** sign in or create an account from the ConveyAIassist homepage.
- **Matters dashboard:** create and open matters, see review statuses, and view counts of total matters, completed reviews and reviews in progress.
- **Document review:** upload text-based PDF or DOCX files for classification, extraction, title and contract risk review, and cross-document checks.
- **Source citations:** inspect supporting quotes in the source viewer; quotes that cannot be verified are flagged.
- **Enquiries and reports:** edit draft enquiries and export a completed review as a Word report.

<img width="881" height="454" alt="image" src="https://github.com/user-attachments/assets/6ac770a7-802e-49ba-b9be-78cae40a2545" />


<img width="729" height="443" alt="image" src="https://github.com/user-attachments/assets/3a3c96d2-0252-418e-b240-dd7c9f01dd25" />


## Getting started on Windows

**Requirements:** Python 3.10 or later, Node.js/npm and PowerShell. npm is used to launch the Python application; the frontend uses server-rendered Jinja templates rather than a Node.js server.

From the project root in PowerShell:

```powershell
Copy-Item .env.example .env
npm run dev
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000), then register or sign in. The development server reloads when application code changes; press **Ctrl+C** in its terminal to stop it.

The start script installs Python dependencies, reusing a root `.venv` when present or creating one under `services/api`. To start without npm, run `./scripts/dev.ps1` from PowerShell instead.

> **Windows folder names:** Avoid a trailing space in the project folder name. Windows and npm can otherwise resolve a similarly named folder instead. Rename the folder to a unique name without a trailing space and reopen it in VS Code if necessary.

## Using the application

1. Register an account or sign in on the homepage.
2. On **Your matters**, enter a reference, client, property address and whether you act for the buyer or seller, then create the matter.
3. Upload one or more PDF or DOCX documents on the matter page and select **Run AI review**. Without an API key, the review uses keyword rules instead.
4. Review the findings and source citations, check and edit any draft enquiries, and export the Word report when the review is complete.

The dashboard lists your matters and their review status. Matter records and documents are restricted to their owning user.

## Configuration

Settings can be provided in `.env` or as environment variables. Existing environment variables take precedence.

| Setting | Default | Description |
| --- | --- | --- |
| `ANTHROPIC_API_KEY` | Empty | Set an Anthropic API key to enable AI review. An empty value selects keyword-rule demo mode. |
| `ANTHROPIC_MODEL` | `claude-sonnet-4-5` | Model used for AI requests. |
| `ALLOW_REGISTRATION` | `true` | Set to `false` to disable new registrations. |
| `COOKIE_SECURE` | `false` | Set to `true` when serving the application over HTTPS. |
| `MAX_UPLOAD_MB` | `25` | Maximum size of each uploaded file in MB. |

For local development, the SQLite database and uploads are stored in the project's `data` directory. To change the storage location, set the `DATA_DIR` environment variable **before starting** the app. Keep `.env`, the database and uploaded documents private.

## Run with Docker

With Docker and Docker Compose installed, create `.env` from `.env.example`, then run from the project root:

```powershell
docker compose -f infra/docker-compose.yml up --build
```

Visit [http://127.0.0.1:8000](http://127.0.0.1:8000). Docker Compose stores the database and uploads in a named volume. Its development configuration sets `COOKIE_SECURE` to `false`; change that configuration when deploying behind HTTPS.

## Tests

After running the development script at least once, run the tests from the project root using the environment selected by that script:

```powershell
cd services/api
# If the root .venv exists:
../../.venv/Scripts/python.exe -m pytest -q
# Otherwise, if services/api/.venv was created:
./.venv/Scripts/python.exe -m pytest -q
```

Run only the command corresponding to the environment in use. The tests use an isolated temporary database and keyword-rule demo mode.

## Project structure

- `apps/web/app` and `apps/web/components` — server-rendered pages and shared templates.
- `apps/web/public` and `apps/web/lib` — styles and browser scripts.
- `services/api` — FastAPI routes, authentication, document processing, review services and tests.
- `packages/shared` — shared document type definitions.
- `scripts` — local development launcher.
- `infra` — Docker configuration.

See [docs/architecture.md](docs/architecture.md) for more detail.

## How source linking works

Uploads are split into segments. In AI mode, the model receives `[S<id>]`-tagged segments and is instructed to cite segment IDs with verbatim quotes. The server checks whether each quote exists in the cited segment and flags unverified quotes. Citation links open the source viewer, which highlights the quote and, for PDFs, shows the original at the relevant page. DOCX has no fixed pages, so clause and segment references are used instead.

## Important limitations

- This is a prototype. Add firm/team sharing, audit logging, rate limiting, HTTPS and a production security review before using it with real client documents.
- Scanned or image-only PDFs require OCR, which is not included.
- In AI mode, document text is sent to the AI provider. Check client confidentiality and data-processing terms before enabling it.
- Keyword-rule demo mode is not equivalent to AI review and can miss relevant issues. All findings, citations, enquiries and reports require human review.

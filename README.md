# JobFit Agent

JobFit Agent is a local-first web app that helps job seekers turn a pasted job description into a practical application pack:

- extracts company, role, seniority, and JD keywords
- creates a tailored resume draft while preserving the original resume content
- exports the tailored resume draft as a PDF
- drafts referral outreach email text
- suggests public employee/recruiter search queries and email patterns to verify
- optionally pulls public company email contacts through Hunter when `HUNTER_API_KEY` is configured
- remembers the candidate resume/profile in SQLite after first setup

The app runs without paid APIs. If `OPENAI_API_KEY` is set, it can use OpenAI's Responses API for stronger resume/email drafting. If no key is set, it uses deterministic local drafting.

## Important privacy and truthfulness notes

Your original resume is stored in a local SQLite database named `jobfit.db` by default. Generated drafts are separate from the saved resume. The tool is designed to prioritize JD wording, not invent experience. Review every generated line before sending.

Employee email discovery should use only public, lawful, and consent-respecting sources. The default app does not scrape private websites or bypass access controls. It provides search queries and common email pattern guesses that you must verify.

## Quick start

```bash
git clone <your-repo-url>
cd jobfit-agent
python3 server.py
```

Open:

```text
http://127.0.0.1:8765
```

First run:

1. Paste your resume and profile details.
2. Copy the generated Profile ID if you want to use the same profile from another browser or device connected to the same deployed server/database.
3. Paste a JD.
4. Review the tailored resume draft.
5. Download the PDF.
6. Use the referral email draft and employee search links.

## Optional AI setup

Create a `.env` file from `.env.example` or export variables in your shell:

```bash
export OPENAI_API_KEY="your_api_key"
export OPENAI_MODEL="set-the-current-model-you-want"
python3 server.py
```

`OPENAI_MODEL` is intentionally configurable so users can choose the newest model available to their account instead of relying on a stale hard-coded choice.

## Cross-device use

This project is local-first. Cross-device use works when all devices point to the same running server and database, for example:

- a small VPS
- a home server on your private network
- a Render/Fly/Railway-style deployment with persistent disk

Set:

```bash
export JOBFIT_HOST=0.0.0.0
export JOBFIT_DB=/persistent/path/jobfit.db
python3 server.py
```

Then open the server URL from your other device and enter the saved Profile ID.

## Configuration

| Variable | Purpose |
| --- | --- |
| `OPENAI_API_KEY` | Optional OpenAI API key for AI drafting |
| `OPENAI_MODEL` | Optional model name to use with the Responses API |
| `JOBFIT_HOST` | Defaults to `127.0.0.1` |
| `JOBFIT_PORT` | Defaults to `8765` |
| `JOBFIT_DB` | Defaults to `jobfit.db` in the project folder |
| `SERPAPI_KEY` | Reserved for future search integration |
| `HUNTER_API_KEY` | Optional public company contact lookup through Hunter |

When `HUNTER_API_KEY` is present, the app calls Hunter's public domain-search endpoint and returns a small list of public contacts when available. Always verify relevance and respect opt-out/privacy laws before emailing.

## Run tests

```bash
python3 -m unittest discover -s tests
```

## Project structure

```text
jobfit-agent/
  app/              Browser UI
  agent/core.py     JD analysis, resume draft, referral email logic
  agent/pdf.py      Dependency-free PDF generator
  agent/storage.py  SQLite profile/document storage
  server.py         HTTP server and API
  tests/            Unit tests
```

## Roadmap

- authenticated multi-user accounts
- encrypted resume storage
- hosted deployment templates
- Hunter/Clearbit/SerpAPI integrations for verified public contact discovery
- DOCX export
- application history dashboard

## License

MIT

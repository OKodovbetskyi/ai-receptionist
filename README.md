# Rapid Response — AI Receptionist

A chat-based AI receptionist for a home-services business (plumbing & electrical).
A homeowner describes their problem in plain language; the assistant triages the
urgency, captures the details through a natural conversation, and logs a callback
request for a technician.

Built as a learning project to explore **Python, Django, and building agents with
the Anthropic Claude API**.

## What it does

- Conversational intake over a clean "dispatch console" web UI
- Triages each request as **emergency / urgent / routine** from the conversation
- Uses Claude **tool use** to decide when it has enough information, then logs a
  structured service request
- Logged requests are viewable in the Django admin

## How it works

```
Browser (chat UI)  ──POST /api/chat──▶  Django Ninja endpoint
                                            │
                                            ▼
                              Claude (the brain): converse + triage
                                            │  calls a tool when ready
                                            ▼
                          log_service_request(...)  ──▶  saved to the database
                                            │                (visible in /admin)
                                            ▼
                                   reply ◀── back to the caller
```

The web page is a thin client — all the logic lives behind the JSON API, so the
same backend could serve a mobile app instead of this page.

## Tech stack

- **Python 3** / **Django 6**
- **django-ninja** — typed JSON API (FastAPI-style) on top of Django
- **Anthropic Claude** (`claude-opus-4-8`) — the conversational brain, via tool use
- **SQLite** for storage (development)
- Vanilla HTML/CSS/JS front end — no build step

## Running locally

```bash
# 1. Clone and enter
git clone https://github.com/OKodovbetskyi/ai-receptionist.git
cd ai-receptionist

# 2. Create a virtual environment and install dependencies
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 3. Set your Anthropic API key (get one at https://console.anthropic.com)
export ANTHROPIC_API_KEY=sk-ant-...

# 4. Set up the database
python manage.py migrate

# 5. (optional) Create an admin user to view logged requests
python manage.py createsuperuser

# 6. Run it
python manage.py runserver
```

Then open <http://localhost:8000/> to chat, and <http://localhost:8000/admin/> to
see the logged service requests.

You can also play a scripted conversation from the command line:

```bash
python manage.py demo_chat --reset
```

## Project layout

| Path | Purpose |
|------|---------|
| `reception/brain.py` | The Claude tool-use loop (the "brain") |
| `reception/api.py` | The `/api/chat` endpoint (django-ninja) |
| `reception/models.py` | `Conversation` + `ServiceRequest` models |
| `reception/templates/reception/chat.html` | The chat UI |
| `reception/management/commands/demo_chat.py` | Scripted conversation runner for testing |

## Status

A learning project / work in progress — not production-hardened. Possible next
steps: streaming replies, automated tests, a human-handoff tool, and real calendar
integration.

# Flow Pilot v1

Flow Pilot v1 is a beginner-friendly Telegram bot project for service businesses. It handles customer intake, stores requests in SQLite, and includes a lightweight local dashboard for reviewing recent activity.

## What It Does

The project provides a simple operations workflow through Telegram:

- collects bookings
- logs service requests
- answers common FAQ prompts
- lets users track a reference status
- supports human handoff requests
- shows recent activity in a local dashboard

Google Sheets sync is optional. If it is not configured, the project still works with SQLite only.

## Key Features

- Telegram bot flows built with `python-telegram-bot`
- SQLite persistence with auto-created tables
- seeded demo data for quick local testing
- lightweight FastAPI dashboard
- config-driven business copy in `app/business_profile.json`
- optional Google Sheets sync for operational handoff

## Tech Stack

- Python 3.10+
- python-telegram-bot
- FastAPI
- Uvicorn
- SQLite
- Jinja2
- python-dotenv
- gspread and Google OAuth libraries for optional Sheets sync

## Project Structure

```text
flow-pilot-v1/
|-- app/
|   |-- dashboard/
|   |   |-- static/
|   |   `-- templates/
|   |-- handlers/
|   |-- services/
|   |-- bot.py
|   |-- business_profile.json
|   |-- config.py
|   |-- copy.py
|   |-- dashboard_app.py
|   |-- db.py
|   |-- formatters.py
|   |-- intents.py
|   |-- keyboards.py
|   |-- states.py
|   `-- utils.py
|-- sample_data/
|   `-- demo_records.json
|-- .env.example
|-- .gitignore
|-- dashboard_main.py
|-- LICENSE
|-- main.py
|-- README.md
`-- requirements.txt
```

## Setup

1. Create and activate a virtual environment.
2. Install dependencies.
3. Copy `.env.example` to `.env`.
4. Fill in the required environment variables.
5. Run the bot and, optionally, the dashboard.

Example setup on PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

## Environment Variables

Required for the Telegram bot:

```env
TELEGRAM_BOT_TOKEN=your_telegram_bot_token
ADMIN_CHAT_IDS=123456789
```

General configuration:

```env
DATABASE_PATH=flow_pilot.db
DEFAULT_TIMEZONE=Africa/Cairo
BUSINESS_CONFIG_PATH=app/business_profile.json
BUSINESS_NAME=Flow Pilot v1
```

Optional Google Sheets integration:

```env
GOOGLE_SHEETS_ENABLED=false
GOOGLE_SHEETS_SPREADSHEET_ID=your_google_sheet_id
GOOGLE_SHEETS_OAUTH_CLIENT_FILE=credentials/google-oauth-client.json
GOOGLE_SHEETS_OAUTH_TOKEN_FILE=credentials/google-oauth-token.json
GOOGLE_SHEETS_WORKSHEET_NAME=Operations
```

Dashboard configuration:

```env
DASHBOARD_HOST=127.0.0.1
DASHBOARD_PORT=8000
DASHBOARD_BASE_URL=http://127.0.0.1:8000/dashboard
```

## How To Run

Start the Telegram bot:

```powershell
python main.py
```

Start the dashboard:

```powershell
python dashboard_main.py
```

Then open `http://127.0.0.1:8000/dashboard`.

## Example Usage

In Telegram, send messages such as:

- `I need an appointment tomorrow`
- `I want to request a service`
- `What are your working hours?`
- `Can someone contact me?`

You can also use the bot menu to:

- book a service
- make a request
- ask a question
- track status
- request a human follow-up

## Notes And Limitations

- This project is designed as a local demo and starter project.
- Natural-language routing is keyword-based, not LLM-based.
- The dashboard reads from the local SQLite database.
- Google Sheets sync requires your own OAuth client and token files.
- The database seeds demo data automatically when starting with an empty database.



# IT Support AI Agent

An AI agent that takes natural-language IT support requests and carries them out
on a mock IT admin panel using browser automation — navigating like a human,
no DOM shortcuts or API cheats.

**Stack:** FastAPI · browser-use · Groq llama-3.1-70b-versatile · Playwright · Slack Bolt

---

## Quick start (local, 5 minutes)

### Prerequisites
- Python 3.10+
- A free Groq API key → https://console.groq.com

### Step 1 — Clone and install

```bash
git clone https://github.com/yourname/it-support-agent
cd it-support-agent

python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
playwright install chromium       # one-time browser download (~150 MB)
```

### Step 2 — Configure environment

```bash
cp .env.example .env
# Open .env and set:  GROQ_API_KEY=gsk_your_key_here
```

### Step 3 — Start the admin panel

```bash
uvicorn admin_panel.app:app --reload --port 8000
```

Open http://localhost:8000 in your browser — you should see the IT Admin Panel
with a dashboard, users list, and license manager.

### Step 4 — Run the agent

Open a second terminal (with the venv activated):

```bash
# Basic task
python agent/task_runner.py "reset password for bob@company.com"

# See the browser while it works (great for demos)
python agent/task_runner.py --show "create user jane@company.com name 'Jane Doe' role admin"

# Assign a license
python agent/task_runner.py "assign Microsoft 365 license to bob@company.com"

# Multi-step conditional task
python agent/task_runner.py "check if newperson@company.com exists, if not create them with name 'New Person', then assign a Slack Pro license"

# Full onboarding flow
python agent/task_runner.py "onboard sam@company.com: name='Sam Taylor', role=user. Check if exists, create if not, then assign Microsoft 365 and Slack Pro licenses"

# Built-in examples
python agent/task_runner.py --example conditional
python agent/task_runner.py --example full_onboard
```

---

## Project structure

```
it-support-agent/
├── admin_panel/
│   ├── app.py                  ← FastAPI app (users, licenses, audit log)
│   └── templates/
│       ├── base.html           ← Nav, shared styles
│       ├── dashboard.html      ← Stats + audit log
│       ├── users.html          ← User table with action buttons
│       ├── create_user.html    ← Create user form
│       └── licenses.html       ← Assign/revoke licenses
├── agent/
│   ├── it_agent.py             ← Agent core (Groq LLM + browser-use)
│   └── task_runner.py          ← CLI entry point
├── slack_bot/
│   └── bot.py                  ← Slack slash command + @mention handler
├── requirements.txt
├── .env.example
├── Dockerfile.panel            ← Container for admin panel
├── Dockerfile.agent            ← Container for agent + Slack bot
├── docker-compose.yml
└── README.md
```

---

## Admin panel pages

| URL | What it does |
|-----|--------------|
| `/` | Dashboard with stats and audit log |
| `/users` | List all users; Reset Password, Activate/Deactivate, Delete buttons |
| `/users/create` | Create new user form (name, email, role) |
| `/licenses` | Assign or revoke licenses per user |

The panel uses **form submissions only** — no JavaScript APIs. The agent must
click and type like a human.

---

## Example tasks you can run

```bash
# Password reset
python agent/task_runner.py "reset password for alice@company.com"

# Create user
python agent/task_runner.py "create user newdev@company.com name 'Dev User' role user"

# Deactivate account
python agent/task_runner.py "deactivate user charlie@company.com"

# License management
python agent/task_runner.py "assign GitHub Teams license to bob@company.com"
python agent/task_runner.py "revoke Slack Pro license from alice@company.com"

# Conditional / multi-step
python agent/task_runner.py "check if ghost@company.com exists. if not, create them with name 'Ghost User' and role user. then assign them a Microsoft 365 license."

# Full onboarding
python agent/task_runner.py "onboard a new employee: email=hire@company.com, name='New Hire', role=user. check existence, create if missing, assign Microsoft 365 and Slack Pro."
```

---

## Running with Docker Compose

```bash
# Build and start panel
docker compose up --build admin-panel

# Run a one-shot task
docker compose run it-agent "reset password for bob@company.com"

# Start the Slack bot (requires Slack tokens in .env)
docker compose --profile slack up
```

---

## Slack bot setup

1. Go to https://api.slack.com/apps → Create New App → From scratch
2. Enable **Socket Mode** → generate App-Level Token (scope: `connections:write`) → save as `SLACK_APP_TOKEN`
3. **OAuth & Permissions** → Bot Token Scopes: `app_mentions:read`, `chat:write`, `commands`
4. **Slash Commands** → Create `/it-support` command
5. **Event Subscriptions** → Subscribe to: `app_mention`
6. Install app to workspace → copy Bot User OAuth Token → save as `SLACK_BOT_TOKEN`
7. Add both tokens to `.env`
8. Run: `python slack_bot/bot.py`

Then in Slack:
```
/it-support reset password for bob@company.com
/it-support create user jane@company.com name Jane Doe role admin
@ITBot assign Microsoft 365 to bob@company.com
```

---

## Deploy to Northflank

### 1. Push to GitHub

```bash
git init && git add . && git commit -m "init"
git remote add origin https://github.com/yourname/it-support-agent
git push -u origin main
```

### 2. Deploy Admin Panel

- Northflank dashboard → New Project → Add Service → Combined Service
- Connect GitHub repo
- Set **Dockerfile**: `Dockerfile.panel`
- Set **Port**: `8000`, protocol `HTTP`
- Deploy → copy the public URL (e.g. `https://admin-panel-abc123.northflank.app`)

### 3. Deploy Agent / Slack Bot

- Add another Service → Combined Service
- Set **Dockerfile**: `Dockerfile.agent`
- Set **Command**: `python slack_bot/bot.py`
- Environment variables:
  ```
  GROQ_API_KEY=gsk_your_key
  PANEL_URL=https://admin-panel-abc123.northflank.app
  SLACK_BOT_TOKEN=xoxb-...
  SLACK_APP_TOKEN=xapp-...
  ```
- Deploy

---

## Troubleshooting

| Problem | Fix |
|---------|-----|
| `playwright install` fails | Run `playwright install-deps chromium` first |
| `ModuleNotFoundError: langchain_groq` | Make sure venv is activated and `pip install -r requirements.txt` ran |
| Agent times out | Try `--show` to watch what's happening; increase `max_steps` in `it_agent.py` |
| `GROQ_API_KEY not set` | Check your `.env` file is in the project root and copied from `.env.example` |
| Panel not found | Make sure `uvicorn` is running in Terminal 1 before running the agent |
| Docker: Chromium crashes | The `Dockerfile.agent` installs all system deps; rebuild with `--no-cache` if stale |

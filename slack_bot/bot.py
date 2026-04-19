"""
Slack bot that triggers the IT agent from a Slack message.

Slash command:  /it-support <task>
Direct mention: @ITBot reset password for bob@company.com

Setup guide:
  1. Go to https://api.slack.com/apps and click "Create New App" > "From scratch"
  2. Name it "IT Support Bot", pick your workspace
  3. Go to "Socket Mode" (left sidebar) > Enable Socket Mode > generate App-Level Token
     - Token name: "it-agent-socket", scope: connections:write
     - Copy the xapp-... token -> SLACK_APP_TOKEN
  4. Go to "OAuth & Permissions" > add Bot Token Scopes:
       app_mentions:read, chat:write, commands
  5. Go to "Slash Commands" > Create New Command:
       Command: /it-support
       Request URL: (anything, Socket Mode ignores this)
       Description: Run an IT support task
  6. Go to "Event Subscriptions" > Enable Events > Subscribe to bot events:
       app_mention
  7. Install app to workspace, copy Bot User OAuth Token -> SLACK_BOT_TOKEN
  8. Add both tokens to your .env file
"""
import asyncio
import os
import sys
from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler
from dotenv import load_dotenv

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from agent.it_agent import run_agent

load_dotenv()

app = App(token=os.environ["SLACK_BOT_TOKEN"])


def run_task_sync(task: str) -> str:
    """Run the async agent from a synchronous Slack event handler."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        return loop.run_until_complete(run_agent(task, headless=True))
    finally:
        loop.close()


@app.command("/it-support")
def handle_slash(ack, say, command):
    ack()
    task = command.get("text", "").strip()
    if not task:
        say(
            "Usage: `/it-support <task>`\n"
            "Examples:\n"
            "• `/it-support reset password for bob@company.com`\n"
            "• `/it-support create user jane@company.com name Jane Doe role admin`\n"
            "• `/it-support assign Microsoft 365 license to alice@company.com`\n"
            "• `/it-support check if newuser@company.com exists, if not create them`"
        )
        return

    say(f":robot_face: Starting IT agent for: *{task}*\n_This usually takes 30-60 seconds..._")

    try:
        result = run_task_sync(task)
        say(f":white_check_mark: *Task completed*\n```{result[:2000]}```")
    except Exception as e:
        say(f":x: Agent encountered an error: `{e}`")


@app.event("app_mention")
def handle_mention(event, say):
    text = event.get("text", "")
    # Strip the bot mention tag (<@BOTID> task text here)
    parts = text.split(None, 1)
    task = parts[1].strip() if len(parts) > 1 else ""

    if not task:
        say("Hi! Tell me what IT task to perform.\nExample: _reset password for bob@company.com_")
        return

    say(f":robot_face: On it! Running: *{task}*\n_Please wait..._")
    try:
        result = run_task_sync(task)
        say(f":white_check_mark: *Done*\n```{result[:2000]}```")
    except Exception as e:
        say(f":x: Error: `{e}`")


if __name__ == "__main__":
    print("Slack bot starting in Socket Mode...")
    print("Listening for /it-support commands and @mentions")
    handler = SocketModeHandler(app, os.environ["SLACK_APP_TOKEN"])
    handler.start()

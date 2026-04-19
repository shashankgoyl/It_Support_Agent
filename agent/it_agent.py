"""
Core IT support agent — compatible with browser-use 0.12.x
Uses Groq via OpenAI-compatible endpoint.

Model note: llama-3.1-70b-versatile works but llama-3.3-70b-versatile is
more reliable for structured browser actions. Both use the same free Groq key.
"""
import asyncio
import os
from pydantic import ConfigDict
from langchain_openai import ChatOpenAI
from dotenv import load_dotenv

load_dotenv()

PANEL_URL = os.getenv("PANEL_URL", "http://localhost:8000")
# llama-3.3-70b-versatile handles structured outputs better than 3.1 for browser-use
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

SYSTEM_CONTEXT = f"""
You are an IT support agent with access to a web-based IT admin panel at {PANEL_URL}.

Panel pages:
- Dashboard:   {PANEL_URL}/           (stats and audit log)
- Users:       {PANEL_URL}/users      (table of users; each row has: Reset Password, Activate/Deactivate, Delete buttons)
- Create user: {PANEL_URL}/users/create  (form: Full Name, Email Address, Role dropdown, "Create User" button)
- Licenses:    {PANEL_URL}/licenses   (assign or revoke licenses)

Rules:
1. Always start by navigating to the relevant page.
2. Click buttons and fill forms exactly like a human would — no shortcuts.
3. After each action, read the page to confirm it succeeded (look for a green message).
4. For "check if user exists" tasks, go to {PANEL_URL}/users and scan the email column.
5. Complete ALL steps before reporting back.
6. Return a plain-English summary of every action taken and its result.
"""


class GroqLLM(ChatOpenAI):
    """
    ChatOpenAI pointed at Groq's OpenAI-compatible endpoint.
    extra='allow' lets browser-use monkey-patch ainvoke for token tracking.
    provider field satisfies browser-use's internal llm.provider check.
    """
    model_config = ConfigDict(arbitrary_types_allowed=True, extra="allow")
    provider: str = "openai"


def _make_llm() -> GroqLLM:
    return GroqLLM(
        model=GROQ_MODEL,
        base_url="https://api.groq.com/openai/v1",
        api_key=os.environ["GROQ_API_KEY"],
        temperature=0,
        max_tokens=4096,
    )


def _make_browser_config():
    """Return a BrowserConfig/BrowserProfile for headless=True, works across versions."""
    try:
        from browser_use import BrowserProfile
        return BrowserProfile(headless=True, disable_security=True)
    except ImportError:
        pass
    try:
        from browser_use.browser.browser import BrowserConfig  # type: ignore
        return BrowserConfig(headless=True, disable_security=True)
    except ImportError:
        pass
    return None


async def run_agent(task: str, headless: bool = True) -> str:
    """Run the IT agent for a given natural-language task. Returns result string."""
    from browser_use import Agent

    llm = _make_llm()

    full_task = f"""{SYSTEM_CONTEXT}

=== IT SUPPORT REQUEST ===
{task}

Complete this request now. Navigate the panel, perform all necessary actions, and confirm the outcome.
"""

    # browser-use 0.12.x: pass browser config directly to Agent; no Browser() needed
    kwargs: dict = {"task": full_task, "llm": llm, "max_actions_per_step": 6}

    if headless:
        cfg = _make_browser_config()
        if cfg is not None:
            # Try browser_profile= first (0.12.x), then browser_config=
            try:
                test_agent = Agent(browser_profile=cfg, **kwargs)
                agent = test_agent
            except TypeError:
                try:
                    agent = Agent(browser_config=cfg, **kwargs)
                except TypeError:
                    agent = Agent(**kwargs)
        else:
            agent = Agent(**kwargs)
    else:
        # Non-headless: let browser-use use its defaults (opens visible window)
        agent = Agent(**kwargs)

    result = await agent.run(max_steps=25)
    return str(result)


EXAMPLE_TASKS = {
    "reset_password": "Reset the password for bob@company.com",
    "create_user":    "Create a new user: email=newdev@company.com, name='Dev User', role=user",
    "assign_license": "Assign a Microsoft 365 license to bob@company.com",
    "conditional": (
        "Check if newperson@company.com exists in the users list. "
        "If they do not exist, create them: name='New Person', role=user. "
        "Then assign them a Slack Pro license."
    ),
    "full_onboard": (
        "Onboard sam@company.com: name='Sam Taylor', role=user. "
        "First check if the user already exists. If not, create them. "
        "Then assign both Microsoft 365 and Slack Pro licenses. "
        "Confirm each action succeeded."
    ),
}


if __name__ == "__main__":
    import sys
    task_key = sys.argv[1] if len(sys.argv) > 1 else "reset_password"
    task = EXAMPLE_TASKS.get(task_key, task_key)
    result = asyncio.run(run_agent(task, headless=False))
    print("\n=== AGENT RESULT ===")
    print(result)

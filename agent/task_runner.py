"""
CLI entry point to run the IT agent from the command line.

Usage examples:
  python task_runner.py "reset password for bob@company.com"
  python task_runner.py "create user john@company.com name 'John Doe' role user"
  python task_runner.py --show "assign GitHub Teams license to alice@company.com"
  python task_runner.py "check if ghost@company.com exists, if not create them, then assign slack license"
"""
import asyncio
import argparse
import sys
import os

# Allow running from project root or agent/ folder
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from agent.it_agent import run_agent, EXAMPLE_TASKS


def parse_args():
    p = argparse.ArgumentParser(description="IT Support Agent CLI")
    p.add_argument("task", nargs="?", help="Natural language task description")
    p.add_argument("--task",  "-t", dest="task_flag", help="Task (alternative to positional arg)")
    p.add_argument("--show",  "-s", action="store_true", help="Show browser window (non-headless, good for debugging)")
    p.add_argument("--panel", "-p", default=None, help="Override admin panel URL")
    p.add_argument("--example", "-e", choices=list(EXAMPLE_TASKS.keys()), help="Run a built-in example task")
    return p.parse_args()


async def main():
    args = parse_args()

    # Determine task
    if args.example:
        task = EXAMPLE_TASKS[args.example]
        print(f"Running example: {args.example}")
    else:
        task = args.task or args.task_flag

    if not task:
        print("IT Support Agent - run any IT task in natural language\n")
        print("Usage:")
        print('  python task_runner.py "reset password for bob@company.com"')
        print('  python task_runner.py "create user jane@company.com name Jane Doe role admin"')
        print('  python task_runner.py "assign Microsoft 365 to alice@company.com"')
        print('  python task_runner.py "check if newuser@company.com exists, if not create them"')
        print("\nOptions:")
        print("  --show       show the browser window while running")
        print("  --panel URL  use a different admin panel URL")
        print(f"  --example    run a built-in example: {list(EXAMPLE_TASKS.keys())}")
        sys.exit(0)

    # Override panel URL if given
    if args.panel:
        os.environ["PANEL_URL"] = args.panel

    print(f"\nIT Agent starting...")
    print(f"Task  : {task}")
    print(f"Panel : {os.getenv('PANEL_URL', 'http://localhost:8000')}")
    print(f"Mode  : {'visible browser' if args.show else 'headless'}")
    print("-" * 60)

    result = await run_agent(task, headless=not args.show)

    print("\nCOMPLETED")
    print("=" * 60)
    print(result)
    print("=" * 60)
    return result


if __name__ == "__main__":
    asyncio.run(main())

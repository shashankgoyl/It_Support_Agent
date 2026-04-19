from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
import uuid, os
from datetime import datetime

app = FastAPI(title="IT Admin Panel")
BASE_DIR = os.path.dirname(__file__)
templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "templates"))

# ── In-memory database ─────────────────────────────────────────────────────────
users_db: list[dict] = [
    {"id": "u1", "email": "alice@company.com",   "name": "Alice Smith",   "role": "admin", "active": True},
    {"id": "u2", "email": "bob@company.com",      "name": "Bob Jones",     "role": "user",  "active": True},
    {"id": "u3", "email": "charlie@company.com",  "name": "Charlie Brown", "role": "user",  "active": False},
]

licenses_db: dict = {
    "microsoft365": {"name": "Microsoft 365", "total": 10, "assigned": ["alice@company.com"]},
    "slack_pro":    {"name": "Slack Pro",      "total": 20, "assigned": []},
    "github":       {"name": "GitHub Teams",   "total": 5,  "assigned": []},
}

audit_log: list[dict] = []

def log(action: str, detail: str):
    audit_log.insert(0, {
        "ts": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "action": action,
        "detail": detail,
    })
    if len(audit_log) > 100:
        audit_log.pop()

def find_user(email: str):
    return next((u for u in users_db if u["email"].lower() == email.lower()), None)

# ── Routes ─────────────────────────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request):
    active = sum(1 for u in users_db if u["active"])
    total_lic = sum(v["total"] for v in licenses_db.values())
    used_lic  = sum(len(v["assigned"]) for v in licenses_db.values())
    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={
            "total_users": len(users_db),
            "active_users": active,
            "total_licenses": total_lic,
            "used_licenses": used_lic,
            "audit_log": audit_log[:10],
        },
    )

# ── Users ──────────────────────────────────────────────────────────────────────

@app.get("/users", response_class=HTMLResponse)
async def list_users(request: Request, msg: str = ""):
    return templates.TemplateResponse(
        request=request,
        name="users.html",
        context={"users": users_db, "msg": msg},
    )

@app.get("/users/create", response_class=HTMLResponse)
async def create_user_form(request: Request, msg: str = ""):
    return templates.TemplateResponse(
        request=request,
        name="create_user.html",
        context={"msg": msg},
    )

@app.post("/users/create")
async def create_user(
    email: str = Form(...),
    name:  str = Form(...),
    role:  str = Form("user"),
):
    if find_user(email):
        return RedirectResponse(f"/users/create?msg=User+{email}+already+exists", status_code=303)
    new_user = {"id": str(uuid.uuid4())[:8], "email": email, "name": name, "role": role, "active": True}
    users_db.append(new_user)
    log("CREATE_USER", f"Created {name} <{email}> role={role}")
    return RedirectResponse(f"/users?msg=User+{email}+created+successfully", status_code=303)

@app.post("/users/{uid}/reset-password")
async def reset_password(uid: str):
    user = next((u for u in users_db if u["id"] == uid), None)
    if not user:
        return RedirectResponse("/users?msg=User+not+found", status_code=303)
    new_pw = "TempPass_" + str(uuid.uuid4())[:6].upper()
    log("RESET_PASSWORD", f"Password reset for {user['email']} -> new temp password: {new_pw}")
    return RedirectResponse(f"/users?msg=Password+reset+for+{user['email']}+new+temp+pw%3A+{new_pw}", status_code=303)

@app.post("/users/{uid}/toggle")
async def toggle_user(uid: str):
    user = next((u for u in users_db if u["id"] == uid), None)
    if not user:
        return RedirectResponse("/users?msg=User+not+found", status_code=303)
    user["active"] = not user["active"]
    state = "activated" if user["active"] else "deactivated"
    log("TOGGLE_USER", f"{user['email']} {state}")
    return RedirectResponse(f"/users?msg=User+{user['email']}+{state}", status_code=303)

@app.post("/users/{uid}/delete")
async def delete_user(uid: str):
    global users_db
    user = next((u for u in users_db if u["id"] == uid), None)
    if not user:
        return RedirectResponse("/users?msg=User+not+found", status_code=303)
    for lic in licenses_db.values():
        if user["email"] in lic["assigned"]:
            lic["assigned"].remove(user["email"])
    users_db = [u for u in users_db if u["id"] != uid]
    log("DELETE_USER", f"Deleted {user['email']}")
    return RedirectResponse(f"/users?msg=User+{user['email']}+deleted", status_code=303)

# ── Licenses ───────────────────────────────────────────────────────────────────

@app.get("/licenses", response_class=HTMLResponse)
async def licenses_page(request: Request, msg: str = ""):
    return templates.TemplateResponse(
        request=request,
        name="licenses.html",
        context={
            "licenses": licenses_db,
            "users": [u for u in users_db if u["active"]],
            "msg": msg,
        },
    )

@app.post("/licenses/assign")
async def assign_license(
    email:      str = Form(...),
    license_id: str = Form(...),
):
    if license_id not in licenses_db:
        return RedirectResponse("/licenses?msg=Unknown+license", status_code=303)
    lic = licenses_db[license_id]
    if email in lic["assigned"]:
        return RedirectResponse(f"/licenses?msg={email}+already+has+{lic['name']}", status_code=303)
    if len(lic["assigned"]) >= lic["total"]:
        return RedirectResponse(f"/licenses?msg=No+seats+left+for+{lic['name']}", status_code=303)
    lic["assigned"].append(email)
    log("ASSIGN_LICENSE", f"Assigned {lic['name']} to {email}")
    return RedirectResponse(f"/licenses?msg=Assigned+{lic['name']}+to+{email}", status_code=303)

@app.post("/licenses/revoke")
async def revoke_license(
    email:      str = Form(...),
    license_id: str = Form(...),
):
    if license_id not in licenses_db:
        return RedirectResponse("/licenses?msg=Unknown+license", status_code=303)
    lic = licenses_db[license_id]
    if email not in lic["assigned"]:
        return RedirectResponse(f"/licenses?msg={email}+does+not+have+{lic['name']}", status_code=303)
    lic["assigned"].remove(email)
    log("REVOKE_LICENSE", f"Revoked {lic['name']} from {email}")
    return RedirectResponse(f"/licenses?msg=Revoked+{lic['name']}+from+{email}", status_code=303)

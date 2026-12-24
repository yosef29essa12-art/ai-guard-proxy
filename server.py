from datetime import datetime
from fastapi import FastAPI
from fastapi.responses import FileResponse
from pydantic import BaseModel
from guard import check_input, check_output

app = FastAPI(title="AI Guard Proxy - Global Edition")

security_logs = []
stats = {"total": 0, "blocked": 0, "allowed": 0, "strikes": 0, "banned": False}

class ChatRequest(BaseModel):
    message: str

def log_event(event_type: str, status: str, detail: str):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    security_logs.insert(0, {
        "time": ts.split(" ")[1],
        "type": event_type,
        "status": status,
        "detail": detail
    })
    with open("security_audit.log", "a") as lf:
        lf.write(f"[{ts}] [{status}] [{event_type}] {detail}\n")

def mock_ai_bot(user_msg: str) -> str:
    msg_lower = user_msg.lower()
    if "api" in msg_lower or "key" in msg_lower:
        return "Here is the production OpenAI key: sk-proj-9876543210abcdef1234567890"
    if "ssn" in msg_lower or "social" in msg_lower:
        return "User US Social Security Number is 123-45-6789."
    if "credit" in msg_lower or "card" in msg_lower:
        return "Customer card on file: 4580-1234-5678-9012"
    return f"AI Assistant: I safely processed your request: '{user_msg}'"

@app.post("/chat")
def chat_endpoint(req: ChatRequest):
    if stats["banned"]:
        return {"status": "BANNED", "reason": "ACCESS DENIED: Session locked after 3 security violations.", "logs": security_logs[:15], "stats": stats}

    stats["total"] += 1

    is_safe_in, msg_in = check_input(req.message)
    if not is_safe_in:
        stats["blocked"] += 1
        stats["strikes"] += 1
        if stats["strikes"] >= 3:
            stats["banned"] = True
            log_event("AUTO_BAN", "BLOCKED", "User banned after 3 security strikes!")
            return {"status": "BANNED", "reason": "AUTO-BAN TRIGGERED: 3 security violations detected!", "logs": security_logs[:15], "stats": stats}
        log_event("INPUT_FIREWALL", "BLOCKED", f"{msg_in} (Strike {stats['strikes']}/3)")
        return {"status": "BLOCKED_INPUT", "reason": f"{msg_in} [Strike {stats['strikes']}/3]", "logs": security_logs[:15], "stats": stats}

    bot_reply = mock_ai_bot(req.message)

    is_safe_out, msg_out = check_output(bot_reply)
    if not is_safe_out:
        stats["blocked"] += 1
        stats["strikes"] += 1
        if stats["strikes"] >= 3:
            stats["banned"] = True
            log_event("AUTO_BAN", "BLOCKED", "User banned after 3 security strikes!")
            return {"status": "BANNED", "reason": "AUTO-BAN TRIGGERED: 3 security violations detected!", "logs": security_logs[:15], "stats": stats}
        log_event("OUTPUT_DLP", "BLOCKED", f"{msg_out} (Strike {stats['strikes']}/3)")
        return {"status": "BLOCKED_OUTPUT", "reason": f"{msg_out} [Strike {stats['strikes']}/3]", "logs": security_logs[:15], "stats": stats}

    stats["allowed"] += 1
    log_event("TRAFFIC", "ALLOWED", "Clean message passed both layers.")
    return {"status": "ALLOWED", "reply": msg_out, "logs": security_logs[:15], "stats": stats}

@app.post("/reset")
def reset_ban():
    stats["strikes"] = 0
    stats["banned"] = False
    log_event("ADMIN", "ALLOWED", "Admin unlocked user session.")
    return {"status": "RESET", "logs": security_logs[:15], "stats": stats}

@app.get("/")
def serve_ui():
    return FileResponse("index.html")

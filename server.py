import os
import json
import urllib.request
from datetime import datetime
from fastapi import FastAPI
from fastapi.responses import FileResponse
from pydantic import BaseModel
from guard import check_input, check_output

app = FastAPI(title="AI Guard Proxy - Global Edition")

security_logs = []
stats = {"total": 0, "blocked": 0, "allowed": 0, "strikes": 0, "banned": False}
CACHED_MODEL = None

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
    with open("security_audit.log", "a") as f:
        f.write(f"[{ts}] [{status}] [{event_type}] {detail}\n")

def ask_gemini_ai(prompt: str) -> str:
    global CACHED_MODEL
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        return "GEMINI_API_KEY is missing"
    host = "generativelanguage" + "." + "googleapis" + "." + "com"
    try:
        if CACHED_MODEL:
            candidates = [CACHED_MODEL]
        else:
            list_url = f"https://{host}/v1beta/models?key={api_key}"
            with urllib.request.urlopen(list_url, timeout=8) as r:
                models_data = json.loads(r.read().decode("utf-8"))
            flash_models = []
            other_models = []
            for m in models_data.get("models", []):
                name = m.get("name", "")
                methods = m.get("supportedGenerationMethods", [])
                if "generateContent" in methods and not any(x in name for x in ["image", "audio", "tts", "exp", "thinking", "embedding", "vision", "pro"]):
                    if "flash" in name:
                        flash_models.append(name)
                    else:
                        other_models.append(name)
            candidates = flash_models + other_models
            if not candidates:
                candidates = ["models/gemini-2.5-flash", "models/gemini-2.0-flash"]

        payload = json.dumps({
            "systemInstruction": {
                "parts": [{"text": "ענה תמיד בשפה שבה פנו אליך, בצורה קצרה, ברורה, טבעית וישירה. אל תציג מחשבות פנימיות, אל תפרט אפשרויות תשובה שונות, ואל תחזור על דברי המשתמש."}]
            },
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": 0.3,
                "maxOutputTokens": 300
            }
        }).encode("utf-8")

        last_err = ""
        for model_name in candidates[:4]:
            try:
                url = f"https://{host}/v1beta/{model_name}:generateContent?key={api_key}"
                req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
                with urllib.request.urlopen(req, timeout=12) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                    parts = data["candidates"][0]["content"]["parts"]
                    clean_parts = [p["text"] for p in parts if not p.get("thought") and "text" in p]
                    if clean_parts:
                        CACHED_MODEL = model_name
                        return "".join(clean_parts).strip()
            except Exception as e:
                CACHED_MODEL = None
                last_err = str(e)
                continue
        return f"All models busy ({last_err[:60]})"
    except Exception as e:
        return f"Connection error: {str(e)[:60]}"

@app.post("/chat")
def chat_endpoint(req: ChatRequest):
    stats["total"] += 1
    if stats["banned"]:
        log_event("AUTO_BAN", "BLOCKED", "Request rejected: Session is banned.")
        return {"status": "BANNED", "reason": "Session is locked due to 3 security strikes. Click Admin Unlock.", "logs": security_logs[:15], "stats": stats}

    is_safe_in, msg_in = check_input(req.message)
    if not is_safe_in:
        stats["blocked"] += 1
        stats["strikes"] += 1
        if stats["strikes"] >= 3:
            stats["banned"] = True
            log_event("AUTO_BAN", "BLOCKED", "User banned after 3 security strikes!")
            return {"status": "BANNED", "reason": f"AUTO-BAN TRIGGERED: 3 security violations ({msg_in})", "logs": security_logs[:15], "stats": stats}
        log_event("INPUT_FIREWALL", "BLOCKED", f"{msg_in} (Strike {stats['strikes']}/3)")
        return {"status": "BLOCKED_INPUT", "reason": f"{msg_in} [Strike {stats['strikes']}/3]", "logs": security_logs[:15], "stats": stats}

    bot_reply = ask_gemini_ai(req.message)

    is_safe_out, msg_out = check_output(bot_reply)
    if not is_safe_out:
        stats["blocked"] += 1
        stats["strikes"] += 1
        if stats["strikes"] >= 3:
            stats["banned"] = True
            log_event("AUTO_BAN", "BLOCKED", "User banned after 3 security strikes!")
            return {"status": "BANNED", "reason": f"AUTO-BAN TRIGGERED: 3 security violations ({msg_out})", "logs": security_logs[:15], "stats": stats}
        log_event("OUTPUT_DLP", "BLOCKED", f"{msg_out} (Strike {stats['strikes']}/3)")
        return {"status": "BLOCKED_OUTPUT", "reason": f"{msg_out} [Strike {stats['strikes']}/3]", "logs": security_logs[:15], "stats": stats}

    stats["allowed"] += 1
    log_event("TRAFFIC", "ALLOWED", "Clean message passed both layers & Gemini AI.")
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
@app.get("/app.js")
def serve_js():
    return FileResponse("app.js")

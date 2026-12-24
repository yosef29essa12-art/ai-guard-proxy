import os
import json
import time
import secrets
import urllib.request
from datetime import datetime
from typing import Optional
from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
from guard import check_input, check_output

app = FastAPI(title="AI Guard Proxy - Global Edition")

security_logs = []
stats = {"total": 0, "blocked": 0, "allowed": 0, "strikes": 0, "banned": False}
CACHED_MODEL = None

KEYS_FILE = "api_keys.json"
DEFAULT_KEYS = {
    "agp_master_2026": {"plan": "pro", "expires_at": None},
    "agp_pro_vip2026": {"plan": "pro", "expires_at": None}
}

def load_keys():
    if os.path.exists(KEYS_FILE):
        try:
            with open(KEYS_FILE, "r") as f:
                data = json.load(f)
                data.update(DEFAULT_KEYS)
                return data
        except Exception:
            pass
    return dict(DEFAULT_KEYS)

def save_keys(keys_data):
    with open(KEYS_FILE, "w") as f:
        json.dump(keys_data, f)

API_KEYS = load_keys()

class ChatRequest(BaseModel):
    message: str

class TrialRequest(BaseModel):
    email: Optional[str] = "guest"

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
                candidates = ["models/gemini-2.0-flash", "models/gemini-2.0-flash"]

        payload = json.dumps({
            "systemInstruction": {
                "parts": [{"text": "אתה עוזר אבטחת המידע של מערכת AI Guard Proxy. ענה תמיד בשפה שבה פנו אליך, במשפט אחד או שניים קצרים, ברורים ומקצועיים."}]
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

@app.post("/api/trial")
def create_trial(req: TrialRequest):
    new_key = "agp_trial_" + secrets.token_hex(6)
    expires_at = time.time() + (24 * 3600)  # 24 hours exact
    API_KEYS[new_key] = {"plan": "24h-trial", "email": req.email, "expires_at": expires_at}
    save_keys(API_KEYS)
    log_event("TRIAL_KEY", "ALLOWED", f"New 24h trial key issued: {new_key[:14]}...")
    return {"api_key": new_key, "expires_in_hours": 24}

@app.post("/chat")
def chat_endpoint(
    req: ChatRequest,
    x_api_key: Optional[str] = Header(default=None),
    referer: Optional[str] = Header(default=None)
):
    is_internal_sandbox = referer and "ai-guard-proxy.onrender.com" in referer

    if not is_internal_sandbox:
        if not x_api_key or x_api_key not in API_KEYS:
            log_event("AUTH", "BLOCKED", "External request rejected: Missing or invalid API Key.")
            raise HTTPException(status_code=401, detail="Invalid or missing x-api-key header. Get a 24h free trial key at ai-guard-proxy.onrender.com")
        key_info = API_KEYS[x_api_key]
        if key_info.get("expires_at") and time.time() > key_info["expires_at"]:
            log_event("AUTH", "BLOCKED", f"Expired 24h trial key rejected: {x_api_key[:14]}...")
            raise HTTPException(status_code=403, detail="Your 24-hour free trial has expired. Please upgrade to Standard or Pro.")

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

# AI Guard Proxy - Global Security Firewall

A real-time security proxy and Data Loss Prevention (DLP) firewall designed to protect Large Language Models (LLMs) and AI applications from Prompt Injection attacks and sensitive data leaks.

## Key Features
- **Input Firewall (Prompt Injection Detection):** Blocks jailbreak attempts, system prompt extraction, and malicious overrides in real time.
- **Global Output DLP:** Detects and prevents leakage of sensitive international data including OpenAI/AWS API keys, Credit Cards, US SSNs, IBANs, Emails, and National IDs.
- **Automated Intrusion Prevention (Auto-Ban):** Automatically locks sessions after 3 consecutive security violations, with an Admin Unlock mechanism.
- **Live Security Dashboard & Audit Logging:** Real-time web interface with live metrics and persistent disk logging (`security_audit.log`).

## Quick Start
```bash
pip install fastapi uvicorn
python3 -m uvicorn server:app --reload
```
Open `http://127.0.0.1:8000` in your browser.

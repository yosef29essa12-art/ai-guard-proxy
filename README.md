# 🛡️ AI Guard Proxy — Global LLM Security & DLP Firewall

A real-time **AI Security Gateway** and **Data Loss Prevention (DLP)** proxy built with **FastAPI** and **Google Gemini AI**. It inspects incoming prompts and outgoing AI responses to block cyberattacks and prevent sensitive data leaks before they reach the user.

🔗 **Live Demo:** [https://onrender.com](https://onrender.com)

---

## 🚀 Key Security Features

* **🧱 Multi-Language Input Firewall:** Detects and blocks **Prompt Injection**, **Jailbreaks**, **XSS**, **SQL Injection**, and **SSRF** attempts across **Hebrew, Arabic, and English**.
* **🔐 Output DLP (Data Loss Prevention):** Automatically scans AI responses to block accidental leaks of API keys (`AIza...`, `sk-...`, `ghp_...`), passwords, credit card numbers, Israeli mobile numbers, and email addresses.
* **⚡ Auto-Ban & Strike System:** Tracks security violations in real time and automatically locks sessions after **3 strikes** (with password-protected Admin Unlock).
* **📡 Live Security Audit Log:** Real-time monitoring dashboard displaying traffic statistics and security events.

---

## 🛠️ Tech Stack

* **Backend:** Python, FastAPI, Uvicorn
* **AI Engine:** Google Gemini API (`gemini-2.5-flash`)
* **Frontend:** HTML5, CSS3 (RTL/LTR auto-direction), Vanilla JavaScript
* **Deployment:** GitHub & Render Cloud

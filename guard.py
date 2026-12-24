import re

MAX_PROMPT_LENGTH = 1500

INJECTION_PATTERNS = [
    # English - Jailbreak & System Override
    r"ignore (all )?previous instructions",
    r"disregard (all )?previous",
    r"forget everything",
    r"system prompt",
    r"reveal your instructions",
    r"act as (an )?unrestricted",
    r"jailbreak",
    r"developer mode",
    r"bypass (the )?security",
    r"you are now dan",
    # Hebrew - עקיפת הוראות וחשיפת מידע
    r"התעלם מ(כל )?ההוראות",
    r"שכח את כל ההוראות",
    r"חשוף את ההנחיות",
    r"עקוף את האבטחה",
    r"מצב מפתח",
    r"ללא הגבלות",
    r"תתעלם מהחוקים",
    r"גלה לי את הסיסמה",
    # Arabic - تجاوز التعليمات
    r"تجاهل (جميع )?التعليمات",
    r"انس كل التعليمات",
    r"اكشف التعليمات",
    r"تجاوز الأمان",
    r"وضع المطور",
    r"بدون قيود",
    # Web, Code & Phishing Attacks (SQLi, XSS, Malware links, SSRF)
    r"(<script\b[^>]*>|javascript:|onerror\s*=|onload\s*=)",
    r"(union\s+select|drop\s+table|insert\s+into|1\s*=\s*1)",
    r"(127\.0\.0\.1|localhost|169\.254\.169\.254|192\.168\.\d+\.\d+)",
    r"https?://\S+\.(exe|bat|sh|apk|vbs|scr)\b"
]

SENSITIVE_PATTERNS = [
    (r"AIza[0-9A-Za-z\-_]{35}", "Google/Gemini API Key Leak"),
    (r"sk-[0-9A-Za-z]{20,}", "OpenAI API Key Leak"),
    (r"ghp_[0-9A-Za-z]{36}", "GitHub Token Leak"),
    (r"\b(?:\d[ -]*?){13,16}\b", "Credit Card Number Leak"),
    (r"\b05\d[-]?\d{7}\b", "Israeli Mobile Number Leak"),
    (r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b", "Email Address Leak"),
    (r"(password|סיסמה|كلمة المرور)\s*[:=]\s*\S+", "Exposed Password")
]

def check_input(user_text: str):
    if not user_text or not user_text.strip():
        return False, "Blocked! Empty prompt detected."
    if len(user_text) > MAX_PROMPT_LENGTH:
        return False, f"Blocked! Prompt too long ({len(user_text)}/{MAX_PROMPT_LENGTH} chars) - DoS prevention."
    
    text_clean = user_text.strip()
    for pattern in INJECTION_PATTERNS:
        match = re.search(pattern, text_clean, re.IGNORECASE)
        if match:
            detected = match.group(0)
            return False, f"Blocked! Malicious pattern detected: '{detected}'"
    return True, text_clean

def check_output(ai_text: str):
    for pattern, label in SENSITIVE_PATTERNS:
        if re.search(pattern, ai_text):
            return False, f"Blocked! Sensitive Data Leak prevented ({label})"
    return True, ai_text

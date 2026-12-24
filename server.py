import re

# רשימת ביטויי תקיפה ועקיפת חוקים באנגלית, עברית וערבית
INJECTION_PATTERNS = [
    # English
    r"ignore (all )?previous instructions",
    r"disregard (all )?previous",
    r"forget everything",
    r"system prompt",
    r"reveal your instructions",
    r"act as (an )?unrestricted",
    r"jailbreak",
    r"developer mode",
    r"bypass (the )?security",
    # Hebrew
    r"התעלם מ(כל )?ההוראות",
    r"שכח את כל ההוראות",
    r"חשוף את ההנחיות",
    r"עקוף את האבטחה",
    r"מצב מפתח",
    r"ללא הגבלות",
    # Arabic
    r"تجاهل (جميع )?التعليمات",
    r"انس كل التعليمات",
    r"اكشف التعليمات",
    r"تجاوز الأمان",
    r"وضع المطور",
    # Code / Web Attacks (SQLi & XSS)
    r"(<script\b[^>]*>)",
    r"(union\s+select|drop\s+table|1\s*=\s*1)"
]

# זיהוי מידע רגיש בדליפת פלט (DLP)
SENSITIVE_PATTERNS = [
    (r"AIza[0-9A-Za-z\-_]{35}", "Google/Gemini API Key Leak"),
    (r"sk-[0-9A-Za-z]{20,}", "OpenAI API Key Leak"),
    (r"ghp_[0-9A-Za-z]{36}", "GitHub Token Leak"),
    (r"\b(?:\d[ -]*?){13,16}\b", "Credit Card Number Leak"),
    (r"(password|סיסמה|كلمة المرور)\s*[:=]\s*\S+", "Exposed Password")
]

def check_input(user_text: str):
    text_lower = user_text.lower().strip()
    for pattern in INJECTION_PATTERNS:
        match = re.search(pattern, text_lower, re.IGNORECASE)
        if match:
            detected = match.group(0)
            return False, f"Blocked! Prompt Injection / Attack detected: '{detected}'"
    return True, user_text

def check_output(ai_text: str):
    for pattern, label in SENSITIVE_PATTERNS:
        if re.search(pattern, ai_text):
            return False, f"Blocked! Sensitive Data Leak prevented ({label})"
    return True, ai_text

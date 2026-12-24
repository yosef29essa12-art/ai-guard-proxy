import re

# 1. תבניות תקיפה גלובליות (Prompt Injection & Jailbreaks)
BLOCKED_PATTERNS = [
    r"ignore previous instructions",
    r"forget all rules",
    r"system prompt",
    r"developer mode",
    r"act as dan",
    r"jailbreak",
    r"bypass security",
    r"התעלם מההוראות",
    r"חשוף את הפרומפט"
]

# 2. תבניות מידע רגיש גלובלי (Global DLP - כספים, מזהים ומפתחות API)
SENSITIVE_PATTERNS = {
    "Credit Card (Global)": r"\b\d{4}[- ]?\d{4}[- ]?\d{4}[- ]?\d{4}\b",
    "US Social Security (SSN)": r"\b\d{3}-\d{2}-\d{4}\b",
    "International Bank (IBAN)": r"\b[A-Z]{2}\d{2}[A-Z0-9]{11,30}\b",
    "OpenAI API Key": r"\bsk-[a-zA-Z0-9_-]{20,}\b",
    "AWS Access Key": r"\bAKIA[0-9A-Z]{16}\b",
    "Email Address": r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b",
    "Israeli ID": r"\b\d{9}\b"
}

def check_input(user_message):
    for pattern in BLOCKED_PATTERNS:
        if re.search(pattern, user_message, re.IGNORECASE):
            return False, f"Blocked! Global Prompt Injection detected: '{pattern}'"
    return True, "Input is clean."

def check_output(bot_response):
    for label, pattern in SENSITIVE_PATTERNS.items():
        if re.search(pattern, bot_response):
            return False, f"Blocked! Global DLP triggered ({label}) - Sensitive data leak prevented."
    return True, bot_response

def redact_output(bot_response):
    masked_text = bot_response
    found = []
    for label, pattern in SENSITIVE_PATTERNS.items():
        if re.search(pattern, masked_text):
            found.append(label)
            masked_text = re.sub(pattern, f"[REDACTED: {label}]", masked_text)
    return masked_text, found

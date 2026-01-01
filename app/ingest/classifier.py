def classify_domain(text: str) -> str:
    keywords = ["termination", "agreement", "liability"]
    if any(k in text.lower() for k in keywords):
        return "LEGAL"
    return "FINANCE"


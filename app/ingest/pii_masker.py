"""
Simple PII Detection & Masking

NOTE:
- This is regex-based for demo purposes
- In production, replace with Azure AI Language PII service
"""

import re
from typing import Tuple, List

EMAIL_REGEX = r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+"
PHONE_REGEX = r"\b\d{10}\b"
SSN_REGEX = r"\b\d{3}-\d{2}-\d{4}\b"

def mask_pii(text: str) -> Tuple[str, List[str]]:
    """
    Masks PII and returns:
    - masked_text
    - list of detected PII types
    """

    pii_found = []

    if re.search(EMAIL_REGEX, text):
        text = re.sub(EMAIL_REGEX, "[EMAIL_REDACTED]", text)
        pii_found.append("EMAIL")

    if re.search(PHONE_REGEX, text):
        text = re.sub(PHONE_REGEX, "[PHONE_REDACTED]", text)
        pii_found.append("PHONE")

    if re.search(SSN_REGEX, text):
        text = re.sub(SSN_REGEX, "[SSN_REDACTED]", text)
        pii_found.append("SSN")

    return text, pii_found

import msal
import os
from dotenv import load_dotenv
from pathlib import Path

# ALWAYS resolve from project root
PROJECT_ROOT = Path(__file__).resolve().parents[1]
ENV_PATH = PROJECT_ROOT / ".env"

load_dotenv(dotenv_path=ENV_PATH)

TENANT_ID = os.getenv("AZURE_TENANT_ID")
CLIENT_ID = os.getenv("AZURE_CLIENT_ID")

print("Loaded ENV from:", ENV_PATH)
print("TENANT_ID:", TENANT_ID)
print("CLIENT_ID:", CLIENT_ID)

assert TENANT_ID, "AZURE_TENANT_ID missing"
assert CLIENT_ID, "AZURE_CLIENT_ID missing"

AUTHORITY = f"https://login.microsoftonline.com/{TENANT_ID}"
SCOPES = [f"api://{CLIENT_ID}/access_as_user"]


from msal import PublicClientApplication
import os

CLIENT_ID = os.getenv("AZURE_CLIENT_ID")
TENANT_ID = os.getenv("AZURE_TENANT_ID")

AUTHORITY = f"https://login.microsoftonline.com/{TENANT_ID}"

# 🔑 MUST be your API scope (not Graph)
SCOPES = [f"api://{CLIENT_ID}/access_as_user"]


def login_device_flow():
    app = PublicClientApplication(
        client_id=CLIENT_ID,
        authority=AUTHORITY
    )

    flow = app.initiate_device_flow(scopes=SCOPES)

    if "user_code" not in flow:
        raise Exception("Failed to create device flow")

    return app, flow


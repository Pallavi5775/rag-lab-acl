import os
from azure.identity import DefaultAzureCredential
from azure.keyvault.secrets import SecretClient

USE_KEY_VAULT = os.getenv("USE_KEY_VAULT", "false").lower() == "true"
KEY_VAULT_URL = os.getenv("KEY_VAULT_URL")

_credential = None
_secret_client = None

def _init_kv():
    global _credential, _secret_client
    if not _credential:
        _credential = DefaultAzureCredential()
        _secret_client = SecretClient(
            vault_url=KEY_VAULT_URL,
            credential=_credential
        )

def get_secret(name: str) -> str:
    if USE_KEY_VAULT:
        _init_kv()
        return _secret_client.get_secret(name).value
    return os.getenv(name)

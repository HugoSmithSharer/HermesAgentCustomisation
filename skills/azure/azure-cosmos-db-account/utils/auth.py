from __future__ import annotations

import os
from typing import Dict


ARM_SCOPE = "https://management.azure.com/.default"
REQUIRED_ENV_VARS = ("AZURE_TENANT_ID", "AZURE_CLIENT_ID", "AZURE_CLIENT_SECRET")


def validate_auth_environment() -> None:
    missing = [name for name in REQUIRED_ENV_VARS if not os.getenv(name)]
    if missing:
        joined = ", ".join(missing)
        raise EnvironmentError(
            f"Missing Azure authentication environment variables: {joined}"
        )


def get_access_token() -> str:
    validate_auth_environment()

    try:
        from azure.identity import EnvironmentCredential
    except ImportError as exc:
        raise RuntimeError(
            "azure-identity is required to authenticate this skill. Install dependencies from requirements.txt."
        ) from exc

    credential = EnvironmentCredential()
    return credential.get_token(ARM_SCOPE).token


def build_headers() -> Dict[str, str]:
    return {
        "Authorization": f"Bearer {get_access_token()}",
        "Content-Type": "application/json",
        "Accept": "application/json",
    }

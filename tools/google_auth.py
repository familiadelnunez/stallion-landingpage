"""Shared Google OAuth helper for tools that write to Sheets/Slides/Drive.

Usage in another tool:
    from google_auth import get_credentials
    creds = get_credentials()
    service = build("sheets", "v4", credentials=creds)
"""

import os.path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/presentations",
    "https://www.googleapis.com/auth/drive.file",
    "https://www.googleapis.com/auth/gmail.send",
]

CREDENTIALS_PATH = "credentials.json"
TOKEN_PATH = "token.json"


def get_credentials() -> Credentials:
    """Return valid user credentials, running the OAuth flow on first use."""
    creds = None
    if os.path.exists(TOKEN_PATH):
        creds = Credentials.from_authorized_user_file(TOKEN_PATH, SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not os.path.exists(CREDENTIALS_PATH):
                raise FileNotFoundError(
                    f"{CREDENTIALS_PATH} not found. See workflows/google_auth_setup.md "
                    "for how to create OAuth client credentials in Google Cloud Console."
                )
            flow = InstalledAppFlow.from_client_secrets_file(CREDENTIALS_PATH, SCOPES)
            creds = flow.run_local_server(port=0)

        with open(TOKEN_PATH, "w") as token_file:
            token_file.write(creds.to_json())

    return creds


if __name__ == "__main__":
    get_credentials()
    print(f"Authenticated. Token saved to {TOKEN_PATH}.")

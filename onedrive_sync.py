"""
OneDrive Sync
Pulls new screenshots from a team-shared OneDrive folder down into the
local news_screenshots/ folder, so the rest of the pipeline (OCR, cleaning,
GPT digest + newsletter) works completely unchanged.

Uses Microsoft Graph API's "shares" endpoint, which resolves a normal
OneDrive "Copy link" sharing URL into a driveItem — this means the team
just needs the shared folder link (from Azure App Registration), no
personal OneDrive login flow, and no per-user OAuth consent screen.

Auth: app-only (client credentials) via MSAL — requires an Azure AD app
registration with Microsoft Graph "Files.Read.All" application permission
(see setup steps provided separately). This runs unattended (no user login
prompt), which is what we want for an automated pipeline.
"""

import os
import base64
import logging
import requests
import msal
from functools import lru_cache
from config import settings

logger = logging.getLogger(__name__)

GRAPH_BASE = "https://graph.microsoft.com/v1.0"


@lru_cache(maxsize=1)
def _get_msal_app():
    return msal.ConfidentialClientApplication(
        client_id=settings.onedrive_client_id,
        client_credential=settings.onedrive_client_secret,
        authority=f"https://login.microsoftonline.com/{settings.onedrive_tenant_id}",
    )


def _get_access_token() -> str:
    app = _get_msal_app()
    # Try cached token first, fall back to a fresh client-credentials request.
    result = app.acquire_token_silent(["https://graph.microsoft.com/.default"], account=None)
    if not result:
        result = app.acquire_token_for_client(scopes=["https://graph.microsoft.com/.default"])
    if "access_token" not in result:
        raise RuntimeError(f"Could not acquire Graph API token: {result.get('error_description', result)}")
    return result["access_token"]


def _encode_share_url(share_url: str) -> str:
    """
    Microsoft Graph's /shares/{shareId} endpoint expects a specially-encoded
    form of the sharing URL: base64-encode it, strip padding, prefix "u!",
    and make it URL-safe. This is Microsoft's documented encoding scheme.
    """
    b64 = base64.urlsafe_b64encode(share_url.encode("utf-8")).decode("utf-8")
    return "u!" + b64.rstrip("=")


def _list_remote_files() -> list:
    """
    Returns a list of {name, download_url, size} for every image file
    currently sitting in the shared OneDrive folder.
    """
    token = _get_access_token()
    headers = {"Authorization": f"Bearer {token}"}

    encoded_share = _encode_share_url(settings.onedrive_shared_folder_link)
    resp = requests.get(
        f"{GRAPH_BASE}/shares/{encoded_share}/driveItem/children",
        headers=headers,
        timeout=30,
    )
    resp.raise_for_status()
    items = resp.json().get("value", [])

    from config import SUPPORTED_EXTENSIONS
    files = []
    for item in items:
        name = item.get("name", "")
        if not name.lower().endswith(SUPPORTED_EXTENSIONS):
            continue
        download_url = item.get("@microsoft.graph.downloadUrl")
        if not download_url:
            continue
        files.append({
            "name": name,
            "download_url": download_url,
            "size": item.get("size", 0),
        })
    return files


def sync_new_screenshots() -> dict:
    """
    Downloads any file from the shared OneDrive folder that isn't already
    present locally (by filename) into settings.screenshot_folder.
    Returns a summary dict for logging/response purposes.
    """
    if not settings.onedrive_enabled:
        return {"enabled": False, "downloaded": 0, "skipped": 0, "errors": 0}

    os.makedirs(settings.screenshot_folder, exist_ok=True)

    try:
        remote_files = _list_remote_files()
    except Exception as e:
        logger.error(f"OneDrive sync failed to list remote files: {e}")
        return {"enabled": True, "downloaded": 0, "skipped": 0, "errors": 1, "error": str(e)}

    existing_local = set(os.listdir(settings.screenshot_folder))

    downloaded, skipped, errors = 0, 0, 0
    for f in remote_files:
        if f["name"] in existing_local:
            skipped += 1
            continue
        local_path = os.path.join(settings.screenshot_folder, f["name"])
        try:
            resp = requests.get(f["download_url"], timeout=60)
            resp.raise_for_status()
            with open(local_path, "wb") as out:
                out.write(resp.content)
            downloaded += 1
            logger.info(f"OneDrive: downloaded new screenshot '{f['name']}' ({f['size']} bytes)")
        except Exception as e:
            errors += 1
            logger.error(f"OneDrive: failed to download '{f['name']}': {e}")

    logger.info(f"OneDrive sync complete: {downloaded} downloaded, {skipped} already local, {errors} errors")
    return {"enabled": True, "downloaded": downloaded, "skipped": skipped, "errors": errors}

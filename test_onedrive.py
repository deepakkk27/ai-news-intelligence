"""
Standalone OneDrive connectivity test.
Run this BEFORE running the full app, to isolate auth/permission issues:

    python test_onedrive.py

If this succeeds, `/run` will be able to sync too.
"""

from config import settings

print("Step 0: Checking loaded settings from .env...")
print(f"  onedrive_enabled       = {settings.onedrive_enabled}")
print(f"  onedrive_tenant_id     = '{settings.onedrive_tenant_id}' (len={len(settings.onedrive_tenant_id)})")
print(f"  onedrive_client_id     = '{settings.onedrive_client_id}' (len={len(settings.onedrive_client_id)})")
secret = settings.onedrive_client_secret
print(f"  onedrive_client_secret = '{secret[:4]}...{secret[-4:]}' (len={len(secret)})")
if secret != secret.strip():
    print("  WARNING: secret has leading/trailing whitespace!")
if secret.startswith('"') or secret.startswith("'"):
    print("  WARNING: secret appears to include quote characters — remove quotes from .env")
print(f"  onedrive_shared_folder_link = '{settings.onedrive_shared_folder_link}'")

from onedrive_sync import _list_remote_files, _get_access_token

print("\nStep 1: Requesting Graph API access token...")
try:
    token = _get_access_token()
    print(f"  OK — token acquired ({token[:20]}...)")
except Exception as e:
    print(f"  FAILED: {e}")
    print("\n  Likely causes:")
    print("  - Admin consent not granted for the Files.Read.All permission")
    print("  - Wrong tenant_id / client_id / client_secret")
    print("  - Client secret expired")
    raise SystemExit(1)

print("\nStep 2: Listing files in the shared OneDrive folder...")
try:
    files = _list_remote_files()
    print(f"  OK — found {len(files)} image file(s):")
    for f in files:
        print(f"    - {f['name']} ({f['size']} bytes)")
except Exception as e:
    print(f"  FAILED: {e}")
    print("\n  Likely causes:")
    print("  - The folder link encoding failed (check ONEDRIVE_SHARED_FOLDER_LINK is the exact 'Copy link' URL)")
    print("  - The app doesn't have permission to read this specific folder/site")
    print("  - The link has expired or access was revoked")
    raise SystemExit(1)

print("\nAll good — /run should be able to sync from OneDrive now.")
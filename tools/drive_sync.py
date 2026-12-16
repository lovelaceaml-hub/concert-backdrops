#!/usr/bin/env python3
"""Read song files from the "Concert Backdrops - Songs" Drive folder and save renders to Drive.

Used by cloud jobs (GitHub Actions). Two narrow credentials, each an Actions secret:

  GOOGLE_DRIVE_SA_KEY         reads. A service account that is shared (as Viewer) on the
                              Concert Backdrops - Songs folder only, used with the read-only scope.
                              It sees nothing else in the Drive.
  GOOGLE_DRIVE_UPLOAD_OAUTH   saves. Anthony's sign-in for the "Concert Video Renders" app with the
                              drive.file scope: it can only see and change files and folders this app
                              made itself, never anything else in the Drive.
  DRIVE_UPLOAD_FOLDER_ID      (Actions variable, not secret) the folder this app made with
                              `init-upload`. Every save goes inside it. Anthony may move that folder
                              anywhere in his Drive (for example into Concert Backdrops - Songs);
                              the app keeps access to it.

The old GOOGLE_DRIVE_OAUTH secret (full access to the whole Drive) is no longer read.

    python3 tools/drive_sync.py list   [--path "Videos"]
    python3 tools/drive_sync.py get    "01 All You Stars of Zion.mp3" --to work/song-sources/
    python3 tools/drive_sync.py get-id <file id> --as work/song-sources/s05.m4a   # ids from catalogs/songs.json
    python3 tools/drive_sync.py put    work/out/master.mp4 --path "Videos/Renders"
    python3 tools/drive_sync.py check  # read the Songs folder; save, then remove, a small test file
    python3 tools/drive_sync.py authorize --client-secrets client.json   # once, on the Mac: prints the
                                       # drive.file sign-in as JSON for `gh secret set` (pipe it, do not show it)
    python3 tools/drive_sync.py init-upload   # once: makes the upload folder and prints its id

list and get look in the Songs folder first (read-only) and then in the upload folder, so a job
can read back the parts it saved earlier.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys

FOLDER_ID = "1xyNZn4ZA6bjPcvKjGfgSWQIs9aAp2PPd"  # Concert Backdrops - Songs (read-only for jobs)
FOLDER_MIME = "application/vnd.google-apps.folder"
READ_SCOPES = ["https://www.googleapis.com/auth/drive.readonly"]
UPLOAD_SCOPES = ["https://www.googleapis.com/auth/drive.file"]
UPLOAD_FOLDER_NAME = "Concert Cloud Renders"


def _build(creds):
    from googleapiclient.discovery import build
    return build("drive", "v3", credentials=creds, cache_discovery=False)


def reader():
    """Read-only service account (shared on the Songs folder only), or None when not set."""
    raw = os.environ.get("GOOGLE_DRIVE_SA_KEY")
    if not raw:
        return None
    from google.oauth2 import service_account
    return _build(service_account.Credentials.from_service_account_info(json.loads(raw), scopes=READ_SCOPES))


def writer():
    """drive.file sign-in (sees only what this app made), or None when not set."""
    raw = os.environ.get("GOOGLE_DRIVE_UPLOAD_OAUTH")
    if not raw:
        return None
    info = json.loads(raw)
    granted = set(info.get("scopes") or UPLOAD_SCOPES)
    if not granted <= set(UPLOAD_SCOPES):
        sys.exit("GOOGLE_DRIVE_UPLOAD_OAUTH must be a drive.file sign-in only; it asks for "
                 + ", ".join(sorted(granted - set(UPLOAD_SCOPES))))
    from google.oauth2.credentials import Credentials
    creds = Credentials(None, refresh_token=info["refresh_token"], client_id=info["client_id"],
                        client_secret=info["client_secret"],
                        token_uri=info.get("token_uri", "https://oauth2.googleapis.com/token"),
                        scopes=UPLOAD_SCOPES)
    return _build(creds)


def upload_root() -> str:
    root = os.environ.get("DRIVE_UPLOAD_FOLDER_ID", "").strip()
    if not root:
        sys.exit("Set the Actions variable DRIVE_UPLOAD_FOLDER_ID (made once with `drive_sync.py init-upload`).")
    return root


def need(drive, what: str):
    if drive is None:
        sys.exit({"read": "Reading needs GOOGLE_DRIVE_SA_KEY (the read-only service account).",
                  "save": "Saving needs GOOGLE_DRIVE_UPLOAD_OAUTH (the drive.file sign-in) and DRIVE_UPLOAD_FOLDER_ID."}[what])
    return drive


def service():
    """For older callers: the saving sign-in when set, else the read-only service account."""
    drive = writer() or reader()
    if drive is None:
        sys.exit("Set GOOGLE_DRIVE_SA_KEY (reads the Songs folder) and GOOGLE_DRIVE_UPLOAD_OAUTH (saves); "
                 "both are Actions secrets.")
    return drive


def children(drive, parent: str):
    q = f"'{parent}' in parents and trashed = false"
    token = None
    while True:
        page = drive.files().list(q=q, fields="nextPageToken, files(id, name, mimeType, size)",
                                  pageToken=token, pageSize=1000).execute()
        yield from page.get("files", [])
        token = page.get("nextPageToken")
        if not token:
            return


def find_folder(drive, path: str, root: str = FOLDER_ID, create: bool = False) -> str | None:
    current = root
    for part in [p for p in path.split("/") if p]:
        match = [f for f in children(drive, current) if f["name"] == part and f["mimeType"] == FOLDER_MIME]
        if match:
            current = match[0]["id"]
        elif create:
            current = drive.files().create(body={"name": part, "mimeType": FOLDER_MIME, "parents": [current]},
                                           fields="id").execute()["id"]
        else:
            return None
    return current


def folder(drive, path: str, create: bool = False, root: str = FOLDER_ID) -> str:
    found = find_folder(drive, path, root, create)
    if found is None:
        sys.exit(f"Drive folder not found: {path}")
    return found


def locate(path: str, name: str | None = None):
    """(drive, folder id) for a path: the Songs folder (read-only) first, then the upload folder."""
    tries = []
    r = reader()
    if r is not None:
        tries.append((r, FOLDER_ID))
    w = writer()
    if w is not None and os.environ.get("DRIVE_UPLOAD_FOLDER_ID", "").strip():
        tries.append((w, upload_root()))
    if not tries:
        need(None, "read")
    for drive, root in tries:
        found = find_folder(drive, path, root)
        if found is None:
            continue
        if name is None or any(f["name"] == name for f in children(drive, found)):
            return drive, found
    sys.exit(f"Drive {'file' if name else 'folder'} not found: {path}{'/' + name if name else ''}")


def download(drive, file_id: str, out: Path) -> Path:
    from googleapiclient.http import MediaIoBaseDownload
    out.parent.mkdir(parents=True, exist_ok=True)
    partial = out.with_name(out.name + ".part")
    with partial.open("wb") as stream:
        downloader = MediaIoBaseDownload(stream, drive.files().get_media(fileId=file_id), chunksize=32 * 1024 * 1024)
        done = False
        while not done:
            _, done = downloader.next_chunk()
    partial.replace(out)
    return out


def get(drive, name: str, path: str, to: Path, root: str | None = None) -> Path:
    """Download path/name. With root=None the file is looked up in the Songs folder, then the upload folder."""
    if root is None:
        drive, parent = locate(path, name)
    else:
        parent = folder(drive, path, root=root)
    match = [f for f in children(drive, parent) if f["name"] == name]
    if not match:
        sys.exit(f"Drive file not found: {path}/{name}")
    return download(drive, match[0]["id"], to / name)


def inside_songs_folder(drive, file_id: str) -> bool:
    current, seen = file_id, 0
    while current and seen < 20:
        parents = drive.files().get(fileId=current, fields="parents").execute().get("parents", [])
        if FOLDER_ID in parents:
            return True
        current, seen = (parents[0] if parents else None), seen + 1
    return False


def catalog_recording_ids() -> set[str]:
    """Drive ids of each song's chosen recording in the song catalog (some are files shared with the owner)."""
    catalog = Path(__file__).resolve().parents[1] / "project-docs/production-system/catalogs/songs.json"
    songs = json.loads(catalog.read_text())["songs"]
    return {(s.get("audio", {}).get("source") or {}).get("file_id") for s in songs} - {None}


def get_id(drive, file_id: str, out: Path) -> Path:
    """Download one file by its Drive id: anything inside the Songs folder, or a song's chosen recording
    listed in the song catalog even when it is a file shared with the owner (owner's decision, 2026-11-23)."""
    if file_id not in catalog_recording_ids() and not inside_songs_folder(drive, file_id):
        sys.exit(f"Drive file {file_id} is neither inside the Concert Backdrops - Songs folder nor a song's "
                 f"chosen recording in catalogs/songs.json, so it was not downloaded.")
    return download(drive, file_id, out)


def put(drive, local: Path, path: str, root: str | None = None) -> str:
    from googleapiclient.http import MediaFileUpload
    parent = folder(drive, path, create=True, root=root or upload_root())
    media = MediaFileUpload(str(local), resumable=True, chunksize=32 * 1024 * 1024)
    existing = [f for f in children(drive, parent) if f["name"] == local.name]
    if existing:
        return drive.files().update(fileId=existing[0]["id"], media_body=media, fields="id").execute()["id"]
    return drive.files().create(body={"name": local.name, "parents": [parent]}, media_body=media,
                                fields="id").execute()["id"]


def authorize(client_secrets: Path) -> None:
    """Sign in once in the browser with the drive.file scope and print the sign-in JSON to stdout."""
    if sys.stdout.isatty():
        sys.exit("This prints a secret. Pipe it straight into the secret store, for example:\n"
                 "  python3 tools/drive_sync.py authorize --client-secrets client.json | "
                 "gh secret set GOOGLE_DRIVE_UPLOAD_OAUTH -R lovelaceaml-hub/concert-backdrops")
    from google_auth_oauthlib.flow import InstalledAppFlow
    creds = InstalledAppFlow.from_client_secrets_file(str(client_secrets), UPLOAD_SCOPES).run_local_server(
        port=0, prompt="consent", access_type="offline")
    if set(creds.scopes or []) - set(UPLOAD_SCOPES):
        sys.exit("Google granted more than drive.file; not saving it.")
    sys.stdout.write(json.dumps({"refresh_token": creds.refresh_token, "client_id": creds.client_id,
                                 "client_secret": creds.client_secret, "token_uri": creds.token_uri,
                                 "scopes": UPLOAD_SCOPES}))


def init_upload(drive) -> str:
    """Make (once) the folder that all saves go into; prints its id for DRIVE_UPLOAD_FOLDER_ID."""
    existing = drive.files().list(q=f"name = '{UPLOAD_FOLDER_NAME}' and mimeType = '{FOLDER_MIME}' and trashed = false",
                                  fields="files(id)").execute().get("files", [])
    if existing:
        return existing[0]["id"]
    return drive.files().create(body={"name": UPLOAD_FOLDER_NAME, "mimeType": FOLDER_MIME},
                                fields="id").execute()["id"]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", choices=("list", "get", "get-id", "put", "check", "authorize", "init-upload"))
    parser.add_argument("name", nargs="?")
    parser.add_argument("--path", default="", help="Subfolder inside the Songs folder or the upload folder")
    parser.add_argument("--to", type=Path, default=Path("work/song-sources"))
    parser.add_argument("--as", dest="as_path", type=Path, help="Output file for get-id")
    parser.add_argument("--client-secrets", type=Path, help="OAuth client file for authorize")
    args = parser.parse_args()
    if args.action == "authorize":
        if not args.client_secrets:
            sys.exit("authorize needs --client-secrets <file from Google Cloud>")
        authorize(args.client_secrets)
    elif args.action == "init-upload":
        print(init_upload(need(writer(), "save")))
    elif args.action == "list":
        drive, parent = locate(args.path)
        for f in children(drive, parent):
            print(f"{'[folder] ' if f['mimeType'] == FOLDER_MIME else ''}{f['name']}  {f.get('size', '')}")
    elif args.action == "get":
        print(get(None, args.name, args.path, args.to))
    elif args.action == "get-id":
        if not args.name or not args.as_path:
            sys.exit("get-id needs a file id and --as <output file>")
        print(get_id(need(reader(), "read"), args.name, args.as_path))
    elif args.action == "put":
        print(put(need(writer(), "save"), Path(args.name), args.path))
    else:
        names = [f["name"] for f in children(need(reader(), "read"), FOLDER_ID)]
        print(json.dumps({"read_folder": True, "items_seen": len(names)}))
        import uuid
        drive = need(writer(), "save")
        probe = Path(f"work/drive-check-{uuid.uuid4().hex}.txt")  # unique: never touches an existing file
        probe.parent.mkdir(parents=True, exist_ok=True)
        probe.write_text("Drive write check from the concert video cloud job.\n")
        try:
            file_id = put(drive, probe, "Production System")
            drive.files().delete(fileId=file_id).execute()
            print(json.dumps({"write_folder": True}))
        except Exception as exc:  # report the exact Drive refusal
            print(json.dumps({"write_folder": False, "error": str(exc)[:400]}))
            sys.exit(1)


if __name__ == "__main__":
    main()

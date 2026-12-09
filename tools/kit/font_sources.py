"""Fetch the pinned Latin fonts for both full checkouts and portable render kits."""
import base64
import hashlib
import io
from pathlib import Path
import subprocess
import sys
import tarfile

# The kit is also copied by itself to song branches without a root npm lock.
VERSION = "5.3.0"
PACKAGES = {
    "cormorant-garamond": "sha512-weuGsCirGVWBWqpt6YUp0yLThTe4G8YO45noq8wxeJCRvEpq5lFrxNMFSTxcyOyV5k5otzJ8guDzYegdYlcLMQ==",
    "jost": "sha512-lORv5y49hSoLVxjGb0qNuBzXvnaNYI3B94200uGPGJFei8fao6d6LLz2ziWbOZubGfZnibzuT6GVNX8fBw8WQQ==",
    "outfit": "sha512-0AVHzTTVJSxWDOxPKSfMeHhZeBFDU3cmgrcOb76ZEyhGo0+xgyG3GsLF3h9+X8w0IX7G4jzjJgFQEBiWdX6VgA=="
}


def fetch(destination):
    for family, integrity in PACKAGES.items():
        url = f"https://registry.npmjs.org/@fontsource/{family}/-/{family}-{VERSION}.tgz"
        data = subprocess.check_output(["curl", "-fsSL", "--retry", "3", "--connect-timeout", "15", "--max-time", "300", url])
        digest = base64.b64encode(hashlib.sha512(data).digest()).decode()
        if f"sha512-{digest}" != integrity:
            raise ValueError(f"Font package integrity mismatch: {family}")
        directory = destination / family / "files"
        directory.mkdir(parents=True, exist_ok=True)
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as archive:
            for member in archive:
                path = Path(member.name)
                if member.isfile() and path.parent == Path("package/files") and path.match("*-latin-*.woff2"):
                    (directory / path.name).write_bytes(archive.extractfile(member).read())


if __name__ == "__main__":
    fetch(Path(sys.argv[1]))

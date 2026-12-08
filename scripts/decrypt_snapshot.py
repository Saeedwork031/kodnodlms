"""Decrypt an authenticated Daymark snapshot; never prints its key or content."""

import argparse
import hashlib
import json
import os
from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken


def decrypt(snapshot: Path, key_file: Path, manifest: Path, output: Path) -> None:
    metadata = json.loads(manifest.read_text())
    encrypted = snapshot.read_bytes()
    if hashlib.sha256(encrypted).hexdigest() != metadata["encrypted_sha256"]:
        raise ValueError("Encrypted snapshot checksum does not match the manifest.")
    plaintext = Fernet(key_file.read_bytes().strip()).decrypt(encrypted)
    # Exclusive creation prevents overwriting an existing recovery archive.
    descriptor = os.open(output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, "wb") as destination:
        destination.write(plaintext)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("--key-file", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        decrypt(args.snapshot, args.key_file, args.manifest, args.output)
    except InvalidToken:
        parser.exit(1, "Decryption failed: wrong key or damaged snapshot.\n")
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f"Recovery stopped: {type(error).__name__}. Check paths and manifest.\n")
    print(f"Decrypted archive saved with owner-only permissions: {args.output}")


if __name__ == "__main__":
    main()

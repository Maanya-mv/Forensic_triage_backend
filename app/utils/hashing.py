# app/utils/hashing.py
import hashlib

def sha256_file(path, chunk_size=65536):
    """Return SHA-256 hex digest for file at path."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(chunk_size), b""):
            h.update(chunk)
    return h.hexdigest()

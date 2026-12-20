"""Fetch the pinned local Qwen weights and verify their content before use."""

import hashlib
import shutil
from pathlib import Path
from urllib.request import urlopen

MODEL = "qwen2.5-1.5b-instruct-q4_k_m.gguf"
URL = f"https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/resolve/main/{MODEL}"
SHA256 = "6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e"


def verified(path: Path) -> bool:
    """Check the exact model artifact, including on subsequent runs."""
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest() == SHA256


def main() -> None:
    """Download once to application storage, outside the web root."""
    target = Path(__file__).resolve().parents[1] / "storage" / "models" / MODEL
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists() and verified(target):
        print("Local model already verified.")
        return
    partial = target.with_suffix(".part")
    print("Downloading Qwen2.5 1.5B Instruct (1.12 GB)...", flush=True)
    with urlopen(URL, timeout=90) as response, partial.open("wb") as stream:
        shutil.copyfileobj(response, stream, length=1024 * 1024)
    if not verified(partial):
        raise ValueError("Model checksum mismatch. Download again.")
    partial.replace(target)
    print("Local model installed and verified.")


if __name__ == "__main__":
    main()

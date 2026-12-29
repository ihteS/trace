"""Load a pinned small model into temporary storage on the Vercel CPU."""

import hashlib
from pathlib import Path
from tempfile import NamedTemporaryFile, gettempdir

import httpx

MODEL_ID = "Qwen2.5-0.5B-Instruct"
URL = (
    "https://huggingface.co/bartowski/Qwen2.5-0.5B-Instruct-GGUF/resolve/"
    "41ba88dbac95fed2528c92514c131d73eb5a174b/Qwen2.5-0.5B-Instruct-Q4_K_M.gguf"
)
SHA256 = "6eb923e7d26e9cea28811e1a8e852009b21242fb157b26149d3b188f3a8c8653"
SIZE = 397_808_192


def weights() -> Path:
    """Fetch public weights only, never including user data or credentials."""
    target = Path(gettempdir()) / f"trace-{SHA256}.gguf"
    if target.is_file() and target.stat().st_size == SIZE:
        with target.open("rb") as saved:
            if hashlib.file_digest(saved, "sha256").hexdigest() == SHA256:
                return target
    digest = hashlib.sha256()
    with NamedTemporaryFile(dir=target.parent, delete=False) as output:
        partial = Path(output.name)
        try:
            with httpx.stream("GET", URL, follow_redirects=True, timeout=60, trust_env=False) as response:
                response.raise_for_status()
                for chunk in response.iter_bytes(1024 * 1024):
                    if output.tell() + len(chunk) > SIZE:
                        raise ValueError("Weight file exceeds expected size")
                    digest.update(chunk)
                    output.write(chunk)
            if output.tell() != SIZE or digest.hexdigest() != SHA256:
                raise ValueError("Weight integrity check failed")
            output.close()
            partial.replace(target)
        finally:
            output.close()
            partial.unlink(missing_ok=True)
    return target

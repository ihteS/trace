"""Stage only application sources for Vercel. Never include local uploads, secrets or model weights."""

from pathlib import Path
from shutil import copyfile

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / ".trace-hosting" / "site"


def stage() -> None:
    """Build an explicit upload list and preserve only Vercel's local project link."""
    sources = {
        "vercel.json": "deploy/vercel.json",
        "backend/pyproject.toml": "deploy/pyproject.toml",
        "backend/hosted.py": "backend/hosted.py",
        "backend/alembic.ini": "backend/alembic.ini",
    }
    for path in ["backend/app", "backend/migrations", "frontend/app", "frontend/components",
                 "frontend/lib", "frontend/hooks", "frontend/types"]:
        for file in (ROOT / path).rglob("*"):
            if file.is_file() and file.suffix in {".py", ".ts", ".tsx", ".css", ".svg"}:
                relative = file.relative_to(ROOT).as_posix()
                sources[relative] = relative
    for name in ["package.json", "next.config.ts", "postcss.config.mjs", "tailwind.config.ts",
                 "tsconfig.json", "eslint.config.mjs", "next-env.d.ts"]:
        sources[f"frontend/{name}"] = f"frontend/{name}"
    if SITE.resolve() != SITE:
        raise RuntimeError("Unexpected staging path")
    for path in SITE.rglob("*"):
        relative = path.relative_to(SITE)
        if path.is_symlink():
            raise RuntimeError("Unexpected link in deployment staging area")
        if path.is_file() and relative.parts[0] != ".vercel" and relative.as_posix() not in sources:
            if relative.as_posix() != ".gitignore":
                raise RuntimeError(f"Unexpected deployment file: {relative}")
    for dst, src in sources.items():
        origin = ROOT / src
        if origin.resolve() != origin:
            raise RuntimeError("Source links cannot be deployed")
        destination = SITE / dst
        destination.parent.mkdir(parents=True, exist_ok=True)
        copyfile(origin, destination)
    print(f"Staged {len(sources)} application files.")


if __name__ == "__main__":
    stage()

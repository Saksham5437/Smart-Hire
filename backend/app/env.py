from pathlib import Path
import os

_ENV_LOADED = False


def load_project_env() -> None:
    """Load environment variables from the project root .env file if present."""
    global _ENV_LOADED
    if _ENV_LOADED:
        return
    _ENV_LOADED = True

    repo_root = Path(__file__).resolve().parents[2]
    candidates = [repo_root / ".env", repo_root / "backend" / ".env"]

    try:
        from dotenv import load_dotenv
    except ImportError:
        load_dotenv = None

    for env_path in candidates:
        if not env_path.is_file():
            continue
        if load_dotenv is not None:
            load_dotenv(dotenv_path=env_path, override=False)
            continue
        for raw_line in env_path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            if key:
                os.environ.setdefault(key, value)

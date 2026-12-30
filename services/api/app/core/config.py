"""Central settings and repository paths, loaded from environment / .env."""
import os
from pathlib import Path

# services/api/app/core/config.py -> repository root
ROOT = Path(__file__).resolve().parents[4]
DATA = Path(os.environ.get("DATA_DIR", ROOT / "data"))  # runtime data (git-ignored); overridable for tests
UPLOADS = DATA / "uploads"            # original uploaded files, stored under random names
DB_PATH = DATA / "app.db"
WEB = ROOT / "apps" / "web"           # server-rendered UI assets
SHARED = ROOT / "packages" / "shared"  # constants shared with other clients
UPLOADS.mkdir(parents=True, exist_ok=True)


def _load_env():
    """Minimal .env reader; real environment variables take precedence."""
    f = ROOT / ".env"
    if f.exists():
        for line in f.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


_load_env()

API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")  # empty => keyword-rule demo mode
MODEL = os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-4-5")
ALLOW_REGISTRATION = os.environ.get("ALLOW_REGISTRATION", "true").lower() == "true"
COOKIE_SECURE = os.environ.get("COOKIE_SECURE", "false").lower() == "true"  # true behind HTTPS
MAX_UPLOAD = int(os.environ.get("MAX_UPLOAD_MB", "25")) * 1024 * 1024
SESSION_HOURS = 12

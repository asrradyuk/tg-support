import os


def _ids(raw: str) -> set[int]:
    return {int(x) for x in raw.replace(" ", "").split(",") if x}


BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
OPERATOR_IDS = _ids(os.environ.get("OPERATOR_IDS", ""))
DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///./support.db")
INTERNAL_TOKEN = os.environ.get("INTERNAL_TOKEN", "dev-internal")
DEV_MODE = os.environ.get("DEV_MODE") == "1"

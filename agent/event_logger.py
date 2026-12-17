
import json
from datetime import datetime, timezone
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_LOG_PATH = PROJECT_ROOT / "logs" / "navigation_events.jsonl"


class EventLogger:
    """Append structured navigation events to a JSONL log."""

    def __init__(self, log_path=None):
        self.log_path = Path(log_path) if log_path else DEFAULT_LOG_PATH
        self.log_path.parent.mkdir(parents=True, exist_ok=True)

    def log(self, event_type: str, **details):
        event = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "event": event_type,
            **details
        }

        with self.log_path.open("a", encoding="utf-8") as file:
            file.write(
                json.dumps(
                    event,
                    ensure_ascii=False,
                    allow_nan=False,
                    default=str
                ) + "\n"
            )

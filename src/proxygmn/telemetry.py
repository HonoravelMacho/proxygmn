import json
import os
import time
from datetime import datetime, timezone
try:
    from zoneinfo import ZoneInfo
except ImportError:
    ZoneInfo = None

from pathlib import Path
from proxygmn.config import get_config_dir

STATS_PATH = get_config_dir() / "usage_stats.json"

def get_pt_date() -> str:
    """Get current date string (YYYY-MM-DD) in America/Los_Angeles timezone (Google API reset timezone)."""
    if ZoneInfo is not None:
        try:
            pt_now = datetime.now(ZoneInfo("America/Los_Angeles"))
            return pt_now.strftime("%Y-%m-%d")
        except Exception:
            pass
    # Fallback approximation: UTC-8 (or UTC-7 during DST)
    # Standard PT offset is UTC-8, PDT is UTC-7. Let's approximate UTC-8 or check month (March to Nov is PDT UTC-7).
    utc_now = datetime.now(timezone.utc)
    month = utc_now.month
    day = utc_now.day
    # Simplified DST check for US: 2nd Sunday in March to 1st Sunday in November
    is_pdt = False
    if 3 < month < 11:
        is_pdt = True
    elif month == 3:
        # March: after 2nd Sunday
        if day >= 8: # rough approximation
            is_pdt = True
    elif month == 11:
        # November: before 1st Sunday
        if day <= 7:
            is_pdt = True
    
    offset_hours = -7 if is_pdt else -8
    pt_dt = datetime.fromtimestamp(time.time() + offset_hours * 3600, timezone.utc)
    return pt_dt.strftime("%Y-%m-%d")

class TelemetryManager:
    def __init__(self):
        self.stats_file = STATS_PATH
        self.load()

    def load(self):
        today = get_pt_date()
        if not self.stats_file.exists():
            self.data = {
                "date": today,
                "global": {
                    "total_requests": 0,
                    "total_tokens": 0,
                    "prompt_tokens": 0,
                    "candidates_tokens": 0
                },
                "keys": {}, # kid -> {"rpd": 0, "prompt_tokens": 0, "candidates_tokens": 0, "total_tokens": 0, "requests_timestamps": []}
                "recent_requests": [] # list of dicts (max 5)
            }
            self.save()
        else:
            try:
                with open(self.stats_file, "r", encoding="utf-8") as f:
                    self.data = json.load(f)
                # Check daily reset
                if self.data.get("date") != today:
                    # Reset daily stats, but keep history or reset counters
                    self.data["date"] = today
                    self.data["global"] = {
                        "total_requests": 0,
                        "total_tokens": 0,
                        "prompt_tokens": 0,
                        "candidates_tokens": 0
                    }
                    for kid in self.data.get("keys", {}):
                        self.data["keys"][kid]["rpd"] = 0
                        self.data["keys"][kid]["prompt_tokens"] = 0
                        self.data["keys"][kid]["candidates_tokens"] = 0
                        self.data["keys"][kid]["total_tokens"] = 0
                        self.data["keys"][kid]["requests_timestamps"] = []
                    self.save()
            except Exception:
                self.data = {
                    "date": today,
                    "global": {"total_requests": 0, "total_tokens": 0, "prompt_tokens": 0, "candidates_tokens": 0},
                    "keys": {},
                    "recent_requests": []
                }
                self.save()

    def save(self):
        try:
            with open(self.stats_file, "w", encoding="utf-8") as f:
                json.dump(self.data, f, indent=2)
        except Exception:
            pass

    def record_request(self, kid: str, model: str, status: int, prompt_tokens: int, candidates_tokens: int, latency: float):
        self.load() # ensure date is current
        now = time.time()
        
        # Global stats
        self.data["global"]["total_requests"] += 1
        total_tok = prompt_tokens + candidates_tokens
        self.data["global"]["total_tokens"] += total_tok
        self.data["global"]["prompt_tokens"] += prompt_tokens
        self.data["global"]["candidates_tokens"] += candidates_tokens

        # Key stats
        if kid not in self.data["keys"]:
            self.data["keys"][kid] = {
                "rpd": 0,
                "prompt_tokens": 0,
                "candidates_tokens": 0,
                "total_tokens": 0,
                "requests_timestamps": []
            }
        
        k_stats = self.data["keys"][kid]
        k_stats["rpd"] += 1
        k_stats["prompt_tokens"] += prompt_tokens
        k_stats["candidates_tokens"] += candidates_tokens
        k_stats["total_tokens"] += total_tok
        
        # Keep timestamps for sliding 60s RPM window
        k_stats["requests_timestamps"].append(now)
        # Prune older than 60s
        k_stats["requests_timestamps"] = [ts for ts in k_stats["requests_timestamps"] if now - ts <= 60]

        # Recent requests (max 5)
        dt_str = datetime.now().strftime("%H:%M:%S")
        req_entry = {
            "time": dt_str,
            "kid": kid,
            "model": model,
            "status": status,
            "tokens": total_tok,
            "latency": round(latency, 2)
        }
        self.data["recent_requests"].insert(0, req_entry)
        self.data["recent_requests"] = self.data["recent_requests"][:5]

        self.save()

    def get_current_rpm(self, kid: str) -> int:
        self.load()
        if kid not in self.data["keys"]:
            return 0
        now = time.time()
        timestamps = self.data["keys"][kid].get("requests_timestamps", [])
        active_ts = [ts for ts in timestamps if now - ts <= 60]
        return len(active_ts)

    def get_global_rpm(self) -> int:
        self.load()
        now = time.time()
        total = 0
        for kid, k_data in self.data.get("keys", {}).items():
            timestamps = k_data.get("requests_timestamps", [])
            total += len([ts for ts in timestamps if now - ts <= 60])
        return total

    def get_key_stats(self, kid: str) -> dict:
        self.load()
        return self.data.get("keys", {}).get(kid, {
            "rpd": 0,
            "prompt_tokens": 0,
            "candidates_tokens": 0,
            "total_tokens": 0,
            "requests_timestamps": []
        })

    def get_recent_requests(self) -> list:
        self.load()
        return self.data.get("recent_requests", [])

telemetry = TelemetryManager()

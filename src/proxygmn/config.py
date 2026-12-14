import json
import os
import socket
import urllib.request
import urllib.error
from pathlib import Path

CONFIG_DIR = Path.home() / ".config" / "proxygmn"
CONFIG_PATH = CONFIG_DIR / "config.json"

DEFAULT_CONFIG = {
    "provider": "google_ai_studio",
    "port": 8787,
    "delay_seconds": 4.2,
    "keys": [],
    "model_limits": {
        "gemini-2.5-flash-lite": {"rpm_limit": 15, "rpd_limit": 1500, "tpm_limit": 1000000},
        "gemini-2.5-flash": {"rpm_limit": 15, "rpd_limit": 1500, "tpm_limit": 1000000},
        "gemini-3.0-flash": {"rpm_limit": 10, "rpd_limit": 1000, "tpm_limit": 500000}
    }
}

def get_config_dir() -> Path:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(CONFIG_DIR, 0o700)
    except Exception:
        pass
    return CONFIG_DIR

def load_config() -> dict:
    if not CONFIG_PATH.exists():
        return DEFAULT_CONFIG.copy()
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
            # Ensure defaults
            for k, v in DEFAULT_CONFIG.items():
                if k not in data:
                    data[k] = v
            return data
    except Exception:
        return DEFAULT_CONFIG.copy()

def save_config(config_data: dict) -> None:
    d = get_config_dir()
    if not CONFIG_PATH.exists():
        CONFIG_PATH.touch()
    try:
        os.chmod(CONFIG_PATH, 0o600)
    except Exception:
        pass
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(config_data, f, indent=2)
    try:
        os.chmod(CONFIG_PATH, 0o600)
    except Exception:
        pass

def find_available_port(start_port: int = 8787) -> int:
    port = start_port
    for _ in range(50):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("127.0.0.1", port))
                return port
            except OSError:
                port += 1
    return start_port

def validate_api_key(api_key: str) -> tuple[bool, str]:
    url = f"https://generativelanguage.googleapis.com/v1beta/models?key={api_key}"
    req = urllib.request.Request(url, headers={"User-Agent": "proxygmn/0.1.2"})
    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            if response.status == 200:
                return True, "Chave válida com sucesso!"
    except urllib.error.HTTPError as e:
        if e.code == 400 or e.code == 403:
            return False, f"Chave inválida ou sem permissão (HTTP {e.code})."
        elif e.code == 429:
            # 429 means rate limit, but the key itself exists and is valid!
            return True, "Chave válida (limite de taxa atingido momentaneamente)."
        else:
            return False, f"Erro HTTP {e.code} ao validar chave."
    except Exception as e:
        return False, f"Erro de conexão ao validar chave: {e}"
    return False, "Falha desconhecida na validação."

import json
import logging
import os
import time
import uuid
from typing import Any, Dict, Optional, Tuple

_logger = logging.getLogger("py_script_server")
if not _logger.handlers:
    handler = logging.StreamHandler()
    fmt = json.dumps({
        "ts": "%(asctime)s",
        "level": "%(levelname)s",
        "msg": "%(message)s",
    })
    handler.setFormatter(logging.Formatter(fmt))
    _logger.addHandler(handler)
    _logger.setLevel(logging.INFO)

SAFE_API_PREFIXES = ("/api/", "/healthz", "/metrics", "/static/")


def gen_request_id() -> str:
    return time.strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:8]


def ok(request_id: str, data: Any = None, message: str = "OK", code: int = 0):
    return {"code": code, "message": message, "request_id": request_id, "data": data}, 200


def err(request_id: str, message: str, code: int = 40000, http_status: int = 400, details: Any = None):
    return {"code": code, "message": message, "request_id": request_id, "details": details}, http_status


def load_config(defaults: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    try:
        import yaml  # type: ignore
        yaml_available = True
    except Exception:
        yaml_available = False
    cfg_path = os.environ.get("PYSV_CONFIG", os.path.join(os.path.dirname(__file__), os.pardir, "config.yaml"))
    cfg_path = os.path.normpath(cfg_path)
    cfg: Dict[str, Any] = {
        "port": 8080,
        "host": "0.0.0.0",
        "scripts_dir": os.path.normpath(os.path.join(os.path.dirname(__file__), os.pardir, "scripts")),
        "db_path": os.path.normpath(os.path.join(os.path.dirname(__file__), os.pardir, "data.db")),
        "cors": {"allow_origin": "*", "allow_headers": ["Content-Type", "X-API-Key"]},
        "api_key": os.environ.get("PYSV_API_KEY", ""),
        "debug": False,
        # Execution policy
        "allowed_modules": [],   # empty -> use default safe list; list -> whitelist
        "unsafe_allow_all_imports": False,
    }
    if defaults:
        cfg.update(defaults)
    if yaml_available:
        try:
            if os.path.exists(cfg_path):
                with open(cfg_path, "r", encoding="utf-8") as f:
                    file_cfg = yaml.safe_load(f) or {}  # type: ignore[name-defined]
                if isinstance(file_cfg, dict):
                    cfg.update(file_cfg)
        except Exception as e:
            _logger.warning("config_load_failed: %s", e)
    # Ensure paths are absolute
    cfg["scripts_dir"] = os.path.abspath(cfg["scripts_dir"])
    cfg["db_path"] = os.path.abspath(cfg["db_path"])
    return cfg


def check_api_key(cfg: Dict[str, Any], headers: Dict[str, str]):
    required = (cfg.get("api_key") or "").strip()
    if not required:
        return True, None
    provided = headers.get("X-API-Key", headers.get("x-api-key", "")).strip()
    if provided and provided == required:
        return True, None
    return False, "Forbidden: invalid or missing API key"


def log_info(action: str, request_id: str, **fields: Any) -> None:
    rec = {"action": action, "request_id": request_id}
    rec.update(fields)
    try:
        _logger.info(json.dumps(rec, ensure_ascii=False))
    except Exception:
        _logger.info(str(rec))


def fmt_ts(ts: int) -> str:
    try:
        return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(int(ts)))
    except Exception:
        return ""

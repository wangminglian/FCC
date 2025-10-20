from typing import Any, Dict
from flask import Flask, request, jsonify

from .storage import Storage
from .script_engine import execute
from .utils import gen_request_id, err, log_info


class RouteManager:
    def __init__(self, app: Flask, storage: Storage):
        self.app = app
        self.storage = storage
        # Track registered (rid, path) to allow re-registering on path change
        self._registered_keys: set[str] = set()
        self._seq: dict[str, int] = {}

    def load_and_register_all(self) -> None:
        for r in self.storage.list_routes():
            self._ensure_registered(r)

    def _ensure_registered(self, r: Dict[str, Any]) -> None:
        rid = r.get("id")
        if not rid:
            return
        path = r.get("path")
        methods = r.get("methods") or ["POST"]
        key = f"{rid}|{path}"
        if key in self._registered_keys:
            return
        seq = self._seq.get(rid, 0) + 1
        self._seq[rid] = seq
        endpoint = f"dyn_{rid}_{seq}"

        def handler(**kwargs):
            req_id = gen_request_id()
            body = request.get_json(silent=True) or {}
            if isinstance(body, dict):
                # 优先读取标准结构中的 params 字段，其次兼容直接把业务字段放在根节点的旧数据
                raw_params = body.get("params")
                if isinstance(raw_params, dict):
                    params = raw_params
                else:
                    params = {k: v for k, v in body.items() if k != "params"}
            else:
                params = {}
            # Refresh route record
            routes = self.storage.list_routes()
            curr = next((x for x in routes if x.get("id") == rid), None)
            if curr is None:
                # 兼容用户删除后再次新建同一路径的路由
                curr = next((x for x in routes if x.get("path") == request.path), None)
                if curr is None:
                    return jsonify(err(req_id, "route_deleted", 40400, 404)[0]), 404
            curr_id = curr.get("id") or rid
            if not curr.get("active", True):
                return jsonify(err(req_id, "route_inactive", 40301, 403)[0]), 403
            # Only accept the current path
            if request.path != curr.get("path"):
                return jsonify(err(req_id, "route_path_changed", 40400, 404)[0]), 404
            try:
                script_name = curr.get("script")
                entry = curr.get("entry") or "main"
                from .storage import os
                script_path = os.path.join(self.storage.scripts_dir, script_name)
                with open(script_path, 'r', encoding='utf-8') as f:
                    source = f.read()
                allowed = {m["name"] for m in self.storage.list_allowed_modules()}
                result, dur = execute(source, entry, params, module_name=f"route_{curr_id}", allowed_modules=(allowed or None))
                data = {"result": result, "duration_ms": dur, "request_id": req_id}
                log_info("invoke", req_id, path=request.path, script=script_name, entry=entry, duration_ms=dur)
                return jsonify(data), 200
            except Exception as e:
                log_info("invoke_error", req_id, path=request.path, error=str(e))
                return jsonify(err(req_id, f"{type(e).__name__}: {e}", 50000, 500)[0]), 500

        self.app.add_url_rule(path, endpoint, handler, methods=methods)
        self._registered_keys.add(key)


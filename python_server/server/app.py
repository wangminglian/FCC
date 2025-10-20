from __future__ import annotations
import os
import time
import json
from typing import Any, Dict

from flask import Flask, jsonify, request, render_template, redirect, url_for

from .utils import gen_request_id, ok, err, load_config, check_api_key, log_info
from .storage import Storage
from .script_engine import execute
from .routes import RouteManager


def create_app() -> Flask:
    cfg = load_config()
    app = Flask(__name__, static_folder="static", template_folder="templates")
    app.config["PYSV_CFG"] = cfg

    storage = Storage(cfg["scripts_dir"], cfg["db_path"])
    route_mgr = RouteManager(app, storage)
    # Pre-register existing routes (before first request)
    route_mgr.load_and_register_all()

    # CORS headers
    @app.after_request
    def add_cors(resp):
        cors = cfg.get("cors", {})
        allow_origin = cors.get("allow_origin", "*")
        allow_headers = cors.get("allow_headers", ["Content-Type", "X-API-Key"]) or ["Content-Type", "X-API-Key"]
        resp.headers["Access-Control-Allow-Origin"] = allow_origin
        resp.headers["Access-Control-Allow-Headers"] = ", ".join(allow_headers)
        resp.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, OPTIONS"
        # prevent caching of HTML pages so SPA script updates propagate
        try:
            ct = resp.headers.get('Content-Type','')
            if ct.startswith('text/html'):
                resp.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
                resp.headers['Pragma'] = 'no-cache'
                resp.headers['Expires'] = '0'
        except Exception:
            pass
        return resp

    # Simple API key enforcement for /api/* (OPTIONS exempt)
    @app.before_request
    def check_auth():
        if request.method == "OPTIONS":
            return ("", 204)
        if request.path.startswith("/api/"):
            ok_key, msg = check_api_key(cfg, dict(request.headers))
            if not ok_key:
                rid = gen_request_id()
                return jsonify(err(rid, msg, 40300, 403)[0]), 403
        return None

    # ---------- Health ----------
    @app.get("/healthz")
    def healthz():
        rid = gen_request_id()
        data = {"status": "ok"}
        return jsonify(ok(rid, data)[0])

    # ---------- API: Scripts ----------
    @app.get("/api/scripts")
    def api_list_scripts():
        rid = gen_request_id()
        q = request.args.get("q")
        lst = storage.list_scripts(q)
        return jsonify(ok(rid, lst)[0])

    def _template_content(which: str, entry: str = "main") -> str:
        if which == "blank":
            return f"def {entry}(params):\n    return params\n"
        if which == "get":
            return f"def {entry}(params):\n    name = params.get('name','world')\n    return {{'method': 'GET', 'message': f'hi {{name}}'}}\n"
        if which == "post":
            return f"def {entry}(params):\n    name = params.get('name','world')\n    return {{'method': 'POST', 'message': f'hi {{name}}'}}\n"
        if which == "advanced":
            return (
                "class ValidationError(Exception):\n    pass\n\n"
                f"def {entry}(params):\n    if not isinstance(params, dict):\n        raise ValidationError('params must be dict')\n    # TODO: add checks\n    return {{'ok': True, 'echo': params}}\n"
            )
        # basic
        return f"def {entry}(params):\n    name = params.get('name','world')\n    return {{'message': f'hi {{name}}'}}\n"

    @app.post("/api/scripts")
    def api_create_script():
        rid = gen_request_id()
        body = request.get_json(silent=True) or {}
        name = (body.get("name") or "").strip()
        entry = (body.get("entry") or "main").strip() or "main"
        template = (body.get("template") or "basic").strip().lower() or "basic"
        description = (body.get("description") or "").strip()
        content = body.get("content")
        call_params = body.get("call_params")
        if call_params is not None and not isinstance(call_params, str):
            call_params = json.dumps(call_params, ensure_ascii=False)
        call_params_mode = body.get("call_params_mode")
        if not name:
            return jsonify(err(rid, "missing field 'name'", 40001, 400)[0]), 400
        if content is None:
            content = _template_content(template, entry)
        try:
            info = storage.save_script(name, content, description=description, entry=entry, call_params=call_params, call_params_mode=call_params_mode)
        except ValueError as e:
            code = str(e)
            if code in ("invalid_script_name", "empty_script_name", "invalid_folder_path"):
                return jsonify(err(rid, code, 40001, 400)[0]), 400
            raise
        log_info("create_script", rid, name=info.get("name"))
        return jsonify(ok(rid, info)[0])
    @app.get("/api/scripts/<path:name>")
    def api_get_script(name: str):
        rid = gen_request_id()
        s = storage.get_script(name)
        if not s:
            return jsonify(err(rid, "not_found", 40400, 404)[0]), 404
        return jsonify(ok(rid, s)[0])
    @app.put("/api/scripts/<path:name>")
    def api_update_script(name: str):
        rid = gen_request_id()
        body = request.get_json(silent=True) or {}
        content = body.get("content")
        entry = body.get("entry")
        description = body.get("description")
        new_name = (body.get("new_name") or "").strip()
        call_params = body.get("call_params")
        if call_params is not None and not isinstance(call_params, str):
            call_params = json.dumps(call_params, ensure_ascii=False)
        call_params_mode = body.get("call_params_mode")
        if content is None and entry is None and description is None and not new_name and call_params is None and call_params_mode is None:
            return jsonify(err(rid, "nothing to update", 40002, 400)[0]), 400
        try:
            if new_name:
                info = storage.rename_script(name, new_name, content, description=description, entry=entry, call_params=call_params, call_params_mode=call_params_mode)
                log_info("rename_script", rid, name=info.get("name"), old=name)
            else:
                info = storage.save_script(name, content, description=description, entry=entry, call_params=call_params, call_params_mode=call_params_mode)
                log_info("update_script", rid, name=info.get("name"))
            return jsonify(ok(rid, info)[0])
        except FileNotFoundError:
            return jsonify(err(rid, "not_found", 40400, 404)[0]), 404
        except FileExistsError:
            return jsonify(err(rid, "name_conflict", 40900, 409)[0]), 409
        except PermissionError as e:
            return jsonify(err(rid, f"permission_error: {e}", 50010, 500)[0]), 500
        except ValueError as e:
            code = str(e)
            if code in ("invalid_script_name", "empty_script_name", "invalid_folder_path"):
                return jsonify(err(rid, code, 40001, 400)[0]), 400
            raise
    @app.delete("/api/scripts/<path:name>")
    def api_delete_script(name: str):
        rid = gen_request_id()
        try:
            ok_del = storage.delete_script(name)
        except ValueError as e:
            code = str(e)
            if code in ("invalid_script_name", "empty_script_name", "invalid_folder_path"):
                return jsonify(err(rid, code, 40001, 400)[0]), 400
            raise
        if not ok_del:
            return jsonify(err(rid, "not_found", 40400, 404)[0]), 404
        log_info("delete_script", rid, name=name)
        return jsonify(ok(rid, True)[0])

    @app.get("/api/script-folders")
    def api_list_script_folders():
        rid = gen_request_id()
        folders = storage.list_script_folders()
        return jsonify(ok(rid, folders)[0])

    @app.post("/api/script-folders")
    def api_create_script_folder():
        rid = gen_request_id()
        body = request.get_json(silent=True) or {}
        path = (body.get("path") or "").strip()
        try:
            folder = storage.create_script_folder(path)
        except ValueError as e:
            code = str(e)
            if code in ("invalid_folder_path", "empty_folder"):
                return jsonify(err(rid, code, 40001, 400)[0]), 400
            raise
        except RuntimeError as e:
            return jsonify(err(rid, str(e), 50010, 500)[0]), 500
        return jsonify(ok(rid, folder)[0])

    @app.delete("/api/script-folders/<path:folder_path>")
    def api_delete_script_folder(folder_path: str):
        rid = gen_request_id()
        try:
            ok_del = storage.delete_script_folder(folder_path)
        except ValueError as e:
            code = str(e)
            if code in ("invalid_folder_path", "folder_has_scripts", "folder_has_children", "cannot_delete_root"):
                return jsonify(err(rid, code, 40001, 400)[0]), 400
            raise
        except RuntimeError as e:
            return jsonify(err(rid, str(e), 50010, 500)[0]), 500
        if not ok_del:
            return jsonify(err(rid, "not_found", 40400, 404)[0]), 404
        return jsonify(ok(rid, True)[0])

    @app.put("/api/script-folders/<path:folder_path>")
    def api_rename_script_folder(folder_path: str):
        rid = gen_request_id()
        body = request.get_json(silent=True) or {}
        new_path = (body.get("new_path") or "").strip()
        if not new_path:
            return jsonify(err(rid, "invalid_new_folder", 40001, 400)[0]), 400
        try:
            folder = storage.rename_script_folder(folder_path, new_path)
            return jsonify(ok(rid, folder)[0])
        except ValueError as e:
            code = str(e)
            if code in ("invalid_folder_path", "invalid_new_folder", "cannot_rename_root"):
                return jsonify(err(rid, code, 40001, 400)[0]), 400
            if code in ("folder_not_found",):
                return jsonify(err(rid, code, 40400, 404)[0]), 404
            if code in ("folder_exists", "script_conflict"):
                return jsonify(err(rid, code, 40900, 409)[0]), 409
            raise
        except FileExistsError as e:
            code = str(e) or "folder_exists"
            return jsonify(err(rid, code, 40900, 409)[0]), 409
        except FileNotFoundError:
            return jsonify(err(rid, "folder_not_found", 40400, 404)[0]), 404
        except RuntimeError as e:
            code = str(e) or "folder_rename_failed"
            return jsonify(err(rid, code, 50010, 500)[0]), 500

    # colon variant in doc; also provide /test variant
    @app.post("/api/scripts/<path:name>:test")
    @app.post("/api/scripts/<path:name>/test")
    def api_test_script(name: str):
        rid = gen_request_id()
        body = request.get_json(silent=True) or {}
        params = body.get("params") or {}
        try:
            # Allow override entry for testing
            entry = (body.get("entry") or "").strip()
            script_path = storage.resolve_script_path(name)
            with open(script_path, 'r', encoding='utf-8') as f:
                source = f.read()
            if not entry:
                gs = storage.get_script(name)
                entry = gs.get("entry", "main") if gs else "main"
            result, dur = execute(source, entry, params, module_name=f"test_{name}", allowed_modules=(set([m["name"] for m in storage.list_allowed_modules()]) or None))
            return jsonify(ok(rid, {"result": result, "duration_ms": dur})[0])
        except ValueError as e:
            code = str(e)
            if code in ("invalid_script_name", "empty_script_name", "invalid_folder_path"):
                return jsonify(err(rid, code, 40001, 400)[0]), 400
            raise
        except Exception as e:
            return jsonify(err(rid, f"{type(e).__name__}: {e}", 50000, 500)[0]), 500

    # ---------- API: Routes ----------
    @app.get("/api/routes")
    def api_list_routes():
        rid = gen_request_id()
        return jsonify(ok(rid, storage.list_routes())[0])
    @app.post("/api/routes")
    def api_create_route():
        rid = gen_request_id()
        body = request.get_json(silent=True) or {}
        required = ["path", "script"]
        for k in required:
            if not body.get(k):
                return jsonify(err(rid, f"missing field '{k}'", 40001, 400)[0]), 400
        try:
            r = storage.add_route(body)
        except ValueError as e:
            if str(e) == "route_path_exists":
                return jsonify(err(rid, "route_path_exists", 40900, 409)[0]), 409
            else:
                raise
        # Try to register if still in setup phase; otherwise fallback to /invoke/* catch-all
        try:
            route_mgr._ensure_registered(r)
        except AssertionError:
            pass
        log_info("create_route", rid, id=r.get("id"), path=r.get("path"))
        return jsonify(ok(rid, r)[0])
    @app.put("/api/routes/<rid>")
    def api_update_route(rid: str):
        rid_req = gen_request_id()
        patch = request.get_json(silent=True) or {}
        try:
            r = storage.update_route(rid, patch)
        except ValueError as e:
            if str(e) == "route_path_exists":
                return jsonify(err(rid_req, "route_path_exists", 40900, 409)[0]), 409
            else:
                raise
        if not r:
            return jsonify(err(rid_req, "not_found", 40400, 404)[0]), 404
        try:
            route_mgr._ensure_registered(r)
        except AssertionError:
            pass
        log_info("update_route", rid_req, id=rid, path=r.get("path"))
        return jsonify(ok(rid_req, r)[0])
    @app.delete("/api/routes/<rid>")
    def api_delete_route(rid: str):
        rid_req = gen_request_id()
        ok_del = storage.delete_route(rid)
        if not ok_del:
            return jsonify(err(rid_req, "not_found", 40400, 404)[0]), 404
        log_info("delete_route", rid_req, id=rid)
        return jsonify(ok(rid_req, True)[0])
    @app.post("/api/routes/<rid>:toggle")
    def api_toggle_route(rid: str):
        rid_req = gen_request_id()
        body = request.get_json(silent=True) or {}
        active = bool(body.get("active", True))
        r = storage.update_route(rid, {"active": active})
        if not r:
            return jsonify(err(rid_req, "not_found", 40400, 404)[0]), 404
        log_info("toggle_route", rid_req, id=rid, active=active)
        return jsonify(ok(rid_req, r)[0])

        # ---------- API: Config (whitelist imports) ----------
    @app.get("/api/config")
    def api_get_config():
        rid = gen_request_id()
        data = {
            "allowed_modules": cfg.get("allowed_modules") or [],
            "unsafe_allow_all_imports": bool(cfg.get("unsafe_allow_all_imports", False)),
        }
        return jsonify(ok(rid, data)[0])

    def _yaml_dump_simple(obj, indent=0):
        sp = '  ' * indent
        if isinstance(obj, dict):
            lines = []
            for k, v in obj.items():
                if isinstance(v, (dict, list)):
                    lines.append(f"{sp}{k}:")
                    lines.append(_yaml_dump_simple(v, indent+1))
                else:
                    if isinstance(v, str):
                        sval = '"' + v.replace('"','\"') + '"'
                    elif isinstance(v, bool):
                        sval = 'true' if v else 'false'
                    else:
                        sval = str(v)
                    lines.append(f"{sp}{k}: {sval}")
            return "\n".join(lines)
        elif isinstance(obj, list):
            lines = []
            for it in obj:
                if isinstance(it, (dict, list)):
                    lines.append(f"{sp}-")
                    lines.append(_yaml_dump_simple(it, indent+1))
                else:
                    if isinstance(it, str):
                        sval = '"' + it.replace('"','\"') + '"'
                    elif isinstance(it, bool):
                        sval = 'true' if it else 'false'
                    else:
                        sval = str(it)
                    lines.append(f"{sp}- {sval}")
            return "\n".join(lines)
        else:
            if isinstance(obj, str):
                return f"{sp}" + '"' + obj.replace('"','\"') + '"'
            elif isinstance(obj, bool):
                return f"{sp}" + ('true' if obj else 'false')
            return f"{sp}{obj}"

    @app.put("/api/config")
    def api_update_config():
        rid = gen_request_id()
        body = request.get_json(silent=True) or {}
        # validate
        am = body.get("allowed_modules")
        allow_all = body.get("unsafe_allow_all_imports")
        if am is not None:
            if not isinstance(am, list) or not all(isinstance(x, str) for x in am):
                return jsonify(err(rid, "invalid allowed_modules", 40001, 400)[0]), 400
            am = [x.strip() for x in am if isinstance(x, str) and x.strip()]
        if allow_all is not None and not isinstance(allow_all, bool):
            return jsonify(err(rid, "invalid unsafe_allow_all_imports", 40001, 400)[0]), 400
        # apply in-memory
        if am is not None:
            cfg["allowed_modules"] = am
        if allow_all is not None:
            cfg["unsafe_allow_all_imports"] = bool(allow_all)
        # persist to YAML (rewrite simple)
        try:
            # build dict snapshot to write
            to_write = {
                "port": cfg.get("port", 8080),
                "host": cfg.get("host", "0.0.0.0"),
                "cors": cfg.get("cors", {}),
                "api_key": cfg.get("api_key", ""),
                "db_path": cfg.get("db_path"),
                "debug": bool(cfg.get("debug", False)),
                "allowed_modules": cfg.get("allowed_modules") or [],
                "unsafe_allow_all_imports": bool(cfg.get("unsafe_allow_all_imports", False)),
            }
            cfg_dir = os.path.normpath(os.path.join(os.path.dirname(__file__), os.pardir))
            cfg_path = os.path.join(cfg_dir, "config.yaml")
            data = _yaml_dump_simple(to_write) + "\n"
            with open(cfg_path, 'w', encoding='utf-8') as f:
                f.write(data)
        except Exception as e:
            return jsonify(err(rid, f"persist_failed: {e}", 50010, 500)[0]), 500
        return jsonify(ok(rid, {
            "allowed_modules": cfg.get("allowed_modules") or [],
            "unsafe_allow_all_imports": bool(cfg.get("unsafe_allow_all_imports", False)),
        })[0])
    # ---------- API: Whitelist Modules (DB) ----------
    @app.get("/api/whitelist")
    def api_list_whitelist():
        rid = gen_request_id()
        data = storage.list_allowed_modules()
        return jsonify(ok(rid, data)[0])

    @app.post("/api/whitelist")
    def api_add_whitelist():
        rid = gen_request_id()
        body = request.get_json(silent=True) or {}
        name = (body.get("name") or "").strip()
        if not name:
            return jsonify(err(rid, "missing field 'name'", 40001, 400)[0]), 400
        try:
            rec = storage.add_allowed_module(name)
            return jsonify(ok(rid, rec)[0])
        except ValueError as e:
            return jsonify(err(rid, str(e), 40001, 400)[0]), 400

    @app.delete("/api/whitelist/<name>")
    def api_del_whitelist(name: str):
        rid = gen_request_id()
        ok_del = storage.delete_allowed_module(name)
        if not ok_del:
            return jsonify(err(rid, "not_found", 40400, 404)[0]), 404
        return jsonify(ok(rid, True)[0])

    @app.post("/api/whitelist/<name>:install")
    def api_install_module(name: str):
        rid = gen_request_id()
        import sys, subprocess
        storage.add_allowed_module(name)

        body = request.get_json(silent=True) or {}
        spec = (body.get('spec') or name).strip()
        pre = bool(body.get('pre', False))
        index_url = (body.get('index_url') or '').strip()
        only_binary = bool(body.get('only_binary', True))
        upgrade = bool(body.get('upgrade', True))

        def _pip_cmd(pkgs):
            cmd = [sys.executable, '-m', 'pip', 'install']
            if upgrade:
                cmd.append('--upgrade')
            if only_binary:
                cmd += ['--only-binary', ':all:']
            if pre:
                cmd.append('--pre')
            if index_url:
                cmd += ['--index-url', index_url]
            cmd += pkgs
            return cmd

        def _run(cmd):
            return subprocess.run(cmd, capture_output=True, text=True)

        def _ensure_pip():
            out = []
            cp1 = _run([sys.executable, '-m', 'ensurepip', '--upgrade'])
            out.append({'cmd': [sys.executable, '-m', 'ensurepip', '--upgrade'], 'returncode': cp1.returncode, 'stdout': cp1.stdout[-1000:], 'stderr': cp1.stderr[-1000:]})
            cp2 = _run([sys.executable, '-m', 'pip', 'install', '--upgrade', 'pip', 'setuptools', 'wheel'])
            out.append({'cmd': [sys.executable, '-m', 'pip', 'install', '--upgrade', 'pip', 'setuptools', 'wheel'], 'returncode': cp2.returncode, 'stdout': cp2.stdout[-1000:], 'stderr': cp2.stderr[-1000:]})
            return out

        # first attempt
        cmd = _pip_cmd([spec])
        cp = _run(cmd)
        detail = {'cmd': cmd, 'returncode': cp.returncode, 'stdout': cp.stdout[-4000:], 'stderr': cp.stderr[-4000:]}
        if cp.returncode != 0 and ('No module named pip' in (cp.stderr or '')):
            boot = _ensure_pip()
            # retry
            cp = _run(_pip_cmd([spec]))
            detail = {'bootstrap': boot, 'cmd': _pip_cmd([spec]), 'returncode': cp.returncode, 'stdout': cp.stdout[-4000:], 'stderr': cp.stderr[-4000:]}
        if cp.returncode == 0:
            return jsonify(ok(rid, detail)[0])
        return jsonify(err(rid, 'pip_install_failed', 50020, 500, detail)[0]), 500
    @app.post("/api/whitelist:install_missing")
    def api_install_missing():
        rid = gen_request_id()
        import sys, subprocess
        body = request.get_json(silent=True) or {}
        pre = bool(body.get('pre', False))
        index_url = (body.get('index_url') or '').strip()
        only_binary = bool(body.get('only_binary', True))
        upgrade = bool(body.get('upgrade', True))

        names = [x['name'] for x in storage.list_allowed_modules() if not x.get('installed')]

        def _pip_cmd(pkgs):
            cmd = [sys.executable, '-m', 'pip', 'install']
            if upgrade:
                cmd.append('--upgrade')
            if only_binary:
                cmd += ['--only-binary', ':all:']
            if pre:
                cmd.append('--pre')
            if index_url:
                cmd += ['--index-url', index_url]
            cmd += pkgs
            return cmd

        def _run(cmd):
            return subprocess.run(cmd, capture_output=True, text=True)

        def _ensure_pip():
            out = []
            cp1 = _run([sys.executable, '-m', 'ensurepip', '--upgrade'])
            out.append({'cmd': [sys.executable, '-m', 'ensurepip', '--upgrade'], 'returncode': cp1.returncode, 'stdout': cp1.stdout[-1000:], 'stderr': cp1.stderr[-1000:]})
            cp2 = _run([sys.executable, '-m', 'pip', 'install', '--upgrade', 'pip', 'setuptools', 'wheel'])
            out.append({'cmd': [sys.executable, '-m', 'pip', 'install', '--upgrade', 'pip', 'setuptools', 'wheel'], 'returncode': cp2.returncode, 'stdout': cp2.stdout[-1000:], 'stderr': cp2.stderr[-1000:]})
            return out

        results = []
        # Try one run; if pip missing, bootstrap once then retry remaining
        pip_ready = True
        # probe
        cp_probe = _run([sys.executable, '-m', 'pip', '--version'])
        if cp_probe.returncode != 0 and ('No module named pip' in (cp_probe.stderr or '')):
            pip_ready = False
        boot_log = None
        if not pip_ready:
            boot_log = _ensure_pip()
        for n in names:
            cmd = _pip_cmd([n])
            cp = _run(cmd)
            rec = {'name': n, 'cmd': cmd, 'returncode': cp.returncode, 'stdout': cp.stdout[-1000:], 'stderr': cp.stderr[-1000:]}
            results.append(rec)
        data = {'installed': results}
        if boot_log is not None:
            data['bootstrap'] = boot_log
        return jsonify(ok(rid, data)[0])
    @app.post("/api/invoke")
    def api_invoke():
        rid = gen_request_id()
        body = request.get_json(silent=True) or {}
        script = body.get("script")
        entry = body.get("entry") or "main"
        params = body.get("params") or {}
        if not script:
            return jsonify(err(rid, "missing field 'script'", 40001, 400)[0]), 400
        try:
            from .storage import os
            script_path = os.path.join(storage.scripts_dir, storage._safe_script_name(script))
            with open(script_path, 'r', encoding='utf-8') as f:
                source = f.read()
            result, dur = execute(source, entry, params, module_name=f"invoke_{script}", allowed_modules=(set([m["name"] for m in storage.list_allowed_modules()]) or None))
            log_info("invoke_direct", rid, script=script, entry=entry, duration_ms=dur)
            return jsonify(ok(rid, {"result": result, "duration_ms": dur})[0])
        except Exception as e:
            log_info("invoke_direct_error", rid, script=script, error=str(e))
            return jsonify(err(rid, f"{type(e).__name__}: {e}", 50000, 500)[0]), 500

    # ---------- Dynamic invoke catch-all under /invoke/* ----------
    @app.route('/invoke/<path:rest>', methods=['GET', 'POST', 'PUT', 'DELETE'])
    def dyn_invoke(rest: str):
        rid = gen_request_id()
        full_path = '/invoke/' + rest
        # Find matching route
        rts = storage.list_routes()
        curr = next((x for x in rts if x.get('path') == full_path), None)
        if curr is None:
            return jsonify(err(rid, 'route_not_found', 40400, 404)[0]), 404
        if not curr.get('active', True):
            return jsonify(err(rid, 'route_inactive', 40301, 403)[0]), 403
        methods = curr.get('methods') or ['POST']
        if request.method not in methods:
            return jsonify(err(rid, 'method_not_allowed', 40500, 405)[0]), 405
        body = request.get_json(silent=True) or {}
        if isinstance(body, dict):
            # 兼容 JSON 根节点直接传参与 {\"params\": {...}} 两种写法
            raw_params = body.get("params")
            if isinstance(raw_params, dict):
                params = raw_params
            else:
                params = {k: v for k, v in body.items() if k != "params"}
        else:
            params = {}
        try:
            from .storage import os
            script_name = curr.get('script')
            entry = (curr.get('entry') or 'main')
            script_path = os.path.join(storage.scripts_dir, script_name)
            with open(script_path, 'r', encoding='utf-8') as f:
                source = f.read()
            result, dur = execute(source, entry, params, module_name=f"route_{curr.get('id')}", allowed_modules=(set([m["name"] for m in storage.list_allowed_modules()]) or None))
            data = {"result": result, "duration_ms": dur, "request_id": rid}
            log_info('invoke', rid, path=full_path, script=script_name, entry=entry, duration_ms=dur)
            return jsonify(data), 200
        except Exception as e:
            log_info('invoke_error', rid, path=full_path, error=str(e))
            return jsonify(err(rid, f"{type(e).__name__}: {e}", 50000, 500)[0]), 500

    # ---------- UI (SSR light) ----------
    @app.get("/")
    def index():
        return redirect(url_for("ui_scripts"))
    @app.get("/ui/scripts")
    def ui_scripts():
        return render_template("app_vue.html")
    @app.get("/ui/scripts/new")
    def ui_new_script():
        return render_template("app_vue.html")
    @app.get("/ui/scripts/<path:name>")
    def ui_edit_script(name: str):
        return render_template("app_vue.html")
    @app.get("/ui/routes")
    def ui_routes():
        return render_template("app_vue.html")
    @app.get("/ui/routes/<rid>")
    def ui_edit_route_by_id(rid: str):
        return render_template("app_vue.html")
    @app.get("/ui/routes/new")
    def ui_new_route():
        return render_template("app_vue.html")
    @app.get("/ui/invoke")
    def ui_invoke():
        return render_template("app_vue.html")
    @app.get("/ui/settings")
    def ui_settings():
        return render_template("app_vue.html")



    return app


# For flask run
app = create_app()


















import json
import os
import sqlite3
import time
import uuid
from typing import Any, Dict, List, Optional

from .utils import fmt_ts


def _now() -> int:
    return int(time.time())


class Storage:
    def __init__(self, scripts_dir: str, db_path: str):
        self.scripts_dir = scripts_dir
        self.db_path = db_path
        os.makedirs(self.scripts_dir, exist_ok=True)
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        self._init_db()

    # ---------- DB ----------
    def _conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._conn() as con:
            con.execute(
                """
                CREATE TABLE IF NOT EXISTS scripts (
                    name TEXT PRIMARY KEY,
                    description TEXT DEFAULT '',
                    entry TEXT DEFAULT 'main',
                    call_params TEXT DEFAULT '',
                    call_params_mode TEXT DEFAULT 'form',
                    created_at INTEGER NOT NULL,
                    updated_at INTEGER NOT NULL
                )
                """
            )
            try:
                con.execute("ALTER TABLE scripts ADD COLUMN call_params TEXT DEFAULT ''")
            except sqlite3.OperationalError:
                pass
            try:
                con.execute("ALTER TABLE scripts ADD COLUMN call_params_mode TEXT DEFAULT 'form'")
            except sqlite3.OperationalError:
                pass
            con.execute(
                """
                CREATE TABLE IF NOT EXISTS routes (
                    id TEXT PRIMARY KEY,
                    name TEXT DEFAULT '',
                    description TEXT DEFAULT '',
                    params_example TEXT DEFAULT '',
                    path TEXT NOT NULL,
                    script TEXT NOT NULL,
                    entry TEXT DEFAULT 'main',
                    methods TEXT NOT NULL,
                    active INTEGER NOT NULL DEFAULT 1,
                    created_at INTEGER NOT NULL,
                    updated_at INTEGER NOT NULL
                )
                """
            )
            # 兼容旧版本缺失的列
            try:
                con.execute("ALTER TABLE routes ADD COLUMN name TEXT DEFAULT ''")
            except sqlite3.OperationalError:
                pass
            try:
                con.execute("ALTER TABLE routes ADD COLUMN description TEXT DEFAULT ''")
            except sqlite3.OperationalError:
                pass
            try:
                con.execute("ALTER TABLE routes ADD COLUMN params_example TEXT DEFAULT ''")
            except sqlite3.OperationalError:
                pass

            # Deduplicate existing routes by path (keep latest updated_at)
            try:
                dups = list(con.execute("SELECT path FROM routes GROUP BY path HAVING COUNT(*)>1"))
                for row in dups:
                    path = row["path"]
                    keep = con.execute(
                        "SELECT id FROM routes WHERE path=? ORDER BY updated_at DESC, rowid DESC LIMIT 1",
                        (path,)
                    ).fetchone()
                    if keep:
                        keep_id = keep["id"]
                        con.execute("DELETE FROM routes WHERE path=? AND id<>?", (path, keep_id))
                con.commit()
            except Exception:
                pass
            # Enforce unique path
            try:
                con.execute("CREATE UNIQUE INDEX IF NOT EXISTS uq_routes_path ON routes(path)")
            except Exception:
                pass
            con.execute("CREATE INDEX IF NOT EXISTS idx_routes_path ON routes(path)")
            con.commit()

            # Whitelist table
            con.execute("""
                CREATE TABLE IF NOT EXISTS allowed_modules (
                    name TEXT PRIMARY KEY,
                    created_at INTEGER NOT NULL
                )
            """)
            con.commit()

    # ------------- Scripts -------------
    def list_scripts(self, q: Optional[str] = None) -> List[Dict[str, Any]]:
        sql = "SELECT name, description, entry, created_at, updated_at FROM scripts"
        args: List[Any] = []
        if q:
            sql += " WHERE name LIKE ? OR description LIKE ?"
            pat = f"%{q}%"
            args.extend([pat, pat])
        sql += " ORDER BY updated_at DESC"
        items: List[Dict[str, Any]] = []
        with self._conn() as con:
            for row in con.execute(sql, args):
                name = row["name"]
                path = os.path.join(self.scripts_dir, name)
                size = os.path.getsize(path) if os.path.exists(path) else 0
                items.append({
                    "name": name,
                    "description": row["description"],
                    "entry": row["entry"],
                    "size": size,
                    "created_at": row["created_at"],
                    "created_at_fmt": fmt_ts(row["created_at"]),
                    "updated_at": row["updated_at"],
                    "updated_at_fmt": fmt_ts(row["updated_at"]),
                })
        return items

    def get_script(self, name: str) -> Optional[Dict[str, Any]]:
        safe_name = self._safe_script_name(name)
        path = os.path.join(self.scripts_dir, safe_name)
        with self._conn() as con:
            row = con.execute("SELECT name, description, entry, call_params, call_params_mode, created_at, updated_at FROM scripts WHERE name=?", (safe_name,)).fetchone()
        if not row or not os.path.exists(path):
            return None
        with open(path, 'r', encoding='utf-8') as f:
            content = f.read()
        size = os.path.getsize(path)
        params_text = row["call_params"] if "call_params" in row.keys() else None
        mode_text = row["call_params_mode"] if "call_params_mode" in row.keys() else None
        return {
            "name": safe_name,
            "description": row["description"],
            "entry": row["entry"],
            "content": content,
            "call_params": params_text if params_text is not None else "",
            "call_params_mode": (mode_text or "form"),
            "size": size,
            "created_at": row["created_at"],
            "created_at_fmt": fmt_ts(row["created_at"]),
            "updated_at": row["updated_at"],
            "updated_at_fmt": fmt_ts(row["updated_at"]),
        }

    def save_script(self, name: str, content: Optional[str] = None, *, description: Optional[str] = None, entry: Optional[str] = None, call_params: Optional[str] = None, call_params_mode: Optional[str] = None) -> Dict[str, Any]:
        safe_name = self._safe_script_name(name)
        path = os.path.join(self.scripts_dir, safe_name)
        now = _now()
        mode_normalized: Optional[str] = None
        if call_params_mode is not None:
            mode_normalized = (call_params_mode or "").strip().lower() or "form"
            if mode_normalized not in ("form", "json"):
                mode_normalized = "form"
        params_text = call_params if call_params is not None else None
        if params_text is not None and not isinstance(params_text, str):
            params_text = json.dumps(params_text, ensure_ascii=False)
        with self._conn() as con:
            exists = con.execute("SELECT name FROM scripts WHERE name=?", (safe_name,)).fetchone() is not None
            if not exists:
                con.execute(
                    "INSERT INTO scripts(name, description, entry, call_params, call_params_mode, created_at, updated_at) VALUES (?,?,?,?,?,?,?)",
                    (safe_name, description or "", entry or "main", params_text or "", mode_normalized or "form", now, now)
                )
            else:
                fields = []
                args: List[Any] = []
                if description is not None:
                    fields.append("description=?"); args.append(description)
                if entry is not None:
                    fields.append("entry=?"); args.append(entry)
                if params_text is not None:
                    fields.append("call_params=?"); args.append(params_text)
                if mode_normalized is not None:
                    fields.append("call_params_mode=?"); args.append(mode_normalized)
                fields.append("updated_at=?"); args.append(now)
                if fields:
                    sql = "UPDATE scripts SET " + ",".join(fields) + " WHERE name=?"
                    args.append(safe_name)
                    con.execute(sql, args)
            con.commit()
        if content is not None:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, 'w', encoding='utf-8') as f:
                f.write(content)
        meta = self.get_script(safe_name)
        assert meta is not None
        return meta

    def rename_script(self, old_name: str, new_name: str, content: Optional[str] = None, *, description: Optional[str] = None, entry: Optional[str] = None, call_params: Optional[str] = None, call_params_mode: Optional[str] = None) -> Dict[str, Any]:
        old_safe = self._safe_script_name(old_name)
        new_safe = self._safe_script_name(new_name)
        if old_safe == new_safe:
            # Nothing to rename; fall back to regular save/update
            return self.save_script(old_safe, content, description=description, entry=entry, call_params=call_params, call_params_mode=call_params_mode)
        old_path = os.path.join(self.scripts_dir, old_safe)
        new_path = os.path.join(self.scripts_dir, new_safe)
        if not os.path.exists(old_path):
            raise FileNotFoundError("script_not_found")
        if os.path.exists(new_path):
            raise FileExistsError("script_exists")
        now = _now()
        mode_normalized: Optional[str] = None
        if call_params_mode is not None:
            mode_normalized = (call_params_mode or "").strip().lower() or "form"
            if mode_normalized not in ("form", "json"):
                mode_normalized = "form"
        params_text = call_params if call_params is not None else None
        if params_text is not None and not isinstance(params_text, str):
            params_text = json.dumps(params_text, ensure_ascii=False)
        with self._conn() as con:
            row = con.execute(
                "SELECT description, entry, call_params, call_params_mode, created_at FROM scripts WHERE name=?",
                (old_safe,)
            ).fetchone()
            if not row:
                raise FileNotFoundError("script_not_found")
            new_desc = description if description is not None else row["description"]
            new_entry = entry if entry is not None else row["entry"]
            new_params = params_text if params_text is not None else (row["call_params"] if "call_params" in row.keys() else "")
            new_mode = mode_normalized if mode_normalized is not None else (row["call_params_mode"] if "call_params_mode" in row.keys() else "form")
            con.execute(
                "UPDATE scripts SET name=?, description=?, entry=?, call_params=?, call_params_mode=?, updated_at=? WHERE name=?",
                (new_safe, new_desc, new_entry, new_params or "", (new_mode or "form"), now, old_safe)
            )
            con.execute(
                "UPDATE routes SET script=?, updated_at=? WHERE script=?",
                (new_safe, now, old_safe)
            )
            con.commit()
        os.makedirs(os.path.dirname(new_path), exist_ok=True)
        os.replace(old_path, new_path)
        if content is not None:
            with open(new_path, 'w', encoding='utf-8') as f:
                f.write(content)
        meta = self.get_script(new_safe)
        assert meta is not None
        return meta

    def delete_script(self, name: str) -> bool:
        safe_name = self._safe_script_name(name)
        path = os.path.join(self.scripts_dir, safe_name)
        ok = False
        if os.path.exists(path):
            os.remove(path)
            ok = True
        with self._conn() as con:
            con.execute("DELETE FROM scripts WHERE name=?", (safe_name,))
            con.commit()
        return ok

    # ------------- Routes -------------
    def list_routes(self) -> List[Dict[str, Any]]:
        items: List[Dict[str, Any]] = []
        with self._conn() as con:
            for row in con.execute("SELECT id, name, description, params_example, path, script, entry, methods, active, created_at, updated_at FROM routes ORDER BY updated_at DESC"):
                items.append({
                    "id": row["id"],
                    "name": (row["name"] or ''),
                    "description": (row["description"] or ''),
                    "params_example": (row["params_example"] or ''),
                    "path": row["path"],
                    "script": row["script"],
                    "entry": row["entry"],
                    "methods": json.loads(row["methods"]) if row["methods"] else ["POST"],
                    "active": bool(row["active"]),
                    "created_at": row["created_at"],
                    "created_at_fmt": fmt_ts(row["created_at"]),
                    "updated_at": row["updated_at"],
                    "updated_at_fmt": fmt_ts(row["updated_at"]),
                })
        return items

    def add_route(self, route: Dict[str, Any]) -> Dict[str, Any]:
        now = _now()
        name = (route.get("name") or "").strip()
        description = (route.get("description") or "").strip()
        params_raw = route.get("params_example")
        if params_raw is None:
            params_example = ""
        elif isinstance(params_raw, str):
            params_example = params_raw
        else:
            params_example = json.dumps(params_raw, ensure_ascii=False)
        with self._conn() as con:
            exists = con.execute("SELECT id FROM routes WHERE path=?", (route["path"],)).fetchone()
            if exists:
                raise ValueError("route_path_exists")
            new_id = uuid.uuid4().hex
            con.execute(
                "INSERT INTO routes(id, name, description, params_example, path, script, entry, methods, active, created_at, updated_at) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (
                    new_id,
                    name,
                    description,
                    params_example,
                    route["path"],
                    route["script"],
                    route.get("entry", "main"),
                    json.dumps(route.get("methods", ["POST"])),
                    int(bool(route.get("active", True))),
                    now,
                    now,
                )
            )
            con.commit()
        r = {
            "id": new_id,
            "name": name,
            "description": description,
            "params_example": params_example,
            "path": route["path"],
            "script": route["script"],
            "entry": route.get("entry", "main"),
            "methods": route.get("methods", ["POST"]),
            "active": bool(route.get("active", True)),
            "created_at": now,
            "created_at_fmt": fmt_ts(now),
            "updated_at": now,
            "updated_at_fmt": fmt_ts(now),
        }
        return r

    def update_route(self, rid: str, patch: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        fields = []
        args: List[Any] = []
        if "name" in patch:
            fields.append("name=?"); args.append((patch.get("name") or "").strip())
        if "description" in patch:
            fields.append("description=?"); args.append((patch.get("description") or "").strip())
        if "params_example" in patch:
            raw = patch.get("params_example")
            if raw is None:
                params_val = ""
            elif isinstance(raw, str):
                params_val = raw
            else:
                params_val = json.dumps(raw, ensure_ascii=False)
            fields.append("params_example=?"); args.append(params_val)
        if "path" in patch:
            # path conflict check
            with self._conn() as con:
                ex = con.execute("SELECT id FROM routes WHERE path=? AND id<>?", (patch["path"], rid)).fetchone()
                if ex:
                    raise ValueError("route_path_exists")
        if "path" in patch:
            fields.append("path=?"); args.append(patch["path"])
        if "script" in patch:
            fields.append("script=?"); args.append(patch["script"])
        if "entry" in patch:
            fields.append("entry=?"); args.append(patch["entry"])
        if "methods" in patch:
            fields.append("methods=?"); args.append(json.dumps(patch["methods"]))
        if "active" in patch:
            fields.append("active=?"); args.append(int(bool(patch["active"])) )
        fields.append("updated_at=?"); args.append(_now())
        if not fields:
            return None
        with self._conn() as con:
            cur = con.execute("UPDATE routes SET " + ",".join(fields) + " WHERE id=?", args + [rid])
            if cur.rowcount == 0:
                return None
            con.commit()
        # Return fresh
        return next((r for r in self.list_routes() if r.get("id") == rid), None)

    def delete_route(self, rid: str) -> bool:
        with self._conn() as con:
            cur = con.execute("DELETE FROM routes WHERE id=?", (rid,))
            con.commit()
            return cur.rowcount > 0

    # ------------- Helpers -------------
    def _safe_script_name(self, name: str) -> str:
        base = os.path.basename(name)
        if not base.endswith('.py'):
            base += '.py'
        return base

    # ------------- Allowed Modules (Whitelist) -------------
    def list_allowed_modules(self) -> List[Dict[str, Any]]:
        items: List[Dict[str, Any]] = []
        with self._conn() as con:
            for row in con.execute("SELECT name, created_at FROM allowed_modules ORDER BY name ASC"):
                items.append({"name": row["name"], "created_at": row["created_at"], "created_at_fmt": fmt_ts(row["created_at"])})
        # Enrich with installed/version
        try:
            import importlib.util as _iu
            try:
                import importlib.metadata as _imd
            except Exception:
                _imd = None
            for it in items:
                spec = _iu.find_spec(it["name"]) if it["name"] else None
                it["installed"] = bool(spec)
                ver = None
                if _imd is not None:
                    try:
                        ver = _imd.version(it["name"])  # may raise
                    except Exception:
                        ver = None
                it["version"] = ver
        except Exception:
            pass
        return items

    def add_allowed_module(self, name: str) -> Dict[str, Any]:
        name = (name or "").strip()
        if not name:
            raise ValueError("empty_name")
        now = _now()
        with self._conn() as con:
            con.execute("INSERT OR IGNORE INTO allowed_modules(name, created_at) VALUES (?,?)", (name, now))
            con.commit()
        return {"name": name, "created_at": now, "created_at_fmt": fmt_ts(now)}

    def delete_allowed_module(self, name: str) -> bool:
        with self._conn() as con:
            cur = con.execute("DELETE FROM allowed_modules WHERE name=?", (name,))
            con.commit()
            return cur.rowcount > 0


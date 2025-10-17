import io, re
p='python_server/server/app.py'
with io.open(p,'r',encoding='utf-8') as f:
    c=f.read()
create_block='''    @app.post("/api/routes")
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
'''
update_block='''    @app.put("/api/routes/<rid>")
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
'''
# patch create
c = re.sub(r'\s*@app\.post\("/api/routes"\)[\s\S]*?return jsonify\(ok\(rid, r\)\[0\]\)\s*', create_block, c)
# patch update
c = re.sub(r'\s*@app\.put\("/api/routes/<rid>"\)[\s\S]*?return jsonify\(ok\(rid_req, r\)\[0\]\)\s*', update_block, c)
with io.open(p,'w',encoding='utf-8') as f:
    f.write(c)
print('PATCHED2')

import io
p='python_server/server/app.py'
with io.open(p,'r',encoding='utf-8') as f:
    c=f.read()
# replace create route block
c=c.replace(
    '        r = storage.add_route(body)\n        route_mgr._ensure_registered(r)\n        log_info("create_route", rid, id=r.get("id"), path=r.get("path"))\n        return jsonify(ok(rid, r)[0])\n',
    '        try:\n            r = storage.add_route(body)\n        except ValueError as e:\n            if str(e)=="route_path_exists":\n                return jsonify(err(rid, "route_path_exists", 40900, 409)[0]), 409\n            else:\n                raise\n        try:\n            route_mgr._ensure_registered(r)\n        except AssertionError:\n            pass\n        log_info("create_route", rid, id=r.get("id"), path=r.get("path"))\n        return jsonify(ok(rid, r)[0])\n')
# replace update route block
old='        r = storage.update_route(rid, patch)\n        if not r:\n            return jsonify(err(rid_req, "not_found", 40400, 404)[0]), 404\n        try:\n            route_mgr._ensure_registered(r)\n        except AssertionError:\n            pass\n        log_info("update_route", rid_req, id=rid, path=r.get("path"))\n        return jsonify(ok(rid_req, r)[0])\n'
new='        try:\n            r = storage.update_route(rid, patch)\n        except ValueError as e:\n            if str(e)=="route_path_exists":\n                return jsonify(err(rid_req, "route_path_exists", 40900, 409)[0]), 409\n            else:\n                raise\n        if not r:\n            return jsonify(err(rid_req, "not_found", 40400, 404)[0]), 404\n        try:\n            route_mgr._ensure_registered(r)\n        except AssertionError:\n            pass\n        log_info("update_route", rid_req, id=rid, path=r.get("path"))\n        return jsonify(ok(rid_req, r)[0])\n'
c=c.replace(old,new)
with io.open(p,'w',encoding='utf-8') as f:
    f.write(c)
print('UPDATED_OK')

from uuid import uuid4
from server.app import create_app

app = create_app()
client = app.test_client()

# 健康检查接口
health_resp = client.get('/healthz')
print('health', health_resp.status_code, health_resp.get_json(silent=True))

# 创建脚本样例（若已存在则覆盖内容）
script_body = {
    'name': 'hello.py',
    'entry': 'main',
    'description': '示例脚本',
    'content': "def main(params):\n    return {'message':'hi '+str(params.get('name','world'))}\n"
}
create_resp = client.post('/api/scripts', json=script_body)
create_json = create_resp.get_json(silent=True) or {}
if create_resp.status_code != 200:
    client.put(
        f"/api/scripts/{script_body['name']}",
        json={
            'entry': script_body['entry'],
            'description': script_body['description'],
            'content': script_body['content']
        }
    )
print('create', create_resp.status_code, create_json.get('data', {}).get('name', script_body['name']))

# 脚本列表查询
list_resp = client.get('/api/scripts?q=hello')
list_json = list_resp.get_json(silent=True) or {}
print('list', list_resp.status_code, len(list_json.get('data', [])))

# 脚本测试调用
test_resp = client.post('/api/scripts/hello.py:test', json={'params': {'name': 'FCC'}})
test_json = test_resp.get_json(silent=True) or {}
print('test', test_resp.status_code, test_json.get('data', {}).get('result'))

# 注册路由（使用随机路径避免重复）
route_path = f"/invoke/hello_{uuid4().hex[:8]}"
route_resp = client.post(
    '/api/routes',
    json={
        'name': f'冒烟路由 {route_path[-4:]}',
        'description': '冒烟用例路由',
        'params_example': '{"params":{"name":"smoke"}}',
        'path': route_path,
        'script': 'hello.py',
        'entry': 'main',
        'methods': ['POST'],
        'active': True
    }
)
route_json = route_resp.get_json(silent=True) or {}
route_id = route_json.get('data', {}).get('id')
print('route', route_resp.status_code, route_id or route_json)

# 触发路由执行
invoke_resp = client.post(route_path, json={'params': {'name': 'FCC'}})
invoke_json = invoke_resp.get_json(silent=True) or {}
print('invoke', invoke_resp.status_code, invoke_json.get('result', invoke_json))

# 触发路由执行（根节点直接传参兼容逻辑）
invoke_plain_resp = client.post(route_path, json={'name': 'RootUser'})
invoke_plain_json = invoke_plain_resp.get_json(silent=True) or {}
print('invoke_plain', invoke_plain_resp.status_code, invoke_plain_json.get('result', invoke_plain_json))

# UI 与 API 额外校验
ui_resp = client.get('/ui/invoke')
print('ui_invoke', ui_resp.status_code)
scripts_resp = client.get('/api/scripts')
print('api_scripts', scripts_resp.status_code, scripts_resp.get_json(silent=True))
whitelist_resp = client.get('/api/whitelist')
print('api_whitelist', whitelist_resp.status_code, whitelist_resp.get_json(silent=True))

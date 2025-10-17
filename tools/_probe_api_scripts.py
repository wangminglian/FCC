import sys, os
sys.path.insert(0, os.path.join(os.getcwd(), 'python_server'))
from server.app import create_app
app = create_app()
client = app.test_client()
r = client.get('/api/scripts', headers={})
print('status', r.status_code)
print('json?', r.is_json)
print(r.json)
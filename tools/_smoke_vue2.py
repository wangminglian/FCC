import sys, os
sys.path.insert(0, os.path.join(os.getcwd(), 'python_server'))
from server.app import create_app
app = create_app()
client = app.test_client()
resp = client.get('/ui/scripts')
print('ui_scripts', resp.status_code, 'len', len(resp.data))
print(resp.data.decode('utf-8')[:120])
import sys, os
sys.path.insert(0, os.path.join(os.getcwd(), 'python_server'))
from server.app import create_app
app = create_app()
client = app.test_client()
resp = client.get('/ui/scripts')
open('ui_dump.html','wb').write(resp.data)
print('wrote ui_dump.html', len(resp.data))
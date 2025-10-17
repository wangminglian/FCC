from server.app import create_app

app = create_app()
client = app.test_client()

# health
r = client.get('/healthz')
print('health', r.status_code, r.json)

# create script
body = {
  'name': 'hello.py',
  'entry': 'main',
  'description': '???',
  'content': "def main(params):\n    return {'message':'hi '+str(params.get('name','world'))}\n"
}
r = client.post('/api/scripts', json=body)
print('create', r.status_code, r.json['data']['name'])

# list scripts
r = client.get('/api/scripts?q=hello')
print('list', r.status_code, len(r.json['data']))

# test script
r = client.post('/api/scripts/hello.py:test', json={'params': {'name':'FCC'}})
print('test', r.status_code, r.json['data']['result'])

# add route
r = client.post('/api/routes', json={'path':'/invoke/hello', 'script':'hello.py', 'entry':'main', 'methods':['POST'], 'active':True})
print('route', r.status_code, r.json['data']['id'])

# invoke route
r = client.post('/invoke/hello', json={'params': {'name':'FCC'}})
print('invoke', r.status_code, r.json['result'])

from server.app import create_app
app = create_app()
client = app.test_client()

# Create route once
r1 = client.post('/api/routes', json={'path':'/invoke/hello','script':'hello.py','entry':'main','methods':['POST'],'active':True})
print('create1', r1.status_code)
# Try duplicate
r2 = client.post('/api/routes', json={'path':'/invoke/hello','script':'hello.py','entry':'main','methods':['POST'],'active':True})
print('create2', r2.status_code, r2.json)
# List count of that path
lst = client.get('/api/routes')
items = [x for x in lst.json['data'] if x['path']=='/invoke/hello']
print('path dup count', len(items))

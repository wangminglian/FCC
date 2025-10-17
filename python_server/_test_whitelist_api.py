from server.app import create_app
app = create_app()
client = app.test_client()
print('get whitelist', client.get('/api/whitelist').status_code)
print('add', client.post('/api/whitelist', json={'name':'requests'}).status_code)
print('list after add', client.get('/api/whitelist').json)

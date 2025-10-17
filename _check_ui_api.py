from server.app import create_app
app = create_app()
client = app.test_client()
print('ui_invoke', client.get('/ui/invoke').status_code)
print('api_scripts', client.get('/api/scripts').status_code, client.get('/api/scripts').json)
print('api_whitelist', client.get('/api/whitelist').status_code, client.get('/api/whitelist').json)

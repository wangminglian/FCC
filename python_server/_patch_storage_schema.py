import io
p='python_server/server/storage.py'
with io.open(p,'r',encoding='utf-8') as f:
    c=f.read()
needle='con.execute("CREATE INDEX IF NOT EXISTS idx_routes_path ON routes(path)")\n            con.commit()'
add='\n\n            # Whitelist table\n            con.execute("""\n                CREATE TABLE IF NOT EXISTS allowed_modules (\n                    name TEXT PRIMARY KEY,\n                    created_at INTEGER NOT NULL\n                )\n            """)\n            con.commit()'
if needle in c:
    c=c.replace(needle, needle+add)
with io.open(p,'w',encoding='utf-8') as f:
    f.write(c)
print('SCHEMA_OK')

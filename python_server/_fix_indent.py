import io
p='python_server/server/app.py'
with io.open(p,'r',encoding='utf-8') as f:
    c=f.read()
c=c.replace('\n@app.delete("/api/routes/<rid>")','\n    @app.delete("/api/routes/<rid>")')
with io.open(p,'w',encoding='utf-8') as f:
    f.write(c)
print('FIXED_INDENT')

import os, json, time
from urllib.request import urlopen, Request

ROOT = os.path.join(os.getcwd(), 'python_server', 'server', 'static', 'vendor')
MONACO_VER = '0.44.0'

def fetch(url):
    with urlopen(Request(url, headers={'User-Agent':'vendor-bot'}), timeout=30) as r:
        return r.read()

def write(rel, data):
    dst = os.path.join(ROOT, 'monaco-editor', rel.lstrip('/'))
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    with open(dst, 'wb') as f: f.write(data)
    print('wrote', rel, len(data))

list_url = f'https://data.jsdelivr.com/v1/package/npm/monaco-editor@{MONACO_VER}/flat'
obj = json.loads(fetch(list_url))
files = [it['name'].lstrip('/') for it in obj.get('files') or [] if it.get('name','').startswith('/min/vs/')]
base = f'https://cdn.jsdelivr.net/npm/monaco-editor@{MONACO_VER}/'
for name in files:
    url = base + name
    try:
        data = fetch(url)
    except Exception as e:
        print('skip', name, e)
        continue
    write(name, data)
print('monaco done, files', len(files))
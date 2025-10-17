import os, sys, json, time
from urllib.request import urlopen, Request
from urllib.error import URLError, HTTPError

ROOT = os.path.join(os.getcwd(), 'python_server', 'server', 'static', 'vendor')
VUE_VER = '3.4.21'
EP_VER = '2.7.8'
MONACO_VER = '0.44.0'

os.makedirs(ROOT, exist_ok=True)

def fetch(url):
    for i in range(2):
        try:
            with urlopen(Request(url, headers={'User-Agent':'vendor-bot'}), timeout=20) as r:
                return r.read()
        except Exception as e:
            if i==0: time.sleep(0.7); continue
            raise

def write(relpath, data):
    dst = os.path.join(ROOT, relpath)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    with open(dst, 'wb') as f: f.write(data)
    print('wrote', relpath, len(data))

# Vue (global build)
try:
    data = fetch(f'https://cdn.jsdelivr.net/npm/vue@{VUE_VER}/dist/vue.global.prod.min.js')
except Exception:
    data = fetch('https://unpkg.com/vue@3/dist/vue.global.prod.js')
write('vue/vue.global.prod.js', data)

# Element Plus
try:
    data = fetch(f'https://cdn.jsdelivr.net/npm/element-plus@{EP_VER}/dist/index.full.min.js')
except Exception:
    data = fetch('https://unpkg.com/element-plus/dist/index.full.min.js')
write('element-plus/index.full.min.js', data)

data = fetch(f'https://cdn.jsdelivr.net/npm/element-plus@{EP_VER}/dist/index.css')
write('element-plus/index.css', data)
# zh-cn locale (global i18n)
try:
    data = fetch(f'https://cdn.jsdelivr.net/npm/element-plus@{EP_VER}/dist/locale/zh-cn.min.js')
except Exception:
    data = fetch('https://unpkg.com/element-plus/dist/locale/zh-cn.min.js')
write('element-plus/locale/zh-cn.min.js', data)

# Monaco editor: download min/vs entire tree from jsDelivr listing
list_url = f'https://data.jsdelivr.com/v1/package/npm/monaco-editor@{MONACO_VER}/flat'
listing = fetch(list_url)
paths = [p for p in json.loads(listing) if p.startswith('min/vs/')]
# Ensure loader is first
paths_sorted = sorted(paths, key=lambda x: (0 if x.endswith('/loader.js') or x=='min/vs/loader.js' else 1, x))
base = f'https://cdn.jsdelivr.net/npm/monaco-editor@{MONACO_VER}/'
for p in paths_sorted:
    u = base + p
    try:
        data = fetch(u)
    except Exception as e:
        print('fail', p, e)
        continue
    write(p, data)
print('DONE')
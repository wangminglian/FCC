import urllib.request, json
url='https://data.jsdelivr.com/v1/package/npm/monaco-editor@0.44.0/flat'
with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent':'test'}), timeout=20) as r:
    data = r.read()
arr = json.loads(data)
print(type(arr), arr.keys())
for k,v in arr.items():
    print('k', k, 'type', type(v), 'len', (len(v) if hasattr(v,'__len__') else '-'))
    if isinstance(v, list):
        print('sample', v[:3])
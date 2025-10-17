import urllib.request, json
url='https://data.jsdelivr.com/v1/package/npm/monaco-editor@0.44.0/flat'
print('GET', url)
with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent':'test'}), timeout=20) as r:
    data = r.read()
print('status ok, bytes', len(data))
arr = json.loads(data)
print('parsed len', len(arr))
print('first', arr[0] if arr else None)
print('has vs?', any(x.startswith('min/vs/') for x in arr))
import re
p=r"python_server/server/templates/layout.html"
s=open(p,'r',encoding='utf-8').read()
new_api = (
"async function apiFetch(path, opts={}){\n"
"  const {baseUrl, apiKey} = cfg();\n"
"  const url = (baseUrl && path.startsWith('/')) ? (baseUrl + path) : path;\n"
"  const headers = Object.assign({'Content-Type': 'application/json'}, opts.headers || {});\n"
"  if (apiKey) headers['X-API-Key'] = apiKey;\n"
"  try {\n"
"    const res = await fetch(url, Object.assign({}, opts, {headers}));\n"
"    const text = await res.text();\n"
"    try { return {status: res.status, json: JSON.parse(text)}; }\n"
"    catch (e) { return {status: res.status, text}; }\n"
"  } catch (e) { return { status: 0, text: 'network_error: ' + e }; }\n"
"}"
)
s2 = re.sub(r"async function apiFetch\([^)]*\)\s*\{[\s\S]*?\n\s*\}", new_api, s)
open(p,'w',encoding='utf-8',newline='').write(s2)
print('patched apiFetch')
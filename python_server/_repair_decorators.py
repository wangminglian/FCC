import io, re
p='python_server/server/app.py'
with io.open(p,'r',encoding='utf-8') as f:
    lines=f.read().splitlines()

def guess_method(func_name: str, path: str) -> str:
    if func_name.startswith('api_get_') or func_name in {'api_list_routes','healthz'}:
        return 'get'
    if func_name.startswith('api_create_') or func_name in {'api_test_script','api_invoke','api_toggle_route'}:
        return 'post'
    if func_name.startswith('api_update_'):
        return 'put'
    if func_name.startswith('api_delete_'):
        return 'delete'
    if func_name.startswith('ui_') or func_name=='index':
        return 'get'
    # default to get
    return 'get'

out=[]
i=0
while i < len(lines):
    line = lines[i]
    m = re.match(r'\s*@app\.\("([^"]+)"\)\s*$', line)
    if m:
        # find next def line
        j=i+1
        func_name=None
        while j < len(lines):
            mdef = re.match(r'\s*def\s+([a-zA-Z0-9_]+)\s*\(', lines[j])
            if mdef:
                func_name = mdef.group(1)
                break
            j+=1
        path = m.group(1)
        method = guess_method(func_name or '', path)
        indent = re.match(r'^(\s*)', line).group(1)
        line = f"{indent}@app.{method}(\"{path}\")"
        out.append(line)
        i+=1
        continue
    else:
        out.append(line)
        i+=1

with io.open(p,'w',encoding='utf-8') as f:
    f.write('\n'.join(out)+"\n")
print('REPAIRED')

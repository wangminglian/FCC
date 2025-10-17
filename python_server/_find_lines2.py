import io
p = r'python_server/server/templates/script_edit.html'
with io.open(p, 'r', encoding='utf-8') as f:
    lines = f.read().splitlines()
for i,l in enumerate(lines, start=1):
    if '脚本名称' in l:
        print('script_edit.html', i)
    if 'IS_NEW_STATE' in l and 'let' in l:
        print('script_edit.html', i)
print('done')

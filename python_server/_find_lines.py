import io, re, sys
p = r'python_server/server/app.py'
with io.open(p, 'r', encoding='utf-8') as f:
    lines = f.read().splitlines()
for i,l in enumerate(lines, start=1):
    if 'def ui_new_script' in l:
        print('app.py', i)
    if 'time.strftime("script_%Y%m%d_%H%M%S.py")' in l:
        print('app.py', i)
print('done')

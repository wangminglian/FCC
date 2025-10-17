import re
b=open('ui_dump.html','rb').read()
for m in re.finditer(br'\(function\)\{', b):
    print('found at', m.start())
    s=max(0, m.start()-80); e=m.start()+60
    print(b[s:e])
    break
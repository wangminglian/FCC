import io, re
p=r"python_server/server/templates/app_vue.html"
s=open(p,'r',encoding='utf-8').read()
s=s.replace("return (params and getattr(params,'isNew',False)) and '#/scripts/new' or ('#/scripts/'+encodeURIComponent(params.name));",
           "return (params && params.isNew) ? '#/scripts/new' : ('#/scripts/' + encodeURIComponent(params.name));")
s=s.replace("return (params and getattr(params,'isNew',False)) and '#/routes/new' or ('#/routes/'+params.rid);",
           "return (params && params.isNew) ? '#/routes/new' : ('#/routes/' + params.rid);")
open(p,'w',encoding='utf-8',newline='').write(s)
print('fixed lines')
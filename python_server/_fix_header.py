import io, re
p='python_server/server/app.py'
with io.open(p,'r',encoding='utf-8') as f:
    c=f.read()
# Fix the header corruption where app.config line got polluted
c = re.sub(r"app = Flask\([\s\S]*?\)\s*\n\s*app\.config\[[\s\S]*?\]= cfg", "app = Flask(__name__, static_folder=\"static\", template_folder=\"templates\")\n    app.config[\"PYSV_CFG\"] = cfg", c)
with io.open(p,'w',encoding='utf-8') as f:
    f.write(c)
print('HEADER_FIXED')

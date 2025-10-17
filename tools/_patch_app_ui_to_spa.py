import io, sys, re, os
p = r"python_server/server/app.py"
with open(p, 'r', encoding='utf-8') as f:
    s = f.read()

def replace_block(s, start_pat, end_pat, new_block):
    m1 = re.search(start_pat, s)
    if not m1:
        print('start not found for', start_pat)
        return s
    m2 = re.search(end_pat, s[m1.start():])
    if not m2:
        print('end not found for', end_pat)
        return s
    a = m1.start()
    b = m1.start() + m2.start()
    return s[:a] + new_block + s[b:]

blocks = [
    (r"\n\s*@app.get\(\"/ui/scripts\"\)[\s\S]*?def ui_scripts\([\s\S]*?\n", r"\n\s*@app.get\(\"/ui/scripts/new\"\)",
     "\n    @app.get(\"/ui/scripts\")\n    def ui_scripts():\n        return render_template(\"app_vue.html\")\n"),
    (r"\n\s*@app.get\(\"/ui/scripts/new\"\)[\s\S]*?def ui_new_script\([\s\S]*?\n", r"\n\s*@app.get\(\"/ui/scripts/<path:name>\"\)",
     "\n    @app.get(\"/ui/scripts/new\")\n    def ui_new_script():\n        return render_template(\"app_vue.html\")\n"),
    (r"\n\s*@app.get\(\"/ui/scripts/<path:name>\"\)[\s\S]*?def ui_edit_script\([\s\S]*?\n", r"\n\s*@app.get\(\"/ui/routes\"\)",
     "\n    @app.get(\"/ui/scripts/<path:name>\")\n    def ui_edit_script(name: str):\n        return render_template(\"app_vue.html\")\n"),
    (r"\n\s*@app.get\(\"/ui/routes\"\)[\s\S]*?def ui_routes\([\s\S]*?\n", r"\n\s*@app.get\(\"/ui/routes/<rid>\"\)",
     "\n    @app.get(\"/ui/routes\")\n    def ui_routes():\n        return render_template(\"app_vue.html\")\n"),
    (r"\n\s*@app.get\(\"/ui/routes/<rid>\"\)[\s\S]*?def ui_edit_route_by_id\([\s\S]*?\n", r"\n\s*@app.get\(\"/ui/routes/new\"\)",
     "\n    @app.get(\"/ui/routes/<rid>\")\n    def ui_edit_route_by_id(rid: str):\n        return render_template(\"app_vue.html\")\n"),
    (r"\n\s*@app.get\(\"/ui/routes/new\"\)[\s\S]*?def ui_new_route\([\s\S]*?\n", r"\n\s*@app.get\(\"/ui/invoke\"\)",
     "\n    @app.get(\"/ui/routes/new\")\n    def ui_new_route():\n        return render_template(\"app_vue.html\")\n"),
    (r"\n\s*@app.get\(\"/ui/invoke\"\)[\s\S]*?def ui_invoke\([\s\S]*?\n", r"\n\s*@app.get\(\"/ui/settings\"\)",
     "\n    @app.get(\"/ui/invoke\")\n    def ui_invoke():\n        return render_template(\"app_vue.html\")\n"),
    (r"\n\s*@app.get\(\"/ui/settings\"\)[\s\S]*?def ui_settings\([\s\S]*?\n", r"\n\s*return app\b",
     "\n    @app.get(\"/ui/settings\")\n    def ui_settings():\n        return render_template(\"app_vue.html\")\n\n")
]
ns = s
for sp, ep, nb in blocks:
    ns = replace_block(ns, sp, ep, nb)

with open(p, 'w', encoding='utf-8', newline='') as f:
    f.write(ns)
print('app.py UI routes cleaned (phase2)')
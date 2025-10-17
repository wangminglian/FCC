import io, re
p='python_server/server/app.py'
with io.open(p,'r',encoding='utf-8') as f:
    lines=f.read().splitlines(True)

def find_block(lines, start_marker):
    s=None
    for i,l in enumerate(lines):
        if start_marker in l:
            s=i
            break
    if s is None:
        return None
    e=s+1
    while e < len(lines):
        if re.match(r'^\s*@app\.', lines[e]):
            break
        e+=1
    return s,e

blocks=[
    '@app.post("/api/whitelist/<name>:install")',
    '@app.post("/api/whitelist:install_missing")'
]
for marker in blocks:
    rng=find_block(lines, marker)
    if not rng:
        continue
    s,e=rng
    # build replacement text with proper indentation (4 spaces)
    if 'install_missing' not in marker:
        new='''    @app.post("/api/whitelist/<name>:install")
    def api_install_module(name: str):
        rid = gen_request_id()
        import sys, subprocess
        storage.add_allowed_module(name)

        body = request.get_json(silent=True) or {}
        spec = (body.get('spec') or name).strip()
        pre = bool(body.get('pre', False))
        index_url = (body.get('index_url') or '').strip()
        only_binary = bool(body.get('only_binary', True))
        upgrade = bool(body.get('upgrade', True))

        def _pip_cmd(pkgs):
            cmd = [sys.executable, '-m', 'pip', 'install']
            if upgrade:
                cmd.append('--upgrade')
            if only_binary:
                cmd += ['--only-binary', ':all:']
            if pre:
                cmd.append('--pre')
            if index_url:
                cmd += ['--index-url', index_url]
            cmd += pkgs
            return cmd

        def _run(cmd):
            return subprocess.run(cmd, capture_output=True, text=True)

        def _ensure_pip():
            out = []
            cp1 = _run([sys.executable, '-m', 'ensurepip', '--upgrade'])
            out.append({'cmd': [sys.executable, '-m', 'ensurepip', '--upgrade'], 'returncode': cp1.returncode, 'stdout': cp1.stdout[-1000:], 'stderr': cp1.stderr[-1000:]})
            cp2 = _run([sys.executable, '-m', 'pip', 'install', '--upgrade', 'pip', 'setuptools', 'wheel'])
            out.append({'cmd': [sys.executable, '-m', 'pip', 'install', '--upgrade', 'pip', 'setuptools', 'wheel'], 'returncode': cp2.returncode, 'stdout': cp2.stdout[-1000:], 'stderr': cp2.stderr[-1000:]})
            return out

        # first attempt
        cmd = _pip_cmd([spec])
        cp = _run(cmd)
        detail = {'cmd': cmd, 'returncode': cp.returncode, 'stdout': cp.stdout[-4000:], 'stderr': cp.stderr[-4000:]}
        if cp.returncode != 0 and ('No module named pip' in (cp.stderr or '')):
            boot = _ensure_pip()
            # retry
            cp = _run(_pip_cmd([spec]))
            detail = {'bootstrap': boot, 'cmd': _pip_cmd([spec]), 'returncode': cp.returncode, 'stdout': cp.stdout[-4000:], 'stderr': cp.stderr[-4000:]}
        if cp.returncode == 0:
            return jsonify(ok(rid, detail)[0])
        return jsonify(err(rid, 'pip_install_failed', 50020, 500, detail)[0]), 500
'''
    else:
        new='''    @app.post("/api/whitelist:install_missing")
    def api_install_missing():
        rid = gen_request_id()
        import sys, subprocess
        body = request.get_json(silent=True) or {}
        pre = bool(body.get('pre', False))
        index_url = (body.get('index_url') or '').strip()
        only_binary = bool(body.get('only_binary', True))
        upgrade = bool(body.get('upgrade', True))

        names = [x['name'] for x in storage.list_allowed_modules() if not x.get('installed')]

        def _pip_cmd(pkgs):
            cmd = [sys.executable, '-m', 'pip', 'install']
            if upgrade:
                cmd.append('--upgrade')
            if only_binary:
                cmd += ['--only-binary', ':all:']
            if pre:
                cmd.append('--pre')
            if index_url:
                cmd += ['--index-url', index_url]
            cmd += pkgs
            return cmd

        def _run(cmd):
            return subprocess.run(cmd, capture_output=True, text=True)

        def _ensure_pip():
            out = []
            cp1 = _run([sys.executable, '-m', 'ensurepip', '--upgrade'])
            out.append({'cmd': [sys.executable, '-m', 'ensurepip', '--upgrade'], 'returncode': cp1.returncode, 'stdout': cp1.stdout[-1000:], 'stderr': cp1.stderr[-1000:]})
            cp2 = _run([sys.executable, '-m', 'pip', 'install', '--upgrade', 'pip', 'setuptools', 'wheel'])
            out.append({'cmd': [sys.executable, '-m', 'pip', 'install', '--upgrade', 'pip', 'setuptools', 'wheel'], 'returncode': cp2.returncode, 'stdout': cp2.stdout[-1000:], 'stderr': cp2.stderr[-1000:]})
            return out

        results = []
        # Try one run; if pip missing, bootstrap once then retry remaining
        pip_ready = True
        # probe
        cp_probe = _run([sys.executable, '-m', 'pip', '--version'])
        if cp_probe.returncode != 0 and ('No module named pip' in (cp_probe.stderr or '')):
            pip_ready = False
        boot_log = None
        if not pip_ready:
            boot_log = _ensure_pip()
        for n in names:
            cmd = _pip_cmd([n])
            cp = _run(cmd)
            rec = {'name': n, 'cmd': cmd, 'returncode': cp.returncode, 'stdout': cp.stdout[-1000:], 'stderr': cp.stderr[-1000:]}
            results.append(rec)
        data = {'installed': results}
        if boot_log is not None:
            data['bootstrap'] = boot_log
        return jsonify(ok(rid, data)[0])
'''
    new_lines=new.splitlines(True)
    lines = lines[:s] + new_lines + lines[e:]

with io.open(p,'w',encoding='utf-8') as f:
    f.write(''.join(lines))
print('PATCH_PIP_FALLBACK_OK')

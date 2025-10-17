import io, re
p='python_server/server/app.py'
with io.open(p,'r',encoding='utf-8') as f:
    lines=f.read().splitlines(True)

def replace_block(lines, start_marker):
    # find start
    s=None
    for i,l in enumerate(lines):
        if start_marker in l:
            s=i
            break
    if s is None:
        return lines
    # find end: next line starting with decorator @app.
    e=s+1
    while e < len(lines):
        if re.match(r'^\s*@app\.', lines[e]):
            break
        e+=1
    # build new block according to marker
    if '"/api/whitelist/<name>:install"' in lines[s]:
        new = (
            "    @app.post(\"/api/whitelist/<name>:install\")\n"
            "    def api_install_module(name: str):\n"
            "        rid = gen_request_id()\n"
            "        import sys, subprocess\n"
            "        storage.add_allowed_module(name)\n\n"
            "        body = request.get_json(silent=True) or {}\n"
            "        spec = (body.get('spec') or name).strip()\n"
            "        pre = bool(body.get('pre', False))\n"
            "        index_url = (body.get('index_url') or '').strip()\n"
            "        only_binary = bool(body.get('only_binary', True))\n"
            "        upgrade = bool(body.get('upgrade', True))\n"
            "        cmd = [sys.executable, '-m', 'pip', 'install']\n"
            "        if upgrade: cmd.append('--upgrade')\n"
            "        if only_binary: cmd += ['--only-binary', ':all:']\n"
            "        if pre: cmd.append('--pre')\n"
            "        if index_url: cmd += ['--index-url', index_url]\n"
            "        cmd.append(spec)\n"
            "        try:\n"
            "            cp = subprocess.run(cmd, capture_output=True, text=True)\n"
            "            out = {'returncode': cp.returncode, 'stdout': cp.stdout[-4000:], 'stderr': cp.stderr[-4000:], 'cmd': cmd}\n"
            "            if cp.returncode == 0:\n"
            "                return jsonify(ok(rid, out)[0])\n"
            "            else:\n"
            "                return jsonify(err(rid, 'pip_install_failed', 50020, 500, out)[0]), 500\n"
            "        except Exception as e:\n"
            "            return jsonify(err(rid, f'pip_exception: {e}', 50021, 500)[0]), 500\n"
            )
    else:
        new = (
            "    @app.post(\"/api/whitelist:install_missing\")\n"
            "    def api_install_missing():\n"
            "        rid = gen_request_id()\n"
            "        lst = storage.list_allowed_modules()\n"
            "        names = [x['name'] for x in lst if not x.get('installed')]\n"
            "        import sys, subprocess\n"
            "        body = request.get_json(silent=True) or {}\n"
            "        pre = bool(body.get('pre', False))\n"
            "        index_url = (body.get('index_url') or '').strip()\n"
            "        only_binary = bool(body.get('only_binary', True))\n"
            "        upgrade = bool(body.get('upgrade', True))\n"
            "        results = []\n"
            "        for n in names:\n"
            "            cmd = [sys.executable, '-m', 'pip', 'install']\n"
            "            if upgrade: cmd.append('--upgrade')\n"
            "            if only_binary: cmd += ['--only-binary', ':all:']\n"
            "            if pre: cmd.append('--pre')\n"
            "            if index_url: cmd += ['--index-url', index_url]\n"
            "            cmd.append(n)\n"
            "            try:\n"
            "                cp = subprocess.run(cmd, capture_output=True, text=True)\n"
            "                results.append({'name': n, 'returncode': cp.returncode, 'stdout': cp.stdout[-1000:], 'stderr': cp.stderr[-1000:], 'cmd': cmd})\n"
            "            except Exception as e:\n"
            "                results.append({'name': n, 'error': str(e)})\n"
            "        return jsonify(ok(rid, {'installed': results})[0])\n"
            )
    new_lines = new.splitlines(True)
    return lines[:s] + new_lines + lines[e:]

lines = replace_block(lines, '@app.post("/api/whitelist/<name>:install")')
lines = replace_block(lines, '@app.post("/api/whitelist:install_missing")')
with io.open(p,'w',encoding='utf-8') as f:
    f.write(''.join(lines))
print('INSTALLERS_REWRITTEN')

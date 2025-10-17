import io, re, sys, os
p = r"python_server/server/templates/app_vue.html"
s = open(p,'r',encoding='utf-8').read()
# locate ScriptEditView block between 'const ScriptEditView = {' and '\n  };' that precedes RoutesView
m1 = re.search(r"const\s+ScriptEditView\s*=\s*\{", s)
m2 = re.search(r"\n\s*const\s+RoutesView\s*=\s*\{", s)
if not m1 or not m2:
    print('markers not found', bool(m1), bool(m2)); sys.exit(1)
head = s[:m1.start()]
rest = s[m2.start():]
new_block = r'''const ScriptEditView = {
    name:'ScriptEditView',
    props:['routeParams'],
    setup(props){
      const isNew = ref(!!(props.routeParams && props.routeParams.isNew));
      const name = ref(props.routeParams?.name || (new Date()).toISOString().replace(/[:T]/g,'').slice(0, 15)+'.py');
      const origName = ref(name.value);
      const description = ref('');
      const content = ref('');
      const params = ref('{ "name": "world" }');
      const result = ref('');
      const editorRef = ref(null); let editor = null;
      const jsonRef = ref(null); let jsonEditor = null;
      async function init(){
        if(!isNew.value && name.value){
          const r = await apiFetch('/api/scripts/'+encodeURIComponent(name.value));
          if(r.status===200){ description.value = r.json.data?.description||''; content.value = r.json.data?.content||''; origName.value = r.json.data?.name || name.value; }
        } else {
          content.value = content.value || [
            'def main(params):',
            '    """Example Python script. Edit and save to test.\\n    params: dict from request body"""',
            "    name = (params or {}).get('name','world')",
            "    return {'message': f'hello {name}'}",
            ''
          ].join('\n');
        }
        const monaco = await ensureMonaco();
        editor = monaco.editor.create(editorRef.value, { value: content.value||'', language: 'python', theme:'vs', automaticLayout:true, minimap:{enabled:false} });
        editor.onDidChangeModelContent(()=>{ content.value = editor.getValue(); });
        jsonEditor = monaco.editor.create(jsonRef.value, { value: params.value||'', language: 'json', theme:'vs', automaticLayout:true, minimap:{enabled:false} });
        jsonEditor.onDidChangeModelContent(()=>{ params.value = jsonEditor.getValue(); });
        watch(content, (v)=>{ if(editor && editor.getValue()!==v) editor.setValue(v||''); });
        watch(params, (v)=>{ if(jsonEditor && jsonEditor.getValue()!==v) jsonEditor.setValue(v||''); });
      }
      async function save(andTest){
        const nm = (name.value||'').trim();
        if(!nm){ return Alert('请输入脚本名','warning'); }
        let r;
        if(isNew.value){
          r = await apiFetch('/api/scripts', {method:'POST', body: JSON.stringify({name: nm, description: description.value, content: content.value, entry:'main'})});
        } else if(nm !== origName.value){
          const rCreate = await apiFetch('/api/scripts', {method:'POST', body: JSON.stringify({name: nm, description: description.value, content: content.value, entry:'main'})});
          if(rCreate.status!==200){ return Alert((rCreate.json?.message||rCreate.text||'重命名失败'), 'error'); }
          const rDel = await apiFetch('/api/scripts/'+encodeURIComponent(origName.value), {method:'DELETE'});
          if(rDel.status!==200){ return Alert('旧脚本删除失败: '+(rDel.json?.message||rDel.text),'warning'); }
          r = rCreate; origName.value = nm; navTo('script-edit', {name:nm});
        } else {
          r = await apiFetch('/api/scripts/'+encodeURIComponent(nm), {method:'PUT', body: JSON.stringify({description: description.value, content: content.value})});
        }
        if(r.status===200){ isNew.value = false; name.value = nm; andTest? await testRun() : Alert(t('scripts.saved'), 'success'); }
        else { Alert(t('scripts.saveFailed')+': '+(r.json?.message||r.text), 'error'); }
      }
      async function testRun(){
        if(isNew.value){ Alert('请先保存脚本再测试','warning'); return; }
        let body; try{ body = JSON.parse(params.value||'{}'); }catch(e){ return Alert('JSON 解析失败: '+e, 'error'); }
        const r = await apiFetch('/api/scripts/'+encodeURIComponent(name.value)+':test', {method:'POST', body: JSON.stringify({params: body})});
        result.value = JSON.stringify(r.json||r.text, null, 2);
      }
      function back(){ navTo('scripts'); }
      onMounted(init);
      return { t, isNew, name, origName, description, content, params, result, save, testRun, back, editorRef, jsonRef };
    },
    template: `
      <div class="row">
        <div class="col card"><div class="card-body">
          <label>脚本名称</label>
          <el-input v-model="name" placeholder="请输入脚本名，如 hello.py" />
          <label>描述</label>
          <el-input v-model="description" />
          <label style="margin-top:8px;">脚本内容</label>
          <div ref="editorRef" style="height:360px; border:1px solid #e5e7eb; border-radius:8px;"></div>
          <div style="margin-top:10px; display:flex; gap:10px;">
            <el-button type="primary" @click="save(false)">{{ t('common.save') }}</el-button>
            <el-button @click="save(true)">{{ t('common.saveAndTest') }}</el-button>
            <el-button @click="back">{{ t('common.back') }}</el-button>
          </div>
        </div></div>
        <div class="col card"><div class="card-body">
          <label>参数(JSON)</label>
          <div ref="jsonRef" style="height:160px; border:1px solid #e5e7eb; border-radius:8px;"></div>
          <label>输出/日志</label>
          <pre style="min-height:160px;">{{ result }}</pre>
        </div></div>
      </div>
    `
  };'''

ns = head + new_block + rest
open(p,'w',encoding='utf-8',newline='').write(ns)
print('patched ScriptEditView block')
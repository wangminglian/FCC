const messages = {
    zh: {
      common: { add:'新增', edit:'编辑', delete:'删除', save:'保存', saveAndTest:'保存并测试', back:'返回列表', ok:'确定', cancel:'取消', loading:'加载中...', none:'暂无数据' },
      nav: { scripts:'脚本', routes:'路由', invoke:'调用测试', settings:'设置' },
      scripts: { title:'脚本列表', search:'按脚本名或描述搜索', add:'新增脚本', name:'名称', desc:'描述', created:'创建时间', updated:'更新时间', size:'大小', entry:'入口', ops:'操作', confirmDel:'删除脚本 ', saved:'已保存', saveFailed:'保存失败', test:'保存并测试', editTitle:'脚本编辑: ' },
      routes: { title:'路由列表', tip:'动态路由，匹配 /invoke/*', add:'新增路由', path:'路径', methods:'请求方法', script:'脚本', entry:'入口', status:'状态', active:'启用', inactive:'停用', toggleTo:'切换', confirmDel:'删除路由?', saved:'已保存', failed:'失败', scriptSearch:'按名称或描述搜索脚本', recentGroup:'最近使用', allGroup:'全部脚本', previewTitle:'脚本详情', previewDesc:'描述', previewEntry:'默认入口', previewUpdated:'更新时间', previewSize:'脚本大小' },
      invoke: { title:'调用测试', pick:'选择路由', custom:'自定义 Path', req:'请求体(JSON)', send:'发送请求', resp:'响应' },
      settings: { local:'前端设置（本地）', baseUrl:'BaseURL', apiKey:'API Key', saveLocal:'保存浏览器设置', note:'仅保存在浏览器 localStorage，不影响服务端配置',
                 wl:'脚本运行白名单 / 依赖管理', module:'模块名，如 requests', add:'添加', installAll:'安装全部缺失', refresh:'刷新', pip:'PIP 镜像', onlyBin:'仅安装二进制（避免本地编译）', preRel:'允许预发布版本', installed:'已安装', version:'版本', ops:'操作', install:'安装', remove:'移除', savedIdx:'已保存PIP镜像', busyAll:'批量安装缺失模块...', routerMode:'前端路由模式', history:'History', hash:'Hash', lang:'语言', zh:'中文', en:'English' }
    },
    en: {
      common: { add:'Add', edit:'Edit', delete:'Delete', save:'Save', saveAndTest:'Save & Test', back:'Back', ok:'OK', cancel:'Cancel', loading:'Loading...', none:'No data' },
      nav: { scripts:'Scripts', routes:'Routes', invoke:'Invoke', settings:'Settings' },
      scripts: { title:'Scripts', search:'Search by name or description', add:'New Script', name:'Name', desc:'Description', created:'Created', updated:'Updated', size:'Size', entry:'Entry', ops:'Actions', confirmDel:'Delete script ', saved:'Saved', saveFailed:'Save failed', test:'Save & Test', editTitle:'Edit Script: ' },
      routes: { title:'Routes', tip:'Dynamic routes matching /invoke/*', add:'New Route', path:'Path', methods:'Methods', script:'Script', entry:'Entry', status:'Status', active:'Active', inactive:'Inactive', toggleTo:'Toggle', confirmDel:'Delete route?', saved:'Saved', failed:'Failed', scriptSearch:'Search by name or description', recentGroup:'Recently used', allGroup:'All scripts', previewTitle:'Script details', previewDesc:'Description', previewEntry:'Default entry', previewUpdated:'Updated at', previewSize:'Script size' },
      invoke: { title:'Invoke Test', pick:'Select Route', custom:'Custom Path', req:'Request JSON', send:'Send', resp:'Response' },
      settings: { local:'Frontend Settings (Local)', baseUrl:'BaseURL', apiKey:'API Key', saveLocal:'Save Browser Settings', note:'Saved in localStorage only',
                 wl:'Whitelist / Dependencies', module:'Module name, e.g. requests', add:'Add', installAll:'Install Missing', refresh:'Refresh', pip:'PIP Index', onlyBin:'Only Binary (avoid building)', preRel:'Allow Pre-release', installed:'Installed', version:'Version', ops:'Actions', install:'Install', remove:'Remove', savedIdx:'Saved PIP Index', busyAll:'Installing missing modules...', routerMode:'Router Mode', history:'History', hash:'Hash', lang:'Language', zh:'中文', en:'English' }
  };\n

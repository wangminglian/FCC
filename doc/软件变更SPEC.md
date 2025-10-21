## 路由界面一键复制优化
### 优化类型:[功能]
### 用户描述：
	用户希望在路由界面查看案例和路由地址时提供一键复制功能。
### 代码定位:
	python_server/server/templates/app_vue.html（路由展示区域）
### 原因分析:
	现有路由界面缺少复制入口，手动复制操作繁琐。
### 修改内容：
	已在 Vue 路由界面封装通用剪贴板方法，并为案例内容与路由地址新增一键复制按钮，配合 Element Plus 提示与禁用状态。
### 产生影响：
	复制操作变为一键触发，用户无需手动选择文本，需关注浏览器剪贴板授权提示。
### 是否回归:待回归

## 路由界面新增路由报错
### 优化类型:[BUG]
### 用户描述：
	用户点击“新增路由”后界面无响应，控制台报错：TypeError: Cannot read properties of undefined (reading 'length')。
### 代码定位:
	python_server/server/templates/app_vue.html（RoutesView 组件分页计算）
### 原因分析:
	pagedRoutes 计算属性未对 filteredRoutes.value 的非数组情况做保护，在视图切换时出现 undefined.length 异常。
### 修改内容：
	为 pagedRoutes 计算引入数组兜底处理，所有长度计算前统一通过 Array.isArray 校验并给出默认值。
### 产生影响：
	新增/编辑路由流程恢复正常，分页逻辑在空数据或销毁阶段也能稳定运行。
### 是否回归:待回归

## 路由界面复制按钮报错
### 优化类型:[BUG]
### 用户描述：
	用户触发复制按钮时报错 ReferenceError: clipboardBusy is not defined。
### 代码定位:
	python_server/server/templates/app_vue.html（RoutesView 组件 setup 返回值）
### 原因分析:
	剪贴板状态引用仅在 ScriptsView 中定义，RoutesView 模板使用时未声明，导致运行时引用未定义。
### 修改内容：
	移除 ScriptsView 中无用的剪贴板解构，并在 RoutesView 中引入 useClipboard，返回 clipboardBusy 与 copyRoute 方法共用。
### 产生影响：
	路由列表的一键复制按钮可正常使用，避免再出现引用错误。
### 是否回归:待回归

## 路由界面批量删除能力
### 优化类型:[功能]
### 用户描述：
	用户希望在路由界面勾选多个路由并一次性删除，减少逐条操作的时间。
### 代码定位:
	python_server/server/templates/app_vue.html（RoutesView 列表与文案模块）
### 原因分析:
	原路由列表仅支持单条删除，没有复选框和批量操作入口，无法快速清理多条记录。
### 修改内容：
	在 RoutesView 引入 Element Plus 选择列、批量删除按钮以及相关状态管理，补充多语言文案并统一刷新时的选中状态。
### 产生影响：
	路由列表可一键批量删除选中记录，交互期间会显示加载遮罩并提示删除结果，需关注真实接口的权限校验。
### 是否回归:待回归

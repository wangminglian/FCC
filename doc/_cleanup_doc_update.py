import io, re
p = r'doc\\python脚本服务器需求文档.md'
with io.open(p, 'r', encoding='utf-8') as f:
    c = f.read()
# Replace 7.1 section wholesale
new_71 = """### 7.1 脚本（Script）`/api/scripts` 列表与详情返回（节选）
```json
{
  "name": "script_name.py",
  "entry": "main",
  "description": "示例脚本",
  "size": 1024,
  "created_at": 1625097600,
  "created_at_fmt": "2021-07-01 00:00:00",
  "updated_at": 1625184000,
  "updated_at_fmt": "2021-07-02 00:00:00"
}
```
"""
c = re.sub(r"### 7\.1 脚本（Script）[\s\S]*?### 7\.2", new_71 + "### 7.2 路由（Route）\n", c)
# Dedup headings with repeated titles
c = c.replace('### 8.2 路由管理 路由管理', '### 8.2 路由管理')
c = c.replace('## 12. 部署与运行（Linux）. 部署与运行（Linux）', '## 12. 部署与运行（Linux）')
c = c.replace('## 16. 风险与应对. 风险与应对', '## 16. 风险与应对')
with io.open(p, 'w', encoding='utf-8') as f:
    f.write(c)
print('FIXED')

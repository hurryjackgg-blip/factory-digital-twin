# 连续工艺版前端运行包

这是与 `完整厂房_连续工艺联动.blend` 对应的浏览器资源包。网页读取的是 glTF Binary（`.glb`），不是 Blender `.blend`，也不会读取 CAD STEP。

## 启动

1. 在本目录执行 `恢复前端资源.ps1`，恢复被拆分的大 GLB 文件；脚本会校验 SHA256。
2. 在本目录运行 `启动前端.cmd`，或执行 `python -m http.server 8766`。
3. 浏览器访问 `http://127.0.0.1:8766/`。

如果只想交给前端开发人员，可以只发本目录；建模人员继续使用同仓库的 `continuous-factory-handoff`。

网页启动时默认加载总览资源；精细 CAD 按设备点击加载。

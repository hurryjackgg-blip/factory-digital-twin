# 三维模型资源

当前前端使用 Three.js 程序化工业设备组件完成可运行场景：钢制机架、滚筒输送机、减速电机、料斗、视觉检测舱、六轴机器人、安全围栏、控制柜和动态物料。它不依赖外部模型文件，适合课程设计开箱运行。

设备节点使用固定编号：

```text
FEEDER_001
CONVEYOR_001
MOTOR_001
VISION_001
ROBOT_001
PACKER_001
```

## 替换为真实 GLB 的流程

如果需要更接近现场照片的效果，建议使用 Blender/3ds Max 建模后导出 GLB：

1. 按设备拆分 `FEEDER_001.glb`、`CONVEYOR_001.glb`、`MOTOR_001.glb` 等模型，单位统一为米，应用旋转和缩放。
2. 在 Blender Outliner 中把根节点命名为设备编号，运动部件命名为 `rollers`、`belt`、`arm` 等可动画节点。
3. 使用 glTF 2.0 + Draco 压缩导出到 `models/gltf/`，纹理使用 PNG/JPEG，单个设备建议控制在 5-15 MB。
4. 在 `ThreeScene.vue` 中用 `GLTFLoader` 替换对应程序化设备构造函数，保留 `userData.deviceCode`，实时状态即可继续驱动颜色、动画和选中高亮。
5. 课程设计演示优先准备输送机、电机、视觉检测舱三个高频资产，其他设备可继续使用程序化模型。

当前程序化场景已经提供真实模型所需的交互边界：OrbitControls 视角、设备拾取、状态颜色、动态滚筒/物料/机械臂和整线状态联动。

# 三维模型资产

## 设备清单（21 个 GLB，文件名 = deviceCode）

| 产线 | 资产 |
|---|---|
| LINE_001 | CONVEYOR_001、MOTOR_001、FEEDER_001、VISION_001、ROBOT_001、PACKER_001 |
| LINE_002 | CONVEYOR_002、MOTOR_002、FEEDER_002、WEIGH_002、SORTER_002、PACKER_002 |
| LINE_003 | CONVEYOR_003、MOTOR_003、FEEDER_003、ROBOT_003、VISION_003、PALLETIZER_003 |
| 各线公用 | PLC_001、PLC_002、PLC_003 |

## 单位与坐标

- 单位：米，Blender unit_settings.scale_length = 1.0
- 导出：glTF 2.0、GLB、export_yup = True
- 每台设备的根节点是空物体，名称 = deviceCode
- 根节点原点 = 设备落地面中心（Z = 0 贴地）
- **几何用绝对世界坐标**，加载后直接 scene.add()，位置尺寸全对

## 节点命名（前端按名字找）

| 节点名 | 类型 | 含义 | 驱动方式 |
|---|---|---|---|
| roller_000..021 | Mesh | 单根滚筒 | rotation.z（轴已烘进网格） |
| status_light | Mesh | 状态指示灯 | 改 material.color 和 emissive |
| joint_base / joint_shoulder / joint_elbow / joint_wrist | Empty | 机器人关节 | 四元数叠加，别直接覆盖 |
| shaft | Mesh | 电机输出轴 | rotation.x |
| film_roll | Mesh | 封口机膜卷 | rotation.z |
| wrist / rotary_table | Mesh | 旋转件 | rotation.y |

## 元数据

根节点及所有子节点都带自定义属性 `deviceCode`（经 export_extras 写入 glTF extras），
根节点另有 `deviceType`。**拾取应读 userData.deviceCode，不要靠节点名匹配。**

## 两件前端必须知道的事

1. **不需要 DRACOLoader。** 模型未压缩。若要用 Draco，必须先 setDRACOLoader()
   并部署 draco_decoder.wasm，否则加载直接失败。
2. 当前页面使用的 `gltf/factory_line_scene.glb` **自带一段约 12 秒、30 条轨道的动画**，
   包括吸盘上料、托板升降、压头下压、电机轴旋转、物料输送和质检剔除。
   前端 `apps/web/src/components/modelMotion.ts` 将轨道按设备拆分，依据实时遥测控制播放、暂停与相对速度；
   断线、离线、故障、联锁和点动到期时暂停，恢复运行后从原姿态继续。
   `PRESS_001` 映射到系统中的 `ROBOT_001`（压印成型单元），不修改原始模型资产。
   带面原本没有 UV/纹理，前端动态补充条纹纹理并随物料位移滚动，同时旋转带轮。
   物料在带端逐个循环，上料采用首个完整取放周期，避免导出动画循环时整批物料跳回。
   目前为可视化联动，不是物理仿真；没有设备位置/工序相位遥测，不能保证真实物料逐件追踪。

### 前端动作验证

在 `apps/web` 目录运行 `npm run test:models` 和 `npm run build`。
测试直接加载交付 GLB，覆盖下压、上料、输送、单机点动、暂停恢复、速度比例、断线保护和循环衔接。

## 遥测字段换算（单位待确认）

| 设备 | 字段 | 单位（推测） | 换算 |
|---|---|---|---|
| CONVEYOR | speed | mm/s? | ω = speed × 0.001 / 0.12 |
| MOTOR | speed | rpm | ω = speed / 60 × 2π |

## 源文件

`blender/工厂传送带.blend`（Blender 5.2.2 LTS）

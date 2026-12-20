# 可选工具与格式专项检查

只在输入与目标匹配时使用对应小节。可用软件自带的检查器、工程记录和同机位截图完成通用验收。无需为运行脚本转换工程。

首轮工具的输入、退出码和选装依赖见[自动化检查](automation.md)。

## 坐标测量与 GLB 检查

按任务单独选用下列命令。第一条用于测量表，第二条用于 GLB 文件，第三条仅供维护脚本时自测。以下 Python 命令从技能目录运行，使用 Python 3.10+ 标准库，路径替换为项目文件。先确认输入文件与模板示例不同。

~~~sh
python scripts/compare_landmarks.py measurements.json
python scripts/inspect_glb.py --deep --compare rest.glb arms-down.glb
python -B -m unittest discover -s tests
~~~

- 示例标记和重复机位会被拒绝。单独运行测量脚本只检查已输入点。要验收整个计划，另用 check_coverage.py。
- 测量脚本按视图减去原点并按基准高度归一化，横轴向右、纵轴向上，输出相对误差与容差。手工或由项目投影获得坐标。超差、缺失可见点或无可测点返回非零。推断和遮挡项不参与达标计算。

### 仅交付或检查 GLB 时

- 用 [Khronos glTF Validator](https://github.com/KhronosGroup/glTF-Validator) 另查格式和数据一致性。独立加载后抽转前臂确认手指跟随，复测手腕、袖口、材质、顶点色与表情。按设备记录帧率、显存或加载时间，不设通用面数目标。
- GLB 默认读取所有节点，含非活动场景。static_mesh_nodes 表示未挂 skin 的网格，仍可由父级或动画驱动。核查 skin_joints 映射与 pose 中的父节点、最近父关节、局部旋转、世界位置、至父关节长度。矩阵节点直接看列主序 local_matrix。检查左右骨段差异需配对角色关节名，世界长度使用文件单位。
- --compare 以首个文件为基准，要求相同关节编号、名称、父级和蒙皮映射。changed_joints 列出默认变换矩阵差异大于 1e-6 的关节。local_changed 可区分本地调整与上游带动，旋转时支点位移可能为零。另看 morphs 同名键的数量和权重范围。未采样动画，也未还原逆绑定矩阵。
- --deep 逐图元检查单一内嵌 BIN 的普通三角网格。支持浮点坐标、标准索引、浮点或归一化整数权重。拒绝不支持的压缩、稀疏或外部几何，改用未压缩检查副本。逐顶点合计所有 JOINTS_n / WEIGHTS_n 组，权重非负且有限，和偏差容许 0.0001，索引相对各自 skin。非法索引或权重返回非零。
- geometry 中 islands 按索引连通，boundary_edges 为只出现一次的边，edges_over_two_faces 为超过两面共享的边，repeated_positions 为完全重合的额外点，degenerate 为零面积三角形。它们是排查线索，退出码 0 不代表验收通过。非索引网格、UV 缝、硬边、材质分片会增加计数。对照源网格、预期壳数和开口清单检查，另查穿插、接缝、法线和姿态。此脚本不代替完整格式验证。

## 逐节试弯记录检查

适用于约定了独立活动的手指、脚趾等关节。任意工具均可按[逐节试弯方法](hands-feet.md)取样。脚本仅核对已测的表面位移与计划，不读取模型、不产生动作，也不判断造型、方向、碰撞或承重。

1. 复制[试弯模板](../assets/joint-probes.template.json)，替换示例并移除 example。先从动作需求列出 joints 和 layers。不要从测量结果倒推清单，否则缺失的关节或整个层会被遗漏。共用驱动和纯定位点不放入独立测试。若各组用途、试转角或容差不同，分文件记录。
2. 用同一长度单位 unit。为每个层和关节组合填写一条 samples。target 是目标末端点组相对静止状态的最大位移，other 是应保持静止的其他末端点组的最大位移，reset 是复位后全部采样点的最大残差。仅有骨节点位移、没有实际表面点或缺少对照组时，省略该条并保留未测原因。不要用 0 代替缺测。
3. 按模型尺度、试转角和数值精度填写 min_target、max_other 和 max_reset。目标至少达到下限，其余不超过上限。模板只演示一条观测，样例数值不通用于其他工程。用[验收模板](../assets/validation.template.json)记录版本、轴向、姿势、采样位置和原始证据。

~~~sh
python scripts/check_joint_probes.py probes.json
~~~

脚本列出超差项和遗漏组合。全部满足条件才返回 0。超差为 fail，缺测为 untested，两者同时存在时汇总为 fail。重复、计划外、非有限或负位移的记录会报错。回到工程检查最差姿势并补拍，单独复测组合动作。

## 网页转台

检查不同窗口大小、相机驱动和着色逻辑。网页自定义逻辑随运行成果单独交付。

在已有 playwright-core 与 Chrome 的网页工程根目录运行，脚本路径指向技能目录。只打开可信的本地 HTML，输出目录须尚不存在。可用 BROWSER_CHANNEL 指定浏览器通道。

~~~sh
node "<技能目录>/scripts/render_turntable.mjs" "角色.html" "新建头部图组" 141 270 "0,45,90,-45,-90"
~~~

页面在 #review 时提供 window.characterReview 或 window.review，资源就绪后暴露 view(角度, 中心, 高度, 0)、同步 draw() 与 renderer.domElement。中心和高度由项目定义，示例对应春野樱 V4 头部。其他项目按其坐标调整或写适配器。默认姿势、灯光、背景、图层与修形由页面设置，分别输出不同状态并确认图像非空、角度正确。未提供接口时用项目现有截图方法。

[角色案例](cases.md) · [VRM 人形骨架与姿态](https://vrm.dev/en/vrm/vrm_features/)

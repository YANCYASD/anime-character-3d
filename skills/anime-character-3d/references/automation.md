# 首轮自动化检查

在技能目录用 Python 3.10+。输入是可交换的记录、图像或局部网格，无需切换建模软件。可用原生工具执行等效检查。以下数值均为演示，自行按图像线宽、输出尺寸和用途设定。JSON 使用 UTF-8。工具只评价所提供的证据，不会读懂角色身份或自动校准相机。

先运行[初始视图校验](initial-views.md)检查原画本身，再按范围选择其余检查。八个工具均输出 JSON 结果。退出 0 表示 pass 或仅完成统计的 measured，1 表示 fail，2 表示输入有误或缺依赖，3 表示 untested。有失败又有缺测时先处理失败。不要把 measured 或某一个工具返回 0 当作整个角色通过。图像检查可在独立环境运行 `python -m pip install Pillow numpy scipy`，仅采色时只需 Pillow。

## 1. 计划覆盖与测量

`python scripts/check_coverage.py plan.json measurements.json`

复制[首轮计划](../assets/first-pass.template.json)和[测量记录](../assets/measurements.template.json)。二者共用参考 revision。替换示例，移除 example。计划先于测量确定，不要根据测量结果删去失败项。模板仅示范一个正面，实际按任务补齐其他视图。

- 每条机位使用唯一 id。view、pose、camera 三者组合也要唯一。camera 对应工程中可复现的相机版本，projection 标记投影方式，scale_basis 标记相同的解剖区间。相机参数可另存。工具按标识比对，不能识别同图改名。
- fit 列对齐点，verify 把独立点映射到区域，二者不重叠。计划中的 default_limit、limits 使用基准高度的比例。点名与坐标规则见[标定](body.md)。计划优先，tolerance_overrides 列出与单独测量表不一致的容差。单点脚本只读测量表，整体验收应核对两者一致。工具报告各独立区域最大误差、缺失与超差。只有拟合点时独立复核未测。计划外的点可另用 compare_landmarks.py 检查。
- features 按 S/A/B 记录。S 级特征的每个约定视图需在测量表 features 下提供状态和非空证据说明。例如 `"jaw":{"front-A":{"status":"pass","evidence":"front.png 下颌叠图已核对"}}`。仅核对记录是否齐全，不检查证据文件的内容。A/B 在验收表人工评价。
- 没有可靠的独立可见点时，保持未测，另留造型检查结果。不要把推断点伪装为可见点。

## 2. 参考冲突

`python scripts/check_reference_consistency.py refs.json`

```json
{"comparisons":[{"id":"shoulder_height","basis":"sole_to_crown","samples":[
 {"view":"front","status":"visible","value":0.78,"uncertainty":0.01},
 {"view":"side","status":"visible","value":0.77,"uncertainty":0.015}]}]}
```

只将同姿势、同尺度、投影兼容的同一测量放入一组。各可见区间无公共交集时报冲突，少于两个可见样本标未测。inferred、occluded 跳过。需要人工区分镜像、改稿、姿势与镜头原因。

## 3. 连续曲线

`python scripts/compare_curves.py curves.json`

```json
{"samples":101,"curves":[{"id":"jaw","reference":[[0,0],[3,5],[9,8]],"render":[[0,0],[4,5],[9,8]],"limits":{"mean":1,"p95":2,"maximum":3,"tangent_deg":15}}]}
```

在同一坐标系以同名端点、相同走向截取开曲线。等弧长比例重采样后给出平均、最近秩 P95、最大偏差与位置、最大切线夹角。距离单位同输入。limits 至少指定一项。对应关系改变时先按解剖转折拆段，切线易受描线噪声影响。

## 4. 剪影与差异图

`python scripts/compare_silhouettes.py ref.png render.png diff.png 0.95 5`

输入已对齐、同尺寸的二值或灰度蒙版，灰度 ≥128 为前景，先去除背景、投影和辅助物。最后两项为最低 IoU 与双向边界最大距离上限（像素）。返回平均、P95、最差位置，坐标从左上起。差异图中蓝色表示缺少，红色表示多出，绿色增量表示边界距离相对本图峰值的大小。输出使用新路径。大面积轮廓与眼、指等局部应分开检查。

## 5. 分区采色

`python scripts/extract_palette.py palette.json`

```json
{"image":"sheet.png","regions":[{"id":"hair_light","mask":"lit.png"},{"id":"hair_shadow","mask":"shadow.png"}]}
```

输入 sRGB 图像与同尺寸白前景灰度蒙版，路径相对 JSON。排除透明度低于 128 的像素。按各通道 16 级宽度分箱，返回占比最高的五组均色与区域内占比。请先分出亮面、暗面和高光，不从混合色自动推断固有色。

## 6. 指定表面接触

`python scripts/check_contacts.py bangs.obj cheek.obj 0.001`

导出同一姿势、同一世界坐标、同单位的两块三角化 OBJ 局部表面，先排除允许接触的发根、接缝等。末项为最小间隙，面间距离小于等于该值即报告，0 用于筛查相交和贴触。输出最差违规面（各文件按 f 行从 1 编号）和违规面对应数量。只读 v、f，正索引或相对负索引均可。用小片区，最坏耗时随两侧面数乘积增长。浮点临界值需目视复核。不能判断闭体包含、穿透深度、自碰撞或未采样姿势。

## 7. 版本改善与退步

`python scripts/compare_revisions.py history.json`

```json
{"setup":"front-v1","patience":2,"metrics":[{"id":"jaw_px","goal":"min","epsilon":1},{"id":"iou","goal":"max","epsilon":0.01,"limit":0.90}],"versions":[
 {"id":"a","setup":"front-v1","values":{"jaw_px":6,"iou":0.93}},
 {"id":"b","setup":"front-v1","values":{"jaw_px":3,"iou":0.89}}]}
```

同一 setup 固定参考、相机、姿势、测量方法和范围。按时间输入，以首个符合硬要求的完整版本为基线。对不能破坏的条件设置 limit，min 表示允许的最大值，max 表示最低值。越界不能被 epsilon 抵消，全部越界时 best 为空。仅当至少一项改善超过 epsilon 且无项目明显退步时推荐更新保留版。示例中轮廓退步，保留 a。最后一版退步返回 fail，指标集合不匹配的版本跳过并标未测，继续比较后续完整版本，整段记录保留未测状态。连续未替换达到 patience 后提示重新排查，不自动改文件或决定交付。

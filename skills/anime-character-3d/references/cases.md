# 角色制作案例索引

按问题选一两个案例。下面分开写出作者公开的方法和本项目可尝试的验证。保留来源链接，项目角色的原画决定比例与风格。案例不附带第三方模型、贴图或转载授权。

## G1–G2 比例与姿势

**《正解するカド》东映动画** · [CGWORLD 角色制作记录](https://cgworld.jp/article/201608-toei.html)  
制作团队在手臂离开身体时建模，再放下双臂看整体平衡。脸部设定还包括俯视和仰视。
在正面张臂、侧面垂臂的三视图中，复制姿势参数，保持骨长不变。各拍一次垂臂与展臂侧视，标注腋窝和袖口是否随手臂转动。只有垂臂时袖章拉长，先查肩部权重。

## G3 脸、眼睛与发型

**《BLAME!》Polygon Pictures** · [CGWORLD 人物访谈](https://cgworld.jp/interview/201705-blame-chara.html)  
团队将脸部建模基准从斜面转为正面，统一以瞳孔中心定眼高，并用修改画反馈造型。先在无发正脸标瞳心、眉峰、下颌角。固定眼高转至侧面，标出鼻尖、上下唇和颏点再改深度。别用缩窄整张脸来补侧眼过宽。

**《宝石之国》与《怪物弹珠 THE MOVIE 空之彼方》Orange** · [CGWORLD 工作室技术交流，第二页](https://cgworld.jp/feature/202002-atsuc2019-03-2.html)  
Orange 介绍了 Camera-O-Matic，按摄影机角度、焦距驱动预设形态。基础头模验收后，在支持视角驱动的环境中用头部局部观察向量试验近眼和远眼修形。固定相机转头，再固定头转相机，对照两组相同相对角度。正交相机用平行视线。检查微笑和闭眼叠加，保留禁用开关。

**《降世神通》阿祖拉，社区重塑** · [80 Level 发束制作拆解](https://80.lv/articles/recreating-azula-in-3d-in-zbrush-and-substance-painter)  
作者以大中小层次控制细发的复杂度。借鉴分组方法即可。先只开主发束，用纯黑剪影看刘海与后颈，随后打开次级分叉，最后检查细丝是否破坏额前留白。记录每层开关前后的同角度截图。

## G2 与 G4 衣下体积及服装

**Zhuo Sal，漫画风格角色** · [80 Level 基础体与服装拆解](https://80.lv/articles/modeling-texturing-a-comic-style-character)  
作者先搭人体基础网格，即使大部分被服装与护甲遮住，仍校准主要解剖比例以便后续贴合，细分留到精修。实践时在肩、腰、胯各存一张透视关闭的截面，叠加内外衣层。若腰侧异常鼓起，单独检查底模围度、布料余量与外层厚度，再决定修改哪一层。

## G5–G6 绑定和赛璐璐

**VRM Consortium，Seed-san 与 Constraint Twist** · [样例能力表](https://github.com/vrm-c/vrm-specification/blob/master/samples/README.md) · [pixiv/three-vrm 加载示例](https://github.com/pixiv/three-vrm)  
Constraint Twist 展示 Roll、Aim 约束与骨骼视线，Seed-san 包括表情视线、旋转约束等。分开测试前臂扭转、眼睛跟随和头发弹性。若项目仅用普通 GLB，明确哪些逻辑由接收端重建，勿假定存在 VRM 扩展。

**《罪恶装备 Xrd》Arc System Works** · [GDC 演讲](https://www.gdcvault.com/play/1022031/Guilty-Gear-Xrd-s-Art) · [讲稿，角色制作部分](https://media.gdcvault.com/gdc2015/presentations/Motomura_Junya_GuiltyGearXrd.pdf#page=16)  
团队利用顶点法线、顶点色与 UV 控制画面，并介绍了沿法线扩壳描边。复制一份材质调试视图，同机位对照原法线与编辑法线，再旋转灯光。若脸颊暗块消失且下颌轮廓保持，可保留法线调整。检查扩壳有没有穿过眼白、发缝和手指。演讲中的面数只属于该项目。

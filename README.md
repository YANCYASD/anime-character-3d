# Anime Character 3D · 日系赛璐璐角色建模

面向 Codex 的中文角色建模 Skill。根据原画、三视图或已有工程，分阶段制作、迭代和验收 3D 角色。核心流程独立于建模软件，沿用当前工程的坐标、单位、骨架和交付格式。

可以在 Blender、Maya、3ds Max、ZBrush、Cinema 4D、Houdini 或自研工具的工作流中参考同一套验收标准。实际可执行的操作取决于软件功能和当前连接。Skill 本身不提供这些软件的控制插件。详见 [跨软件工作方式](skills/anime-character-3d/references/workflow.md)。

## 安装

下载仓库或运行 `git clone https://github.com/YANCYASD/anime-character-3d.git`。将 [skills/anime-character-3d](skills/anime-character-3d) 整个目录复制到 `~/.codex/skills/` 下。Windows 用户可使用 `%USERPROFILE%\.codex\skills\`。如果已安装同名 Skill，请先保留自己的修改。

在 Codex 新会话中附上参考图，输入以下示例。

> 使用 $anime-character-3d，根据这组三视图，沿用当前工程制作角色。先标出骨骼关节，做好白模和试弯检查，再制作脸、头发与服装。保留可编辑工程和验收对照。

也可以只做一次局部评审。

> 使用 $anime-character-3d，检查侧面刘海与眼睛的遮挡，比较展臂和垂臂时的袖章。先给出偏差与修复建议。

## 制作流程

| 阶段 | 内容 |
| --- | --- |
| G0 原图检查 | [初始视角、投影与透视冲突](skills/anime-character-3d/references/initial-views.md) · [视图模板](skills/anime-character-3d/assets/initial-views.template.json) |
| G0、G2.5 | [辨识特征、完整粗模预演与最佳版本选择](skills/anime-character-3d/references/first-pass.md) |
| G1–G2 | [测量、骨架与人体白模](skills/anime-character-3d/references/body.md) · [手足分节和试弯](skills/anime-character-3d/references/hands-feet.md) · [白模复核与返工定位](skills/anime-character-3d/references/g2-review.md) |
| G3 | [脸、眼睛与分层发束](skills/anime-character-3d/references/face-hair.md) |
| G4–G6 | [服装贴合、骨骼绑定与赛璐璐着色](skills/anime-character-3d/references/finish.md) |
| G7（按需） | [动态展示、跨软件交付与解压复验](skills/anime-character-3d/references/delivery.md) |

[完整 Skill](skills/anime-character-3d/SKILL.md) · [制作案例与来源](skills/anime-character-3d/references/cases.md) · [记录模板](skills/anime-character-3d/assets) · [验收与工具说明](skills/anime-character-3d/references/verification.md)

## 可选工具

通用流程可使用原生工程、测量记录和多角度截图。仅在需要时运行对应脚本，详见 [工具与格式说明](skills/anime-character-3d/references/tools.md)。

在仓库根目录使用 Python 3.10 或更高版本。核心检查仅依赖标准库。新增[八项自动化检查](skills/anime-character-3d/references/automation.md)，其中图像工具另需选装依赖。

```sh
cd skills/anime-character-3d
python -B -m unittest discover -s tests
python scripts/check_coverage.py plan.json measurements.json
python scripts/inspect_glb.py --deep --compare rest.glb arms-down.glb
```

从[首轮计划](skills/anime-character-3d/assets/first-pass.template.json)和[测量模板](skills/anime-character-3d/assets/measurements.template.json)分别制作 plan.json 和 measurements.json。替换示例、移除 example 标记，并将两个 GLB 文件名换成实际路径。深度检查面向内嵌、未压缩的三角网格。接缝、分件和视觉还原度需结合源工程判断。

需要独立控制手指或脚趾时，可用[试弯模板](skills/anime-character-3d/assets/joint-probes.template.json)记录表面实测值，再用 `python scripts/check_joint_probes.py probes.json` 检查漏测、相邻末端误动与复位偏差。

网页多角度截图另需 Node.js、playwright-core、Chrome 和页面适配接口，详见工具与格式说明。仓库仅包含 Skill、模板、脚本和测试，案例以来源链接提供。

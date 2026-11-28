# 丝之歌（Hollow Knight: Silksong）怪物资源提取

从本地游戏（Unity 6000.0f1 + tk2D 2D Toolkit）中提取全部角色的精灵模型与动画，
保存为独立的 .blend 文件。

## Three.js 网页查看器

**线上已部署：https://bergdord.github.io/silksong-data/web/index.html**（GitHub Pages）

`web/index.html` — 无需 Blender，浏览器中浏览全部 406 个角色：

- **总览画廊**：405 张主图排成 3D 墙（OrbitControls 拖动/缩放），悬停显示中文名，
  点击任意角色进入动画视图；左侧列表支持分类筛选（**全部 / Boss / 小怪 / NPC / 其他**，
  Boss 共 36 个，依据游戏内称号卡数据划分）与中文搜索；侧栏可用 « 按钮收起。
- **动画视图**：按需加载该角色的 WebP 压缩图集（`web/atlas/`，2048px，152MB）与 tk2D 帧数据，逐帧换帧播放（与游戏逻辑一致），
  底部按钮切换全部动作（如蕾丝有 103 个），支持 播放/暂停、逐帧、0.25×–4× 速度。
- **全中文显示**：406 个角色全部使用中文名（官方译名优先：图鉴 ZH_Journal /
  称号 ZH_Titles / ZH_General，无官方名的小怪与道具给出描述性译名）。

启动方式（需本地 HTTP 服务，浏览器不允许 file:// 拉取资源）：

- 双击 `启动查看器.bat`（自动起服务并打开浏览器）；或手动：
  `"D:\Program Files\Blender Foundation\Blender 5.2\5.2\python\bin\python.exe" -m http.server 8765 --directory E:\blender\丝之歌`
  然后访问 `http://localhost:8765/web/index.html`

数据源：`web/data/index.json` + `web/data/units/*.json`（slim 帧数据，按需加载）、
`web/thumbs/*`（192px 画廊缩略图）、图集直接引用 `texture/shared/`，无重复拷贝。
重建数据：`python -I tools/build_web.py`（名称/分类需先跑 `tools/finalize_names.py`）。
three.js r170 已本地化（web/three.module.js）。

## 目录结构

- `blend/怪物/` — 全部敌人与 Boss（Hornet Enemies / Enemies / Bosses 分类）
- `blend/NPC/` — NPC 角色（Garmond、Sherma、虫婆婆等）
- `blend/其他/` — 场景道具、UI、特效等其余动画资产
- `web/` — Three.js 网页图鉴查看器（见上方说明）
- `图片/怪物/` `图片/NPC/` `图片/其他/` — 每个角色的主图（640×640 透明 PNG，
  取 Idle 动作首帧，无 Idle 则取第一个动作），文件名使用游戏官方简体中文名
  （来自游戏内加密文本 `ZH_Journal` 等主题，AES-256-ECB 解密）；
  无官方译名的沿用英文名；重名会附加英文名区分。
  注：Mantis Lords 的 tk2D 资产为占位空数据（全部帧为空引用），无主图。
- `图片/名单.csv` — 中文名 / 英文名 / 分类 / 文件 / 来源路径 对照表
- `dump/units/*.json` — 每个角色的提取数据（精灵几何、UV、动画帧序列、源资源路径）
- `dump/name_map.json` — 英文名→官方中文名映射
- `texture/shared/*.png` — 图集贴图（构建 .blend 时已打包进文件，此目录为参考副本）
- `tools/` — 提取与构建脚本（含 `extract_names.py`：本地化解密）
- `dump/index.json` — 全部 1157 个资源包的索引（CAB→bundle 映射、容器清单）

## 每个 .blend 的内容

- **根空物体**（角色名）：携带 `assetPath`（游戏内资产路径）、`animBundle`（来源包）、
  `clips_json`（片段列表与总时间轴区间）自定义属性。
- **精灵网格**：每个精灵帧一个四边形网格物体（顶点位置即游戏内坐标，Unity 单位），
  材质为自发光 + Alpha 混合，贴图来自原版图集（已打包）。
- **总时间轴动作** `"<角色名> - all clips"`：全部动画片段按顺序拼接，打开文件拖动
  时间轴即可浏览所有动作（60fps 烘焙，片段之间有 1 帧间隔）。
- **单片段动作**：每个 tk2d 片段一个独立 Action（循环片段已烘焙 2 遍并标记循环），
  可在动作编辑器中指定给全部精灵物体后单独播放。
- **文本数据块** `<角色名> — clips`：片段名、帧数、原版帧率、循环模式、总时间轴区间对照表。

## 使用方法

1. 打开任意 .blend，直接拖时间轴：角色按原版帧率逐帧切换动画。
2. 想单独看某个动作：查看内嵌文本的区间表，把时间轴范围拖到对应帧段即可。
3. 动画原理为 tk2D 换帧（同一时刻仅一个精灵帧可见，通过可见性关键帧驱动），
   与游戏内实现一致。
4. 精灵帧的命名与游戏内部一致（如 `antic0000`、`slash0003`）。

## 重新生成

```bash
# 1. 扫描全部资源包（生成 dump/index.json）
"Z:/Program Files/Blender Foundation/Blender 5.2/5.2/python/bin/python.exe" -I tools/scan_all.py dump/index.json

# 2. 提取全部角色数据与图集
"Z:/Program Files/Blender Foundation/Blender 5.2/5.2/python/bin/python.exe" -I tools/extract_tk2d.py

# 3. 解密本地化文本，生成中文名映射（需 pycryptodome）
"Z:/Program Files/Blender Foundation/Blender 5.2/5.2/python/bin/python.exe" -I tools/extract_names.py
"Z:/Program Files/Blender Foundation/Blender 5.2/5.2/python/bin/python.exe" -I tools/improve_names.py

# 4. 批量构建 .blend（blender）
blender --background --python tools/build_blends.py            # 全部
blender --background --python tools/build_blends.py -- Hornet  # 按名过滤

# 5. 批量导出中文主图
blender --background --python tools/export_portraits.py
#   （如只重跑了部分单位，可用 rebuild_manifest.py 重建名单.csv）
```

## 说明

- 游戏路径：`E:\SteamLibrary\steamapps\common\Hollow Knight Silksong`
- 动画资产共 406 个角色/对象；其中怪物与 Boss 246 个、NPC 96 个。
- 官方中文名覆盖：怪物 197/246、NPC 若干（共 252/406）；其余为游戏内无图鉴条目的
  小怪/陷阱/机关，保留英文名。游戏文本使用 AES-256-ECB 加密（密钥内嵌于 Assembly-CSharp）。
- 部分大型 Boss 另有 Unity Animator（骨骼动画）系统驱动的附加效果动画，
  不属于 tk2D 换帧体系，未包含在本批 .blend 中（可按需另行提取）。
- 一个提醒：个别单位（如 Clover Dancers）的图集被拆分为多个材质页，
  对应多个贴图，构建时已自动处理。

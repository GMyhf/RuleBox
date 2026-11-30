# 交接说明（Handoff）

## 0. 新会话从这里读（2026-11-25）

这是给下一个 AI 会话的压缩交接；细节仍以仓库和 `docs/MECHANICS.md` 为准。

- **当前基线**：`219 passed`；24 个官方关卡；16 种物件、11 个带动画（水 4 帧/岩浆 3 帧）、调色板 53 项、主角 64×64（作者提供的铁甲战士三视角）；最新提交以 `git log` 为准。
- **先跑**：
  ```powershell
  .\.venv\Scripts\python.exe -m pytest -q
  .\.venv\Scripts\python.exe run.py
  ```
- **关卡结构**：教程 01–10；第一章 1-1/1-2；第二章 2-1/2-2/2-3/2-4；第三章 3-1/3-2/3-3；第四章 4-1/4-2/4-3；第五章 5-1/5-2。
- **最近完成的机制**：
  - `有`：`A 有 B`，A 被接触消灭后原地生成 B。
  - `弱`：与同层 `停` 或 `你` 同格时消失；获得属性本身不立即死。
  - `移`：记录上次方向；无方向时跟随本次按键；撞边/不可推停/推链到尽头时反向；空格等待；自动移动不判胜。
  - `拉`：链式拉动；`移` 自动移动/反弹也会拉；被拉物可穿过无推无停的背景物件。
  - 背景物件：没有被有效规则作为主语引用的物件不占格。
  - 叠放：`你` 与物块同格时只移动 YOU，不带走同格物块。
  - 沉可以抵消败物件。
- **编辑器**：画布默认完全空白、不自动围墙；一个格子可叠放一个物件 + 一个词块；调色板 17 物件（含空）+ 36 词块，共 53 项。
- **不要破坏**：`core/` 不 import pygame；不要重置 `custom_levels/` 和 `progress.json`；编辑器不提供“转官方”；官方关卡由维护者手动收录。
- **发布**：`tools\build_release.py` 生成 `dist\RuleBox-Windows.zip`；发布包不提交 git。
- **下一步**：补 5-3 及后续关卡；提示系统；`validate.py`；最佳步数。
- **已知边界**：第 10 关和 1-1 … 5-2 暂无自动解法回放（04–09 有）；GitHub push 可能需重试。
- **建议接手顺序**：本文件 → `AGENTS.md` → `docs/UPDATE-CHECKLIST.md` → `docs/MECHANICS.md` → 对应关卡和测试。

> 快照：2026-11-30（教程 10 关 + 第一章 1-1/1-2 + 第二章 2-1/2-2/2-3/2-4 + 第三章 3-1/3-2/3-3 + 第四章 4-1/4-2/4-3 + 第五章 5-1/5-2 + Windows 免安装包）
> 最新代码提交：以 `git log` 为准；功能基线 `c4575ad`
> 仓库：https://github.com/Ultra-Y/RuleBox （public）
> 历史交接 tag：`handoff-2026-11-10`

## 1. 一句话状态

Day 2、5.1、5.2、5.3 完成，并补上开始菜单、官方/自制关卡分离、官方关卡分类（教程 / 第一章 / 第二章 / 第三章 / 第四章 / 第五章）、通关进度、过关下一关；规则层支持相邻两句（横/竖）、显式「墙 是 停」和自指规则锁；第 1–10 关作为教程，主线从 1-1 开始，当前到 5-2；04–09 每关配 `solutions/` 回放测试，10 由作者实测通过；编辑器支持 5×5–20×20、试玩、打开、重命名、删除、撤销/重做、分享码；物件已换成 16×16 像素精灵，未生效词块自动压暗；16 种物件（新增 狗/猫/花/树/鱼/岩浆）、统一 DB16 配色与 1px 描边；水/岩浆铺满整格，水 4 帧流动、岩浆 3 帧翻动；219 条测试全过；教程 10 关 + 第一章 1-1/1-2 + 第二章 2-1/2-2/2-3/2-4 + 第三章 3-1/3-2/3-3 + 第四章 4-1/4-2/4-3 + 第五章 5-1/5-2 可玩。
Windows 免安装包已构建并验证：`dist/RuleBox-Windows.zip`（约 13 MB，解压双击 `RuleBox.exe`）；第 11–12 关待补，之后可做提示系统、`validate.py` 和最佳步数。

## 2. 资源清单

| 资源 | 位置 | 说明 |
| :--- | :--- | :--- |
| 源码 | `src/rulebox/` | core 纯逻辑，ui 用 Pygame |
| 关卡 | ... + `main-4-1.txt`、`main-4-2.txt`、`main-4-3.txt`、`main-5-1.txt`、`main-5-2.txt` | 教程 01–10，第一章 1-1/1-2，第二章 2-1/2-2/2-3/2-4，第三章 3-1/3-2/3-3，第四章 4-1/4-2/4-3，第五章 5-1/5-2 |
| 解法 | `solutions/*.txt` | `URDL` 回放串 |
| 测试 | `tests/` | 219 条 |
| 机制说明 | `docs/MECHANICS.md` | 结算顺序、规则语法、属性表、已知边界 |
| 美术 | `assets/sprites/` | 15 个 16×16 + 主角 64×64（三视角）+ 16 张动画帧（DB16 配色 + 1px 描边）；人是正常人类少年（深棕短发 + 蓝 T 恤 + 牛仔裤，侧面无鼻子/耳朵突出）、狗是柴犬；水/岩浆铺满整格；生成脚本 `tools/generate_sprites.py` |
| 发布包 | `dist/RuleBox-Windows.zip` | 约 13 MB，免安装 Windows 包；`dist/` gitignore，不提交 |
| 发布脚本 | `tools/build_release.py` | PyInstaller；玩家说明 `docs/HOW-TO-PLAY.txt` |
| 发布说明 | `docs/DISTRIBUTION.md` | 分发、SmartScreen、存档位置、重新打包 |
| 子 agent 封装 | `tools/qoder_agent.py` | 调用 Qoder CN CLI，结果在 `docs/agent-runs/` |
| 计划 | `docs/plan.md` | 12 关、6 周的原计划（快照） |
| 清单 | `docs/checklist.md` | 每日/每周行动清单（快照） |
| 截图 | `docs/preview_01.png`–`preview_09.png`、`preview_main_1_1.png`、`preview_main_1_2.png`、`preview_main_2_1.png`、`preview_main_2_2.png`、`preview_main_2_3.png`、`preview_main_2_4.png`、`preview_main_3_1.png`、`preview_main_3_2.png`、`preview_main_3_3.png`、`preview_main_4_1.png`、`preview_main_4_2.png`、`preview_main_4_3.png`、`preview_main_5_1.png`、`preview_main_5_2.png`、`official.png`、`select_tutorial.png`、`select_chapter1.png`、`select_chapter2.png`、`select_chapter3.png`、`select_chapter4.png`、`select_chapter5.png`、`menu.png`、`select.png`、`editor.png`、`word_states.png`、`sprites.png` | README 用 |
| AI 记录 | `docs/ai-log.md` | 真实协作记录，课程提交要用 |
| 试玩 | `docs/playtest.md` | 模板，待填 |
| 远端 | GitHub `Ultra-Y/RuleBox` | public，可直接 clone |
| 离线包 | `RuleBox-handoff-2026-11-10.zip` / `.bundle` | 在上级目录，见第 8 节 |

## 3. 环境

- Windows，Python **3.10.6**（`.venv`），pygame 2.6.1，pytest 9.2.0。
- **不要用 PATH 里的 `python`**：它是 MSYS2 的，没有 pip。
- 命令一律用 `.\.venv\Scripts\python.exe`。

全新机器上重建：

```powershell
git clone https://github.com/Ultra-Y/RuleBox.git
cd RuleBox
py -3.10 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest -q
```

## 4. 已冻结的设计决策（改之前先确认）

1. **每一步顺序**：输入 → 解析规则 → 找「你」→ 移动/推链 → 接触结算 → 变形 → 重新解析 → 判定胜负 → 存快照。
2. **词块永远可推、不会被毁**：避免把关键词推进无法取回的位置造成死局。
3. **WIN 只由「你」接触触发**：把箱子推进赢物件不算赢；推动链里的物体不能触发胜利。
4. **推链失败整体不动**：不能出现“推了一半”。
5. **失败的移动不留快照**：撤销只会回到真实的上一步。
6. **中文词块、中文 UI**：这是和原版最主要的差异，不要英文化。
7. **core 不依赖 pygame**：所有规则/移动必须能 headless 测试。

## 5. 下一步（按顺序）

### 5.1 已完成：没有「停」的物件可穿过、可重叠

原问题：`movement._move_one()` 对“不是 PUSH、不是 WIN”的物件一律返回“挡住”，导致拆散「墙 是 停」后墙仍然挡路。

已实现的行为，并由测试锁定：

- 目标格有 `STOP` → 挡住。
- 目标格是 `WIN` → 「你」接触即胜。
- 目标格有 `PUSH` → 尝试推；推不动则整体不动。
- 以上都不是 → 「你」可以进入该格，与普通物件**重叠**；离开后物件还在。
- 非「你」的物体不能进入已被占据的格子。
- 撤销同时恢复格子的所有层。

实现采用每格 `list[Entity]`：`World` 新增 `entities_at()/add()/remove()`，快照复制每格列表；`you_positions` 和规则扫描兼容多层；UI 按底层到顶层绘制。新增 4 条测试，并将旧堵墙测试改为显式设置「墙 是 停」。

验证：38 passed；第 2 关两帧渲染启动正常；SDL dummy 的重叠局面渲染正常；`core/` 无 `pygame` 导入。

### 5.2 已完成：变形结算

行为（由测试锁定）：

- `石 是 箱` 在移动结算后统一生效；同一回合按开始时的身份只替换一次。
- 词块不参与变形。
- 同格其他实体与层叠顺序保留（`World.replace`）。
- 变形后下一步重新解析规则，属性随之变化。

实现：`movement.try_move` 在接触结算后调用 `resolve.apply_transforms`；`rules.transform_map` 提供映射；`World.replace` 原地替换。
验证：44 passed（新增 6 条变形测试）。

### 5.3 已完成：浮层、热/融、开/关、传

**水/浮**

- 水是普通物件，没有内建淹没或危险；所有行为都必须由词块规则赋予。
- `FLOAT` 是独立层：只有同层物件碰撞/推/停/赢/败/开关/传送；异层直接穿过。
- 同格存在 `HOT` 时摧毁同层 `MELT`；同一物件同时带 `HOT`/`MELT` 不自毁。

**开/关**

- `SHUT` 阻挡进入和推动；只有带 `OPEN` 的移动方能进入。
- `OPEN` 与 `SHUT` 同格时双方一起抵消；`OPEN` 物件不会保留。
- `OPEN`/`SHUT` 同物件不自毁；`STOP` 优先于 `OPEN`。
- `SHUT + WIN`：没有 `OPEN` 摸不到；有 `OPEN` 直接判胜（胜利短路，门不摧毁）。

**传**

- 恰好两个 `TELE` 格时生效；只传“本步移动轨迹”里的非词块、非 `TELE` 物件。
- 只结算一次，不连锁；目的地住户不受影响；被推的箱子也会传。
- 传送后再走热/开关结算；水没有内建效果。

**顺序**：移动 → 传送 → 开/关 → 热/融 → 变形 → 重新解析 → 判负。

实现：`resolve.is_obstacle` / `apply_teleports` / `_shut_victims`；`movement` 用 `trail` 记录本步移动；`Game.lost`；`ui` 失败遮罩。
验证：82 passed（新增 20 条开关/传送测试）。
已知边界：传送落点没有重新检查 `STOP`/`SHUT`。等关卡需要时再收紧。

### 5.3.1 规则句与墙修复（已完成）

- 相邻的两句（横排或竖排）不再互相破坏：`rules.parse_run` 用 DP 切成句子数最多的合法切法。
- 墙不再默认实心：每关显式放「墙 是 停」；第 1 关横排、第 2 关竖排「墙 / 是 / 停」。
- 验证：91 passed（新增相邻句 2 条、目录/流程 7 条）。

### 5.3.2 开始菜单、选关、进度（已完成）

- `core/catalog.py`：`discover_levels`、`Progress`（读写 `progress.json`）、`next_index`、`first_unfinished`。
- UI：菜单（开始游戏 / 选关 / 退出）、选关（✓ 标记已完成）、过关后 `N`/`Enter` 下一关、`Esc` 回菜单、失败 `R` 重开。
- 进度文件 `progress.json` 已 gitignore。
- 验证：91 passed，含无头 UI 流程 3 条。

### 5.3.3 关卡编辑器与分享码（已完成）

- 官方关卡：`content/levels/*.txt`；自制关卡：`custom_levels/*.txt`（gitignore），菜单分开显示。
- `core/level_builder.py`：调色板、字符网格 ↔ DSL、`stack` 叠加段、分享码 base64、按名称安全保存。
- `ui/editor.py`：5×5–20×20 画布、调色板、放置/叠放、右键移除顶层、试玩、打开、重命名、删除、导出/导入分享码。
- 试玩不落盘：`App.play_editor_level` 直接构造 `Game`，Esc 回编辑器，不写进度。
- 保存/导入前都用 `parse_level` 校验，坏码不会进关卡库。
- 验证：183 passed（新增目录/编辑器/尺寸/素材测试 22 条）；菜单/官方选关/编辑器截图检查。

### 5.3.4 像素精灵（已完成）

- 10 个物件精灵：人、墙、箱、旗、水、火、石、门、钥、传送门，16×16 PNG，`assets/sprites/`。
- `ui/sprites.py` 负责加载/缓存/最近邻缩放；棋盘与编辑器调色板共用；缺图回退色块+文字。
- `tools/generate_sprites.py` 是生成脚本（需要 Pillow，运行时不需要）。
- 验证：183 passed（新增素材完整性测试）；九关、菜单、官方选关、编辑器截图检查。

### 5.3.5 词块生效状态（已完成）

- `rules.active_word_positions` 复用 `parse_run_spans`，返回被有效句子占用的格子。
- 棋盘与编辑器把未生效词块压暗（颜色 ×0.48），生效词块保持原色。
- 验证：183 passed（新增横/竖/相邻/无效句判定）；`docs/word_states.png` 对比截图。

### 5.3.6 编辑器撤销/重做（已完成）

- 编辑器网格操作、尺寸调整、清空、放置/擦除进入撤销栈，最多 60 步；`Ctrl+Z` / `Ctrl+Y`。
- 官方收录不在编辑器里做：由维护者把 `custom_levels/` 的文件复制到 `content/levels/`，补编号、解法回放和文档。
- 验证：183 passed（撤销/重做）；编辑器截图检查。

### 5.3.7 自指规则锁（已完成）

- `A 是 A` 作为锁；存在锁时 `A 是 B` 不生效。
- `transform_map` 跳过被锁的变形；规则面板用 `effective_rules` 过滤。
- 被拒绝的句子整句压暗，主语词块画红叉；棋盘和编辑器共用。
- 验证：183 passed（自指锁/属性不受影响/叉位置）；`docs/rule_lock.png` 演示图。

### 5.3.8 官方关卡分类（已完成）

- 菜单 `官方关卡` 先进入分类页：`教程（10 关）` / `第一章（2 关）` / `第二章（4 关）` / `第三章（3 关）` / `第四章（3 关）` / `第五章（2 关）`。
- 教程对应 01–10；第一章对应 `main-1-1.txt`、`main-1-2.txt`；第二章对应 `main-2-1.txt`、`main-2-2.txt`、`main-2-3.txt`、`main-2-4.txt`；第三章对应 `main-3-1.txt`、`main-3-2.txt`、`main-3-3.txt`；第四章对应 `main-4-1.txt`、`main-4-2.txt`、`main-4-3.txt`；第五章对应 `main-5-1.txt`、`main-5-2.txt`。
- 选关支持分类过滤，Esc 从子列表返回分类页。
- 验证：219 passed（分类页/过滤/返回流程）；`docs/official.png` 等截图。

### 5.3.9 停 + 推 优先级（已完成）

- `停` 的优先级低于 `推`：同时带 `停` 和 `推` 的物件可以被推。
- 只有“停但不可推”的物件才挡路；推链仍按原规则递归。
- 验证：183 passed（新增 STOP+PUSH 推动测试）；`test_wall_blocks` 继续保证纯 STOP 阻挡。

### 5.3.10 编辑器补全名词词块（已完成）

- 调色板补上 `水 / 火 / 石 / 门 / 钥 / 词 / 有 / 拉 / 弱 / 移` 词块；现在 11 个物件 + 30 个词块。
- 调色板改为 12 列 3 行，仍能放在原编辑区。
- 验证：183 passed（新增“调色板包含全部名词”测试）；编辑器截图检查。

### 5.3.11 败与门优先级（已完成）

- `败`：`DEFEAT` 现在生效；任意「你」与带 `败` 的物件同格即判负。
- `关`：`SHUT + PUSH` 的门像其他可推物件一样可以被推；只有 `SHUT` 且不可推的门才挡住没有 `OPEN` 的移动方。
- `OPEN` 例外：带 `OPEN` 的移动方遇到 `SHUT + PUSH` 时优先抵消门，不推门。
- 验证：183 passed（新增 DEFEAT 接触、可推门、纯 SHUT 阻挡测试）。

### 5.3.12 开/关抵消与自身带赢（已完成）

- 同格 `OPEN` + `SHUT`：双方一起消失；单个物件同时带两种属性且没有对手时不自毁。
- 教程 06 改成“推钥匙撞门”：钥匙和门一起抵消，Baba 保留；避免 OPEN 的「你」撞门后直接判负。
- 「你」自身带 `WIN`：操作它移动时直接胜利，不要求走进赢格。
- 验证：183 passed（OPEN+SHUT 抵消、OPEN 抵消 SHUT+PUSH、YOU+WIN 直胜）。

### 5.3.13 局部合法子句（已完成）

- 规则扫描改为：一段连续词块中所有合法子句都生效，允许重叠、前缀、后缀。
- `旗 是 箱 是 开` → `旗 是 箱` + `箱 是 开`；`人 旗 是 开` → 只取 `旗 是 开`；`旗 是 开 关` → 只取 `旗 是 开`。
- 长句优先，被更长合法句包含的子句不重复列出。
- 验证：183 passed（重叠、后缀、前缀三类扫描测试）。

### 5.3.14 浮层（已完成）

- `FLOAT` 改为分层：浮物件在空中层，其他物件在地面层；只有同层才碰撞/结算。
- 移动只检查同层目标；不同层直接穿过并重叠，不挡、不推、不触发赢/败/开关/传送。
- 热/融、开/关、DEFEAT、传送都按同层过滤；水是普通物件，只有规则赋予行为。
- 教程 05 给旗补了 `旗 是 浮`，让浮起来的 Baba 能碰到浮旗；教程 06 改为钥匙抵消门。
- 验证：183 passed（浮穿墙、浮推、浮赢、异层传送等测试）。

### 5.3.15 词块受词属性控制（已完成）

- 新增伪名词 `词`：`词 是 浮`、`词 是 沉` 等对所有词块生效。
- 词块按 `词` 属性进入浮层；带浮的词块可被任意层的「你」推动。
- 浮物件/浮词块免疫 `沉`；沉不会跨浮层反应。

### 5.3.16 变形 + 附加属性（已完成）

- 支持 `水 是 水 和 热`：保留自指变形锁，同时给水加 `HOT`。
- `property_map` 不再跳过带变形的规则，混合句的附加属性计入主语。
- 验证：183 passed（混合句解析、属性合并、规则面板显示）。

### 5.3.17 沉属性（已完成）

- 词块 `沉` 映射到 `SINK`；接触时同格所有物件/词块一起消失。
- 沉的结算在开/关、热/融之前；无视浮层；单独一个沉物件不会自毁。
- 编辑器调色板加入 `沉`，现在是 11 个物件 + 25 个词块。
- 验证：183 passed（沉 YOU、沉词块、单沉不触发、跨浮层）。

### 5.3.18 词名词与浮/沉（已完成）

- `词` 伪名词加入名词表；`has_prop` 对词块读取 `word` 属性。
- `词 是 浮` 让词块进入浮层；浮物块可推词，带浮的词块被任意层「你」推动。
- 浮着的物件不能穿过 `STOP`；所有带浮的实体（包括词块）免疫沉。
- 沉格不占地，被推的物件/词块能进入并触发抵消。
- 编辑器加入 `词`；现在 11 个物件 + 26 个词块。
- 验证：183 passed（浮物块推词、STOP 阻挡、浮词块免疫沉、推物件/词块撞沉）。

### 5.3.20 编辑器叠放（已完成）

- 一个格子支持一个物件 + 一个词块；左键叠放，右键移除顶层。
- 关卡 DSL 增加可选 `stack` 段：`grid` 放底层，`stack` 行是 `行 列 符号`（1-based）。
- 世界构造、试玩、保存、分享码都会保留叠放层。
- 验证：183 passed（parser/roundtrip/editor stack 测试）。

### 5.3.22 有与拉（已完成）

- `有` 是连接词：`A 有 B`，A 被接触消灭时在原格生成 B。
- 生成在沉/开关/热融结算之后、变形之前；变形不触发 `有`。
- `拉` 属性：`PULL` 物件在「你」移动后从正后方被拉进刚空出的格子；只拉一格。
- 验证：183 passed（`有` 解析/沉后生成、`拉` 物件/词块、非 PULL 不拉）。

### 5.3.23 背景物件（已完成）

- 没有被任何生效规则作为主语引用的物件变为背景：不占用格子，允许「你」和被推物件重叠。
- `ruled_nouns` 汇总属性/变形/`有` 规则的主语；`is_obstacle` 对背景物件返回 False。
- 验证：183 passed（背景物件不挡推链、有 STOP 的物件仍挡）。

### 5.3.24 叠放 YOU 移动（已完成）

- 「你」与物块同格时，移动选择格内 YOU 实体，其他物件留在原地。
- 修复叠放格原先取最上层、可能移动错物块的问题。
- 验证：183 passed（Baba + 石头叠放时只移动 Baba）。

### 5.3.25 沉抵消败（已完成）

- 带 `SINK` 的移动方可以进入 `DEFEAT` 物件所在格，解除普通占用判定。
- 进入后接触结算把沉物件和败物件一起移除，不会先触发失败。
- 验证：183 passed（水推入火/败物件，双方抵消）。

### 5.3.26 弱与移（已完成）

- `WEAK` 与同层 `STOP`/`YOU` 同格时消失；获得属性不立即死亡。
- 弱移动方可以进入停物件格，再由接触结算移除自己。
- `MOVE` 记录最近移动方向；没有方向时用本次按键方向，空格等待只推进已有方向的物件。
- 撞地图边缘或不可推的停物件时反向走一格；推链尽头是边缘/停时也反向；可推动词块和 `PUSH` 物件。
- 反弹时若正前方是 `PUSH + PULL` 物件，会把它拉回刚空出的格子；拉动会沿 PULL 链继续补位。
- `MOVE` 自动移动时也会像「你」一样拉动正后方 PULL 链。
- 被拉物件可穿过背景/无推无停物件；推/停/关、词块和其他「你」会挡住。
- `MOVE` 自动移动不触发胜利。
- 验证：183 passed（弱碰撞、弱撞停、移初始方向、边缘/停/推链反弹、反弹拉动、PULL 链、移自动拉链、拉动穿背景、推词/推物、等待、移不判胜）。

### 5.3.27 编辑器空白画布（已完成）

- `blank_cells` 不再自动写入边缘墙；新建、清空、调整尺寸都得到完全空白画布。
- 边界和围墙由作者自己放置。
- 验证：183 passed（编辑器调整尺寸后四角为空格）。

### 5.3.28 美术重绘与新物件（已完成）

- 配色改为 DawnBringer 16 色板（DB16），`tools/generate_sprites.py` 重写为 Pillow 绘制 + 统一 1px 深色描边；左上受光。
- 15 个 16×16 精灵全部重绘：人、墙、箱、旗、水、火、石、门、钥、传送门，新增狗、猫、花、树、鱼。
- `entities.py` 新增 5 个物件与名词；`world.py` 的调试 ASCII 同步；新物件没有内建行为，靠规则驱动。
- 编辑器调色板补 5 个物件（符号 `d/c/f/t/i`）+ 5 个词块（符号 `X/Z/Q/J/U`），共 51 项，仍为 13 列 4 行；不遮挡右侧消息区。
- 验证：192 passed（每个物件都有 16×16 精灵、新名词可玩、无规则猫是背景、猫+停挡路、调色板 51 项、调色板不越界）；22 张关卡预览、`editor.png`、`sprites.png`、`word_states.png`、`rule_lock.png` 全部重生成。

### 5.3.29 待机动画（已完成）

- `ui/sprites.py` 新增 `ANIMATIONS`（物件 → 每帧毫秒 + 帧序列）和 `animation_frame(object_id, ticks)`；`sprite_for` 支持 `frame` 参数，缺帧回退第 0 帧。
- 10 个物件有 2 帧待机动画：人（眨眼）、狗/猫（摇尾）、鱼（摆尾）、花/树（轻摆）、旗（飘动）、水（波纹）、火（火苗跳动）、传送门（粒子流动）；墙、箱、石、门、钥保持静态。
- `ui/app.py` 按 `pygame.time.get_ticks()` 传给 `draw_object`；编辑器调色板与截图固定第 0 帧。
- `docs/sprites_anim.gif` 是动画演示（10 帧）。
- 验证：201 passed（动画帧存在且两帧不同、帧序列/周期、静态物件不动、缺帧回退、GIF 存在）；22 张关卡预览、`editor.png`、`sprites.png`、`word_states.png`、`rule_lock.png` 全部重生成。

### 5.3.30 人与狗重绘（已完成）

- 参考 16×16 角色设计惯例（chibi 头占 1/3–1/2、2×2 眼睛、四肢留负空间、剪影优先）重画人：深色短发 + 呆毛、2×2 眼睛带高光、蓝袍 + 琥珀腰带、深蓝裤子、布鞋；手臂贴着肩膀靠色块分开。
- 重画狗为柴犬：橘色毛 + 白色里白（脸颊、吻部、胸腹、袜子）、立耳（浅色内耳）、白色眉点、盘在背上的卷尾；摇尾动画保留（frame 1 卷尾上移 1px）。
- 验证：201 passed（精灵/动画测试仍全绿）；`sprites.png`、`sprites_anim.gif`、22 张关卡预览、`editor.png`、`word_states.png`、`rule_lock.png` 重新生成。

### 5.3.31 水面与岩浆（已完成）

- 水改成**铺满整格**：浅青底 + 三排错动的蓝色水波 + 白色小亮点，按 8px 周期错排，跨格连续；4 帧循环流动，周期 180ms。
- 新增物件**岩浆**（物件 id `lava`，名词「岩浆」，调色板符号 `l` / 词块 `N`）：亮橙底 + 红色岩浆纹 + 气泡，铺满整格，3 帧缓慢翻动（420ms）。
- 岩浆没有内建行为，和所有物件一样靠规则（`岩浆 是 热` / `败` / `推` 等）；`水 是 融` + `岩浆 是 热` 会融化水，`堆叠的水` 验证过正例与边界。
- 编辑器调色板 53 项，改为 **14 列 4 行**（原 13 列），仍不遮挡右侧消息区。
- 验证：207 passed（全格覆盖、水 4 帧、岩浆多帧、岩浆融化水、无热规则时水保留）；`sprites.png`、`sprites_anim.gif`、22 张关卡预览、`editor.png`、`word_states.png`、`rule_lock.png` 重新生成。

### 5.3.32 画风简化（已完成）

- 整体改成更简单可爱的画风：墙改成 4 块大砖、石头改成圆石头、木门改成单门板 + 圆把手、木箱只留箱盖和交叉木条、火苗三层圆润轮廓、传送门简化成圆环 + 两点闪光、树冠减少高光块。
- 水改成浅青底 + 三排错动的蓝色水波，**相邻水格的图案跨格连续**（8px 周期错排），不再像每格一条独立的浪；4 帧循环。
- 岩浆同样改成亮橙底 + 红色岩浆纹 + 气泡的简单图案，3 帧循环。
- 生成器 `tools/generate_sprites.py` 清掉重复定义，一函数一精灵，共 16 个。
- 验证：207 passed；`sprites.png`、`sprites_anim.gif`、22 张关卡预览、`editor.png`、`word_states.png`、`rule_lock.png` 全部重生成。

### 5.3.33 人简化（已完成）

- 人物从 chibi 小人简化成圆团子：只保留身体、2×2 眼睛、微笑和两点腮红，去掉头发、呆毛、胳膊、腰带、裤子和鞋。
- 保留眨眼动画（第 2 帧眼睛变两条短线）。
- 验证：207 passed；`sprites.png`、`sprites_anim.gif`、22 张关卡预览、`editor.png`、`word_states.png`、`rule_lock.png` 全部重生成。

### 5.3.34 人恢复成人形（已完成）

- 上一版简化成圆团子后被指出“起码是个人”，按 16×16 RPG 小人的比例重画：棕色短发、脸（1×2 眼睛 + 白高光 + 小嘴）、蓝上衣、两只手臂、深蓝裤子、棕色布鞋。
- 元素仍然很少：头发、脸、上衣、手臂、裤子、鞋，没有帽子/腰带/披风等装饰。
- 保留眨眼动画（第 2 帧眼睛压成一条）。
- 验证：207 passed；`sprites.png`、`sprites_anim.gif`、22 张关卡预览、`editor.png`、`word_states.png`、`rule_lock.png` 全部重生成。

### 5.3.35 人改侧面（已完成）

- 人物改成朝右的侧面：棕色短发（后脑 + 头顶）、脸、鼻尖、1×2 眼睛、小嘴、蓝上衣、一只手臂、深蓝裤子、棕色布鞋。
- 侧面下只用一条可见手臂（背面被身体挡住），两条腿前后错开，剪影更像走路的人。
- 保留眨眼动画（第 2 帧眼睛压成一条）。
- 验证：207 passed；`sprites.png`、`sprites_anim.gif`、22 张关卡预览、`editor.png`、`word_states.png`、`rule_lock.png` 全部重生成。

### 5.3.36 人改成白发黑眼少年（已完成）

- 按“白头发、黑眼睛、红围巾少年”重画：白色短发（豆豆头）、两只竖黑眼睛、小嘴、红围巾（脖子一圈 + 右侧垂一条）、深蓝外套、两只手臂、深灰裤子、棕色鞋。
- 改用 16 行字符网格逐像素上色（`BABA_GRID`），比之前的图形拼装更容易控制五官和头发形状。
- 保留眨眼动画（第 2 帧眼睛压成一条）。
- 验证：207 passed；`sprites.png`、`sprites_anim.gif`、22 张关卡预览、`editor.png`、`word_states.png`、`rule_lock.png` 全部重生成。

### 5.3.37 人像细化（已完成）

- 白发改纯白（DB16 没有纯白，`C["snow"]` 补了一个 `(242,242,248)`），头顶加一根呆毛。
- 黑眼睛改成 2×2（原来 1×2），眨眼帧眼睛压成 2×1 一条。
- 红围巾加打结（`wine` 暗红）和右侧垂带，垂带末端用暗红收尾。
- 其余保持：豆豆头、深蓝外套、两只手臂、深灰裤子、棕色鞋；不再加零散高光，避免小尺寸下变成噪点。
- 验证：207 passed；`sprites.png`、`sprites_anim.gif`、22 张关卡预览、`editor.png`、`word_states.png`、`rule_lock.png` 全部重生成。

### 5.3.38 主角改 32×32（已完成）

- 用户反馈“大饼脸 + 二等身”，改为 **32×32** 精灵：头约 1/3 身高、窄脸收下巴、肩窄、腿长，整体更修长。
- 细节：纯白头发 + 三缕刘海 + 侧发 + 呆毛；2×3 黑眼睛（带 1px 高光）；红围巾（打结 + 左侧细飘带）；深蓝外套 + 领口 + 拉链；深灰裤 + 棕鞋 + 鞋口亮边。
- 其他物件仍保持 16×16；`sprite_for` 本来就按目标尺寸缩放，无需改渲染代码。
- 测试：`test_art`/`test_animation`/`test_sprites` 允许主角 32×32，并新增 `test_baba_uses_higher_resolution`。
- 验证：208 passed；`sprites.png`、`sprites_anim.gif`、22 张关卡预览、`editor.png`、`word_states.png`、`rule_lock.png` 全部重生成。

### 5.3.39 主角 40×40 + 三视角转向（已完成）

- 主角改成 **40×40**：正面（`baba.png`）、背面（`baba-up.png`）、侧面（`baba-side.png`），每个两帧；侧面朝右，朝左由渲染层水平翻转。
- 比例参考泰拉瑞亚：头约占 1/3、窄脸、肩窄、腿长；白色豆豆头 + 刘海 + 侧发 + 呆毛，2×3 黑眼睛，红围巾（打结 + 垂带），深蓝外套 + 领口 + 拉链，深灰裤 + 棕鞋。
- UI：`_App.facing` 记录朝向；按方向键/长按方向移动时更新（左/右/上/下），重开和重新载入关卡回到正面；`draw_object(..., facing=...)` 选择视角并做左向翻转。
- 调试：`run.py <关卡> --facing left|up|right|down --shot ...` 可以直接截指定朝向。
- 测试：`test_art`（40×40 + 三视角两帧）、`test_animation`（`baba_sprite_name` 映射、尺寸）、`test_sprites`（尺寸）、`test_facing`（移动/按键/重开三组朝向断言）。
- 验证：213 passed；`sprites.png`、`sprites_views.png`、`sprites_anim.gif`、22 张关卡预览、`editor.png`、`word_states.png`、`rule_lock.png` 全部重生成。

### 5.3.40 人改回正常人类（已完成）

- 去掉白发/围巾/呆毛，改成正常人类少年：深棕短发 + 刘海 + 侧发，黑眼睛 + 眉毛，蓝 T 恤 + 浅色领口，深蓝牛仔裤，棕色鞋。
- 三视角重画：正面（脸、眉眼、鼻子、嘴）、背面（后脑勺 + 发旋）、侧面（朝右的侧脸：鼻尖、下巴、耳朵、单眼、眉毛）；侧面朝左仍由渲染层翻转。
- 身体比例保持 40×40：头约 1/3、肩窄、腿长；站姿脚分开、鞋有鞋底。
- 验证：213 passed；`sprites.png`、`sprites_views.png`、`sprites_anim.gif`、22 张关卡预览、`editor.png`、`word_states.png`、`rule_lock.png` 全部重生成。

### 5.3.41 侧面头部修正（已完成）

- 侧面头改成光滑的圆角方块：去掉鼻尖凸起、耳朵和下巴尖角，头不再有突出部分。
- 眼睛贴到脸的外层（右侧靠边缘），上面加一撮棕色刘海/眉毛；嘴在靠近下巴的外缘。
- 侧面朝左仍由渲染层水平翻转；正面/背面不变。
- 验证：213 passed；`sprites.png`、`sprites_views.png`、`sprites_anim.gif`、22 张关卡预览、`editor.png`、`word_states.png`、`rule_lock.png` 全部重生成。

### 5.3.42 主角改 64×64 勇者（已完成）

- 按“画一个 64×64 的勇者，带红围巾”重画：深棕短发、黑眼睛、绿色上衣（左明右暗）+ 棕色腰带 + 柠檬色腰带扣、红围巾（围脖 + 左侧垂带 + 暗红结）、深蓝牛仔裤、棕色靴（琥珀色靴口 + 酒红鞋底）。
- 三视角 × 两帧：正面（眨眼）、背面（发旋/围巾尾摆动）、侧面（光滑头、眼睛贴脸外缘、眨眼），侧面朝左仍由渲染层翻转。
- 尺寸从 40×40 提到 64×64；`sprite_for` 仍按目标格子缩放，渲染代码未改。
- 测试：`test_art` / `test_animation` / `test_sprites` 的尺寸断言改成 64×64。
- 验证：213 passed；`sprites.png`、`sprites_views.png`、`sprites_anim.gif`、22 张关卡预览、`editor.png`、`word_states.png`、`rule_lock.png` 全部重生成。

### 5.3.43 主角改成恶魔战士（已完成）

- 按“参照《杀戮尖塔 2》战士、画侧面/正面/背影、替换原来的小人”重画：红皮肤、奶油色大角、黑色鬃毛、钢制胸甲（V 领 + 明暗）、大护肩、红手臂 + 钢护腕、棕色腰带 + 柠檬腰带扣、深灰裤 + 钢护膝、棕色靴 + 钢靴头。
- 三视角 × 两帧：正面（黄眼/黑瞳/怒眉/獠牙，眨眼）、背面（鬃毛 + 双角 + 发束）、侧面（红脸 + 角 + 眼睛贴脸边），侧面朝左仍由渲染层翻转。
- 尺寸保持 64×64；原来的人形/白发/红围巾造型全部移除。
- 验证：213 passed；`sprites.png`、`sprites_views.png`、`sprites_anim.gif`、22 张关卡预览、`editor.png`、`word_states.png`、`rule_lock.png` 全部重生成。

### 5.3.44 主角改成金甲骑士（已完成）

- 按用户提供的《杀戮尖塔 2》战士参考图重画：金色头盔（盔顶冠脊、面甲、两侧白发、发光橙眼）、金色胸甲/护肩/护腕、黑色内衬、暗红裤腿、金护胫、金靴、竖持的大剑（钢刃 + 金护手 + 酒红剑柄）。
- 三视角 × 两帧：正面（发光眼 + 剑刃反光）、背面（白发 + 钢色发丝 + 双肩甲）、侧面（面甲朝右、白发在后、剑在身前）；侧面朝左仍由渲染层翻转。
- 尺寸保持 64×64；旧的恶魔战士造型移除。
- 验证：213 passed；`sprites.png`、`sprites_views.png`、`sprites_anim.gif`、22 张关卡预览、`editor.png`、`word_states.png`、`rule_lock.png` 全部重生成。

### 5.3.45 主角改用作者提供的像素图（已完成）

- 用户提供了 64×64 的正面 / 侧面 / 背面三张铁甲战士像素图（参考《杀戮尖塔》的 Ironclad），要求直接使用。
- 原图存到 `tools/source/baba-{front,side,back}.png`；生成脚本只做“原图 → assets/”的复制，第 2 帧用 8% 亮度呼吸，不再程序化重绘主角。
- `sprites_views.png` 展示三视角 × 两帧；`sprites.png` 里主角使用正面图。
- 说明：主角美术素材由作者提供，非本仓库程序绘制。
- 验证：213 passed；`sprites.png`、`sprites_views.png`、`sprites_anim.gif`、22 张关卡预览、`editor.png`、`word_states.png`、`rule_lock.png` 全部重生成。

### 5.3.46 其他贴图的 AI 生图提示词（已完成）

- 主角换成作者提供的 64×64 铁甲战士图后，其他 15 个贴图仍是 16×16 的手绘风格，需要统一。
- 已写完整生图提示词：`docs/ART-PROMPTS.md`（通用风格前缀、15 个物件的完整 prompt、负向提示词、保存路径 `tools/source/ai/<id>.png`、生成顺序）。
- 水/岩浆要求生成无缝贴图，后续用平铺 + 滚动做 4/3 帧动画；其他物件先用单图做轻微呼吸/发光帧。
- 说明：TraeWork 的生图 MCP 只能在客户端里用，命令行调不到；其底层 Pollinations 免费接口现在返回 402（需付费）。提示词已备好，等作者生成图片后再做接入。

### 5.3.47 其他贴图统一成 64×64 AI 风格（已完成）

- 作者用 `docs/ART-PROMPTS.md` 的提示词在 TraeWork 生成了 15 个物件的图，并做了去白底、裁切、降采样 64×64、补描边、无缝处理、动画帧。
- 成品接进仓库：`tools/source/ai/*.png`（静态第 0 帧）、`tools/source/anim/*.png`（动画帧）、`tools/source/baba-*.png`（主角三视角）。
- `tools/generate_sprites.py` 重写为“素材 → assets/sprites/”的写盘脚本：按 `ANIMATIONS` 选帧、生成 `sprites.png` / `sprites_views.png` / `sprites_anim.gif`，不再程序化绘制。
- 所有物件改成 64×64；水/岩浆保持无缝铺满整格；静态物件没有第二帧。
- 测试：`test_art` / `test_animation` / `test_sprites` 的尺寸断言统一为 64×64。
- 验证：213 passed；22 张关卡预览、`editor.png`、`word_states.png`、`rule_lock.png` 全部重生成。

### 5.3.48 水/墙/岩浆铺满整格 + 网格开关（已完成）

- 之前所有物件都画在内缩 rect 里（`inset = max(3, cell//12)`），水/岩浆/墙即使贴图铺满也会因为内缩出现空隙。
- 现在 `wall / water / lava` 用整格 rect 绘制；墙贴图额外裁掉 4px 立体边框再放回 64×64，相邻墙格能接上；水/岩浆本来就是无缝贴图。
- 新增网格开关：游戏里按 **G** 切换；关闭时地板用单色（不再深浅交替）、不画格子线；`run.py --no-grid --shot ...` 可截关闭网格的图。
- 测试：`floor_color`（棋盘格/单色）、`entity_rect`（墙/水/岩浆整格，其他内缩）、`G` 键切换，新增 `tests/test_grid_view.py`。
- 验证：216 passed；22 张关卡预览、`editor.png`、`word_states.png`、`rule_lock.png` 全部重生成。

### 5.3.49 美术回退到交接版 + 重新加回新物件/功能（已完成）

- 按“回退版本、只加这次新增的物件和功能、原来的人等形象保持不变”处理；git 历史保留，新提交只改内容。
- 恢复交接版的 10 个 16×16 精灵（人/墙/箱/旗/水/火/石/门/钥/传送门）；主角仍是原来的黄色小人。
- 补回新物件：狗、猫、花、树、鱼（16×16，沿用早期新增时的图）和岩浆（16×16，3 帧）。
- 功能：待机动画（原有物件用原图做眨眼/亮度帧；新物件用它们的 2 帧）、水/岩浆铺满整格、G 网格开关、主角正/背/侧三视角（新画 16×16 侧/背，朝左翻转）。
- 清理：删除 64×64 AI 素材、`tools/source/`、`docs/ART-PROMPTS.md`；`tools/generate_sprites.py` 改成只合成 `docs/sprites.png` / `sprites_views.png` / `sprites_anim.gif`。
- 测试：尺寸断言改回 16×16；`test_grid_view` 只让水/岩浆整格；共 216 passed。
- 验证：22 张关卡预览、`editor.png`、`word_states.png`、`rule_lock.png` 全部重生成。

### 5.3.50 主角三视角微调（已完成）

- 侧面：直接使用原来的正面图（眼睛、嘴保持原位），不再单独画侧脸。
- 正面：在原图基础上把两只眼睛和嘴往右/中间挪 1px（眼睛 5/8 → 6/9，嘴 6 → 7），看起来更正面。
- 背面：整颗头都用身体黄色，不再加深色头发；保留原有的深色描边。
- 眨眼帧同步更新；验证 216 passed；三视角素材和截图重生成。

### 5.3.51 修正主角左右朝向（已完成）

- 侧面图之前直接沿用正面图，脸的朝向偏左，导致“向右走”时看起来朝左、“向左走”时反而朝右。
- 把 `baba-side.png` / `baba-side-1.png` 水平镜像，侧面默认朝右；渲染层仍然“向左时翻转”，左右方向就对了。
- 验证：216 passed；`sprites_views.png`、动图、22 张关卡预览、编辑器截图重生成。

### 5.3.52 网格默认关闭 + 狗换新柴犬（已完成）

- 网格默认隐藏：`_App.show_grid` 初值改为 `False`，删掉默认的深浅棋盘和格子线；按 **G** 仍可打开，`run.py --grid` 可截图用。
- 狗换成作者给的新柴犬侧视图（两帧），裁切/缩放到 **32×32**；猫/鱼/花/树/岩浆等仍 16×16。
- 测试：新增 `test_dog_uses_the_new_shiba_art`；`test_grid_view` 默认值改为关闭；共 217 passed。
- 验证：`sprites.png`、`sprites_views.png`、`sprites_anim.gif`、22 张关卡预览、`editor.png`、`word_states.png`、`rule_lock.png`、`grid_off.png` 全部重生成。

### 5.3.53 水/岩浆改成带边框的小块（已完成）

- 按“水/岩浆可以不填满一整格，空着的那边加边界”处理。
- 水/岩浆的 16×16 图改成：四周 1px 透明外边距 + 1px 深色描边 + 12×12 内容；不再铺满整格。
- 渲染层去掉 `FULL_TILE_OBJECTS` 特判，所有物件都用内缩 rect；动画帧重新按 12×12 内容生成（水 4 帧纵向流动，岩浆 3 帧）。
- 测试：`test_liquid_tiles_have_border_and_margin`（四角透明、描边和内容不透明）、`test_objects_use_inset_rect`（所有物件内缩）；共 217 passed。
- 验证：`sprites.png`、`sprites_views.png`、`sprites_anim.gif`、22 张关卡预览、`editor.png`、`word_states.png`、`rule_lock.png`、`grid_off.png`、`grid_on.png` 全部重生成。

### 5.3.54 水/岩浆按邻居自动连边（已完成）

- 修正 5.3.53 的“全都带边框小块”：那样水与水也断开了。
- 现在水/岩浆贴图恢复为铺满整格；渲染时检查四邻：
  - 邻居是同种液体 → 这条边不画东西，直接连上；
  - 邻居不是同种液体（墙/空地/另一种液体）→ 这条边内侧画 1–2px 地板色空隙 + 1px 深色边框。
- 新增 `liquid_open_sides(world,row,col,liquid)` 和 `_draw_liquid`；`tests/test_grid_view.py` 增加邻居判定测试。
- 验证：218 passed；`sprites.png`、`sprites_views.png`、`sprites_anim.gif`、22 张关卡预览、`editor.png`、`word_states.png`、`rule_lock.png`、`grid_off.png`、`grid_on.png` 全部重生成。

### 5.3.55 水/岩浆改成纯色底 + 点状流动（已完成）

- 水：`(48,105,210)` 纯蓝底，5 个白点，每帧整体右下挪 1px，4 帧循环，周期 900ms。
- 岩浆：`(210,85,35)` 橙红底，5 个黑点，同样每帧挪 1px，3 帧循环，周期 1100ms。
- 贴图仍是 16×16 铺满；同种相邻连成一片，异种/墙边保留空隙 + 深色边框（渲染层逻辑不变）。
- 验证：218 passed；`sprites.png`、`sprites_views.png`、`sprites_anim.gif`、22 张关卡预览、`editor.png`、`word_states.png`、`rule_lock.png`、`grid_off.png`、`grid_on.png` 全部重生成。

### 5.3.56 水/岩浆的点改成单个 + 呼吸式晃动（已完成）

- 每格只保留 **1 个点**（水白、岩浆黑），底色不变。
- 动画从“一直向右下漂”改成左右晃：水 4 帧偏移 0/+1/0/-1，岩浆 3 帧偏移 0/+1/-1；周期保持 900ms / 1100ms。
- 验证：218 passed；`sprites.png`、`sprites_views.png`、`sprites_anim.gif`、22 张关卡预览、`editor.png`、`word_states.png`、`rule_lock.png`、`grid_off.png`、`grid_on.png` 全部重生成。

### 5.3.57 水/岩浆的点改成不规则光反射（已完成）

- 每格 3 个点，位置由 `(row, col)` 哈希决定，不再整齐排列；相邻格位置不同。
- 每格只有 1 个点会“闪”：在它的右上角画一个同样的点，原位置的点同时变暗（混入底色），下一帧亮点消失、原点恢复；另外 2 个点始终不动。
- 点由渲染层直接画（底色用纯色填充），不再依赖贴图里的点；水 4 帧/岩浆 3 帧的帧号控制闪烁相位。
- 测试：新增 `liquid_dots` 的位置/固定性/单闪点断言；共 219 passed。
- 验证：`sprites.png`、`sprites_views.png`、`sprites_anim.gif`、22 张关卡预览、`editor.png`、`word_states.png`、`rule_lock.png`、`grid_off.png`、`grid_on.png` 全部重生成。

### 5.3.58 水/岩浆的点再减到每格 1 个（已完成）

- 每格只画 1 个点（位置仍由哈希决定，不规则）；大约 1/3 的格子会闪（右上冒点、原点变暗），其余格子的点完全不动。
- 测试：`liquid_dots` 断言改成“每格 1 个、有些格闪有些格不闪”；共 219 passed。
- 验证：`sprites.png`、`sprites_views.png`、`sprites_anim.gif`、22 张关卡预览、`editor.png`、`word_states.png`、`rule_lock.png`、`grid_off.png`、`grid_on.png` 全部重生成。

### 5.3.59 水/岩浆的点不生成在边缘（已完成）

- 点的位置按可用区域（去掉边框/空隙后的内容区）计算，离四边至少 `点大小 + 闪烁偏移 + 2px`（约 8px），不会再贴边或贴边框。
- 测试改为断言点的坐标在 `[pad, 宽-pad]` 内；共 219 passed。
- 验证：`sprites.png`、`sprites_views.png`、`sprites_anim.gif`、22 张关卡预览、`editor.png`、`word_states.png`、`rule_lock.png`、`grid_off.png`、`grid_on.png` 全部重生成。

### 5.4 关卡 4–8（已完成）

- **04 拆掉规则**：把「停」从「墙 是 停」中推出，规则失效后穿过整排墙；解法 `UDDDD`。
- **05 过河**：把「浮」推进「人 是」句子，让人浮起来；水是普通物件，浮起来主要为碰到同样带 `浮` 的旗；解法 `ULDDDR`。
- **06 开门**：用法是 `钥 是 推 和 开`，推钥匙撞门，钥匙和门一起抵消；解法 `DDDD`。
- **07 传送门**：两个 `TELE` 门成对传送，越过整排墙；解法 `RD`。
- **08 融化**：把带「融」的石头推进火里，石头融化后穿过火；解法 `DDD`。
- 每关配 `solutions/XX.txt`（`URDL` 字符串），`tests/test_solutions.py` 回放判定通关。
- 验证：183 passed（新增 5 条解法回放）；第 4–8 关截图检查。

### 5.5 第 09–10 关与主线 1-1/1-2/2-1/2-2/2-3/2-4/3-1/3-2/3-3/4-1/4-2/4-3/5-1/5-2

- **09 钥匙**：先拼「钥 是 开 和 推」，再推钥匙开门；解法 `ULDLLLDDDRDRR`。
- **10 意识转移**：作者自制并实测通过；关卡文本在 `content/levels/10-意识转移.txt`，暂无自动回放。
- **主线 1-1**：`content/levels/main-1-1.txt`，16×12。
- **主线 1-2**：`content/levels/main-1-2.txt`，16×14。
- **主线 2-1**：`content/levels/main-2-1.txt`，12×9。
- **主线 2-2**：`content/levels/main-2-2.txt`，15×12。
- **主线 2-3**：`content/levels/main-2-3.txt`，15×12；顶部有 `词 是 浮`。
- **主线 2-4**：`content/levels/main-2-4.txt`，16×12；带 `stack` 叠放层和边缘 `墙 是 停`。
- **主线 3-1**：`content/levels/main-3-1.txt`，17×9。
- **主线 3-2**：`content/levels/main-3-2.txt`，14×11；右侧叠放 `词 是 浮`。
- **主线 3-3**：`content/levels/main-3-3.txt`，20×12。
- **主线 4-1**：`content/levels/main-4-1.txt`，11×8。
- **主线 4-2**：`content/levels/main-4-2.txt`，11×10。
- **主线 4-3**：`content/levels/main-4-3.txt`，17×12；右侧和底部有叠放规则。
- **主线 5-1**：`content/levels/main-5-1.txt`，15×10。
- **主线 5-2**：`content/levels/main-5-2.txt`，13×10。
- 第 09 关静态规则放在地图外沿，谜题规则故意留缺口。
- 验证：219 passed；第 9 关截图检查，第 10 关由作者实测。
- 原第 09《石头变箱子》、第 10《沉箱》、第 12《传送钥匙》已删除；《钥匙》顺延为 09。
- 主线 5-3 及后续章节待补。

### 5.6 后续（非关卡）

1. 补主线 5-3 及后续章节。
2. 提示系统。
3. `validate.py` 关卡校验器。
4. 最佳步数与存档扩展。
5. 发布包（已完成）：`tools/build_release.py` → `dist/RuleBox-Windows.zip`，解压双击 `RuleBox.exe`。

### 5.7 官方收录流程

1. 玩家/策划在编辑器保存到 `custom_levels/`；
2. 维护者读文件，确认可解；
3. 复制到 `content/levels/`，用下一个编号，`name` 改成 `0X 标题`；
4. 补 `solutions/0X.txt`、回放测试、截图和文档；
5. 跑 pytest、重新打包发布。

不要直接把未验证草稿放进 `content/levels/`：游戏会把它当正式官方关卡。

## 6. 已知问题

- 传送落点未复查 `STOP`/`SHUT`。
- 没有提示系统，也没有 `validate.py`；关卡“有解”目前只靠解法回放测试。
- `progress.json` 只记录完成，不记录最佳步数。
- 主线 5-3 及后续章节待补；第 10 关、1-1、1-2、2-1、2-2、2-3、2-4、3-1、3-2、3-3、4-1、4-2、4-3、5-1、5-2 暂时只有作者实测，没有自动解法回放。
- 编辑器画布上限 20×20；撤销栈最多 60 步；编辑器不提供“转官方”按钮，官方收录由维护者手动完成。
- 导入依赖剪贴板，剪贴板不可用时需要手动复制 `.code`。
- 美术是 16×16 两帧待机动画（DB16 配色 + 1px 描边），没有朝向/移动动画；词块仍是文字色块；新物件只在编辑器里可用，还没有关卡使用。
- 发布包未做代码签名，Windows SmartScreen 会提示“未知发布者”；分发时说明“更多信息 → 仍要运行”。
- 键盘问题已修（焦点/IME/连发），但需要用户实机再确认；`--debug-keys` 可打印按键。

## 7. 网络（这台机器）

GitHub 时通时断，DNS 可能把 `github.com` 指到不通的 IP。

已经做过：

```powershell
git config --local http.curloptResolve "github.com:443:140.82.114.3"
```

push 超时时换一个 IP：

```powershell
git config --local http.curloptResolve "github.com:443:140.82.113.3"
# 备选：140.82.121.3、20.27.177.113
```

浏览器需要 hosts（管理员）：

```text
140.82.114.3 github.com
```

然后 `ipconfig /flushdns`。

这些配置只在本机、本仓库生效；换机器时删掉，不要写进仓库。

## 8. 离线交接

上级目录（`E:\ds\计概B大作业\`）有：

- `RuleBox-handoff-2026-11-10.zip`：HEAD 快照，不含 git 历史。
- `RuleBox-handoff-2026-11-10.bundle`：完整 git 历史，可离线 clone。

```powershell
git clone RuleBox-handoff-2026-11-10.bundle RuleBox
```

## 9. 给新 agent 的启动提示词

把下面整段贴给新 agent：

```text
你接手一个已有项目 RuleBox，工作目录 E:\ds\计概B大作业\RuleBox。

第一步：
1. 读 AGENTS.md、docs/HANDOFF.md、docs/plan.md。
2. 运行 .\.venv\Scripts\python.exe -m pytest -q，确认 219 passed。
3. 运行 .\.venv\Scripts\python.exe run.py，确认开始菜单能启动。

约束：
- 不要用 PATH 里的 python（MSYS2，没有 pip）。
- core/ 不能 import pygame。
- 改行为前先写测试；改完跑全量 pytest。
- 不要重写 UI，不要引入新框架。

下一项按 5.6 补主线 5-3 或做提示系统；改动关卡时继续配 `solutions/XX.txt` 回放。
先给我看关卡设计与测试计划，等我确认后再改代码，不要直接提交。
```

## 10. 交接检查清单

- [x] 代码已推送，远程 = 本地
- [x] 测试 219 passed
- [x] 计划 / 清单 / AI 记录进仓库
- [x] 交接 tag
- [x] 新 agent 跑通测试
- [ ] 用户实机确认键盘

























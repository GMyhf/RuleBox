# RuleBox（规则盒子）项目报告

> 计算概论 B · 大作业  
> 姓名：杨文铠  
> 院系：工学院  
> 学号：2600011137  
> 项目名称：RuleBox（规则盒子）  
> GitHub：https://github.com/Ultra-Y/RuleBox  
> 最终提交版本：v1.0.0-final  
> 日期：2026-12-02

---

## 摘要

RuleBox 是一款中文词块推箱解谜游戏。玩家操控「人」，推动场上的箱子，也推动写有规则的词块；墙是否挡路、箱子能否被推、什么算胜利，都由场上拼出的规则句决定。

本游戏的灵感来源为游戏《Baba is you》，参考了部分关卡设计与机制。

项目的重点不是堆关卡，而是把“规则改写”做成一个**可解释、可测试、可复现**的完整系统：规则扫描、推链、接触结算、撤销和关卡编辑器都有明确的数据结构与测试。

当前完成：

- 官方关卡 **28 关**：教程 10 关，第一章 1-1/1-2，第二章 2-1/2-2/2-3/2-4，第三章 3-1/3-2/3-3，第四章 4-1/4-2/4-3，第五章 5-1/5-2/5-3/5-4，第六章 6-1/6-2；
- 自动测试 **237 passed**；
- Windows 免安装包 `dist/RuleBox-Windows.zip`；
- 16 种物件、词块与规则编辑器、分享码、撤销/重做、关卡试玩。

![6-2 关卡](preview_main_6_2.png)

---

## 1. 项目背景与目标

### 1.1 面向谁

面向喜欢推箱、规则解谜和“发现漏洞”的玩家，也面向需要一个小型完整项目案例的课程评阅者。

### 1.2 要解决的问题

传统推箱的规则固定：墙永远挡路，箱子永远能被推，终点永远在固定位置。RuleBox 把规则变成场上的实体，玩家可以：

- 把「墙 是 停」中的「停」推走，让墙失去阻挡；
- 拼出「箱 是 赢」，让箱子成为终点；
- 用「人 是 浮」越过水面；
- 用「钥 是 开」打开门；
- 用「人 有 箱」让被消灭的人原地生成箱子；
- 用「箱 有 钥 和 箱」让箱子被消灭时同格生成钥匙和箱子；
- 用「弱」「移」「拉」等属性构造更复杂的连锁。

### 1.3 设计目标

1. **规则是实物**：规则不是菜单开关，而是可推、可拆、可重组的词块。
2. **一关一个洞察**：每关聚焦一个规则变化，不靠手速和随机。
3. **失败零成本**：随时撤销、重开，鼓励试错。
4. **行为可验证**：关键机制有 pytest 覆盖，不靠“看起来能跑”。

---

## 2. 功能展示

### 2.1 开始菜单与选关

官方关卡按教程、章节分类；自制关卡单独存放，进度独立。

![官方关卡分类](official.png)

### 2.2 游戏棋盘

- 方向键/WASD 移动；
- 空格等待（只推进「移」物件）；
- Z 撤销、R 重开、G 显示/隐藏网格、Esc 菜单；
- 规则面板显示当前生效的规则；
- 未生效词块自动压暗，被拒绝的变形句在主语上画红叉。

![编辑器](editor.png)

### 2.3 关卡编辑器

- 画布 5×5–20×20，默认完全空白，不自动围墙；
- 一个格子可以叠放一个物件 + 一个词块；
- 左键放置/叠放，右键移除顶层；
- 支持保存、打开、重命名、删除、试玩、撤销/重做；
- 支持分享码导出/导入；
- 调色板 53 项：17 物件（含空）+ 36 词块。

### 2.4 发布包

Windows 免安装包由 PyInstaller 构建：

```text
dist/RuleBox-Windows.zip
```

解压后双击 `RuleBox.exe` 即可运行；玩家说明见 `docs/HOW-TO-PLAY.txt`。

---

## 3. 系统设计

### 3.1 模块划分

```text
run.py
src/rulebox/
├── core/                 # 纯逻辑，不依赖 pygame
│   ├── entities.py       # 物件/词块定义
│   ├── level.py          # 关卡 DSL 与解析
│   ├── world.py          # 网格、实体栈、快照/撤销
│   ├── rules.py          # 规则扫描与解析
│   ├── resolve.py        # 属性查询、接触结算
│   ├── movement.py       # 移动、推链、拉链、移
│   ├── game.py           # 一局游戏状态
│   ├── catalog.py        # 官方/自制关卡与进度
│   └── level_builder.py  # 编辑器 DSL、分享码
└── ui/
    ├── app.py            # 菜单、选关、棋盘渲染、输入
    ├── editor.py         # 关卡编辑器
    └── sprites.py        # 像素素材加载与动画
```

**核心约束**：`core/` 不导入 pygame，所有规则、移动、关卡逻辑都能在无显示器环境测试。UI 只通过 `Game` 驱动世界。

### 3.2 数据表示

- 棋盘：`World.cells: list[list[list[Entity]]]`；
- 每格是实体栈，支持「你」与普通物件重叠；
- 关卡文件只保存每格底层实体，额外的叠放层保存到 `Level.stacks`；
- `Entity` 是不可变 dataclass，行为由规则解析结果决定；
- `World.snapshot()` 保存棋盘、移动方向、移动前位置；撤销时整体恢复。

### 3.3 规则扫描

1. 按行、列找出连续词块段；
2. 每段枚举所有长度至少 3 的子串，交给 `parse_sentence`；
3. 保留不被更长合法句包含的子句，允许重叠、前缀、后缀；
4. `parse_run_spans` 用记忆化搜索切分相邻句，支持 `墙 是 停 人 是 你` 这种连续排列；
5. `Rule` 统一表示属性、否定、变形、`有` 生成；`A 有 B 和 C` 按顺序生成多个目标；
6. 同一名词的规则合并为属性表、变形表、生成表；自指 `A 是 A` 锁定 A 的变形。

规则示例：

```text
人 是 你
墙 是 停
箱 是 推
旗 是 赢
水 是 浮
人 有 箱
```

### 3.4 移动与推链

- 每一步先 `snapshot()`；
- 找出所有「你」，逐个尝试移动；
- 目标格有词块或 `PUSH` 物件时递归推链；
- 同一格多个可推物件作为一组一起推，而不是一个一个推；
- 目标格有不可推 `STOP`/`SHUT` 时挡住；
- 推链任意一层失败，整个移动回滚；
- 「你」与物块同格时只移动 YOU 实体，不带走同格物块；
- 浮层、沉、开关、热融、弱等属性在移动后统一结算。

### 3.5 接触结算

固定顺序：

```text
传送 → 沉 → 开/关 → 热/融 → 弱 → 「有」生成 → 变形 → 判负
```

这样同一格中多个属性同时出现时，结果可预测、可测试。

### 3.6 撤销

每次尝试移动前保存快照；失败移动回滚，不留下历史。成功移动后保留快照，`Z` 可以恢复上一回合的棋盘、叠放层、移动方向和移动前位置。

---

## 4. 课程知识应用

### 4.1 数据结构

| 结构 | 用途 | 选择理由 |
| :--- | :--- | :--- |
| 二维网格 + 每格列表 | 棋盘与叠放 | 随机访问 `O(1)`，叠放和撤销直观 |
| 不可变 `Entity` | 物件/词块 | 避免行为状态藏在实体里，规则解析结果统一驱动 |
| 集合/字典 | 属性表、变形表、生成表 | 规则查询按名词合并，避免每次移动重复遍历规则 |
| 记忆化搜索 | 相邻句切分 | 避免重复解析同一后缀，支持连续多句 |
| 栈 | 撤销历史 | 后进先出，和“一步一快照”一致 |

### 4.2 复杂度

设地图为 `R×C`，连续词块段长度为 `L`，推链长度为 `d`，格子栈大小为 `s`：

- 快照/撤销：`O(R×C)`；
- 规则扫描：每段枚举 `O(L²)` 个子串，每个子串解析最坏 `O(L)`；`L` 受地图尺寸限制；
- 单步移动：主要开销为推链 `O(d·s)`；
- 关卡加载：`O(R×C)`；
- 空间：棋盘 `O(R×C)`，历史每步 `O(R×C)`。

项目优先保证规则可解释和可测试，而不是追求超大关卡；因此选择 Python、实体栈和整盘快照，而不是复杂的增量数据结构。

### 4.3 工程取舍

- **core/UI 分离**：规则可以在无 pygame 环境下测试；
- **DSL 关卡**：关卡是文本，便于 review、diff、分享码和自动测试；
- **规则驱动**：新物件默认没有行为，行为来自规则，减少硬编码分支；
- **测试先行**：新机制先补失败测试，再实现；
- **固定结算顺序**：用文档和测试锁定属性交互，避免“能跑但不可解释”。

---

## 5. 测试与验证

### 5.1 自动测试

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

结果：

```text
237 passed
```

覆盖范围：

- 关卡 DSL 解析、错误坐标、宽度错误；
- 规则扫描、相邻句、自指锁、变形；
- 推箱、推词、推链、重叠、撤销；
- 浮层、热/融、开/关、传送、沉、败；
- 弱、移、拉、`有` 生成、背景物件；
- 官方关卡目录、分类、编辑器、分享码；
- 04–09 解法回放测试。

### 5.2 边界用例

- `A 是 A` 锁定 A 的变形；冲突的 `A 是 B` 不生效；
- 浮物件不能穿过同层 `STOP`，但可以穿过异层物件；
- 沉会移除同格非浮实体，浮实体免疫；
- 弱物件碰到不可推物件（包括无属性背景）消失；可推物件/词块不触发；
- 移物件无历史方向时跟随按键；撞边/停/推链尽头反向；
- 拉动物件可以穿过无推无停的背景，但不能穿过推/停/关、词块或其他「你」；
- 弱死亡后 `有` 生成的物件回到移动前位置，避免和停物件重叠。

### 5.3 人工验证

- 28 个官方关卡逐关加载、截图检查；
- 编辑器保存、打开、试玩、分享码导入导出；
- Windows 包解压启动；
- 菜单、分类页、选关页截图与关卡数量一致。

---

## 6. AI 协作说明

- **使用工具**：DeepSeek Harness 编码代理；局部核心逻辑使用 Qoder CN 子 agent（详见 `docs/ai-log.md`）。
- **AI 参与环节**：需求梳理、代码实现、测试补充、调试、文档和截图；Qoder 中的 Kimi K3 参与过试玩反馈。
- **本人完成的设计、修改与判断**：
  - 确定 RuleBox 的中文词块推箱方向；
  - 设计并提供主线关卡，逐关试玩和反馈；
  - 决定「有 / 弱 / 移 / 拉」等机制的最终语义；
  - 审查 AI 产出的代码与测试，确认发布版本。
- **验证方法及结果**：237 passed；28 关人工试玩/截图；Windows 包启动；编辑器流程检查。
- **代表性协作记录**：`docs/ai-log.md`，按“要求 → AI 产出 → 我的判断 → 验证”记录。
- **外部资源**：Pygame 2.6.1；部分关卡的谜题概念参考《Baba Is You》（Hempuli / Arvi Teikari），但未复制其代码、关卡文件、美术或音频；像素素材由项目内生成脚本/素材流程制作。

### 6.1 代表性 AI 协作案例

下面是开发过程中真实发生的 AI 协作对话截图，作为 AI 参与环节、判断与改进的证据。每组先由作者提出需求，AI 修改实现或文档，再由作者用 pytest、试玩和截图验证；AI 的结论没有被当作测试结果直接采信。

**证据 1｜浮、沉与「词」属性**

要求：浮物免疫沉、词块受「词」影响、浮词块可被任意层的「你」推动。AI 修改属性判定和移动过滤，回归测试通过。

![浮沉与词属性](ai-evidence/01-floating-word.png)

**证据 2｜「有」与「拉」**

要求：「有」让被消灭的物件原地生成后续物件，「拉」让物件跟随移动。AI 先梳理规则数据结构和接触/移动入口，再补测试。

![有与拉](ai-evidence/02-has-pull.png)

**证据 3｜「移」与等待**

要求：失去「你」但场上还有「移」物件时，不立即失败，可以空格等待或主动重开。AI 修改失败判定，并保留 237 条回归测试。

![移与等待](ai-evidence/03-move-wait.png)

**证据 4｜「败」的接触结果**

要求：碰到败物件时「你」消失，而不是直接判负；多个「你」分别判定。AI 改为移除同格「你」，失去最后一个才失败。

![败的接触结果](ai-evidence/04-defeat.png)

**证据 5｜「有」的多目标生成**

要求：箱有钥和箱，箱子消灭时在同一格按顺序生成钥匙和箱子。AI 把生成表改为目标列表并补充同格生成测试。

![多目标生成](ai-evidence/05-multi-spawn.png)

**证据 6｜「弱」与「移」**

要求：弱物件碰到不可推物会消失；移物件按上次方向移动，空格等待也能推进。AI 完成属性表、移动和等待逻辑，并补边界测试。

![弱与移](ai-evidence/06-weak-move.png)

> 以上截图只作为协作过程证据；最终结论以仓库中的 pytest、人工试玩和构建产物为准。

---

## 7. 参考与原创声明

- 部分教程和主线关卡在**谜题概念、规则组合和关卡结构**上参考或受启发于《Baba Is You》（Hempuli / Arvi Teikari）。参考主要集中在推词改规则、浮水、开门、传送、融化等机制演示。
- 其中1-1 1-2 2-1 2-2 2-3 2-4 3-3 4-2 4-3 5-3 6-1 6-2 均参考了《Baba Is You》的关卡。
- 本项目**没有复制**《Baba Is You》的关卡文件、源代码、美术、音频或 UI 资源；关卡文本、规则实现、界面和像素素材均由本项目制作。
- 部分关卡布局在原作关卡基础上做了适配和小改动；具体实现使用 RuleBox 自己的关卡 DSL 和代码。

---

## 8. 已知局限与改进

- 第 10 关和主线 1-1…6-2 暂无自动解法回放（04–09 有）；
- 没有提示系统；
- 没有 `validate.py` 自动检查“关卡是否可解”；
- 没有最佳步数和更完整的存档扩展；
- 编辑器画布上限 20×20，官方收录仍需维护者手动复制并补测试；
- 传送落点暂未重新检查 `STOP`/`SHUT` 等占用；
- 发布包需在 Windows 上用 PyInstaller 构建，GitHub 推送网络可能不稳定。

后续计划：补 6-3 及后续章节、提示系统、关卡校验器、最佳步数。

---

## 9. 复现步骤

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe run.py
```

打包：

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-build.txt
.\.venv\Scripts\python.exe tools\build_release.py
```

产物：`dist/RuleBox-Windows.zip`。

---

## 10. 提交信息

- GitHub：https://github.com/Ultra-Y/RuleBox
- 最终 commit / tag：v1.0.0-final
- PDF 对应原始文档：`docs/REPORT.md`
- 项目截图：`docs/preview_main_6_2.png`、`docs/editor.png`、`docs/official.png`
- 离线备案：若无法访问 GitHub，可使用随 Canvas 附上的 `RuleBox-Windows.zip`；解压后双击 `RuleBox.exe` 即可运行，无需 Python。

---

## 作者的话

《Baba Is You》是我初中时看主播游玩的一款解密游戏，给阅历尚浅的我带来了巨大的震撼，第一次知道原来推箱子这么一个简单的游戏也可以在这个基础上拓展出如此神奇的世界，属于是解谜游戏的初步启蒙了（）。

等到自己设计关卡时才知道关卡设计的困难，先是构想需要达成的效果，再逆向回推关卡，做了几个就快给我neuron烧光，不得不佩服Arvi Teikari居然做出了两百多个关卡。

由于时间，精力和能力的限制，许多想法未能付诸实践，不过我并不打算加入提示，我觉得解密的过程才是最有趣的，所有的提示已经包含在关卡内了，只是需要自己思考和发现。

我扔给qoder里面的kimi k3 玩，它在教程第三关就卡住了半小时，是不是这种非惯性思维还是太难了？

我还用ai做了Windows安装包给我朋友试玩，反馈是有点难，但很多是原游戏就有的关卡设计，我只是照搬到这个游戏并做了一点点小改动，总之是可以通关的。

---

## 附录 A：关键代码摘录

以下摘录用于展示关键实现，不是完整源码；完整源码见 GitHub tag `v1.0.0-final`。

### A.1 关卡解析：每个格子独立 Entity

`src/rulebox/core/level.py:174–192`

```python
def _cell_at(
    symbol: str,
    col: int,
    line_no: int,
    source: str,
    legend: dict[str, Entity | None],
) -> Entity | None:
    if symbol not in legend:
        raise LevelFormatError(
            f"符号 {symbol!r} 没有在 legend 中定义（第 {col + 1} 列）", line_no, source
        )
    entity = legend[symbol]
    if entity is None:
        return None
    # 每个格子必须有自己的 Entity 实例；否则同一种物件/词块会共享
    # id(entity)，移动方向、删除和「移」的查找都会互相干扰。
    if entity.kind == "word":
        return make_word(entity.text)
    return make_object(entity.id)
```

### A.2 实体栈、快照与撤销

`src/rulebox/core/world.py:36–50`

```python
class World:
    def __init__(self, level: Level):
        self.name = level.name
        self.width = level.width
        self.height = level.height
        self.cells: Grid = [
            [[] if entity is None else [entity] for entity in row]
            for row in level.cells
        ]
        for (row, col), entities in level.stacks.items():
            self.cells[row][col].extend(entities)
        self.move_dirs: dict[int, tuple[int, int]] = {}
        self.last_positions: dict[int, tuple[int, int]] = {}
        self._history: list[
            tuple[Grid, dict[int, tuple[int, int]], dict[int, tuple[int, int]]]
```

`src/rulebox/core/world.py:117–131`

```python
    def snapshot(self) -> None:
        """在一步操作之前调用，之后就能 undo 回来。"""
        self._history.append(
            (
                [[cell[:] for cell in row] for row in self.cells],
                dict(self.move_dirs),
                dict(self.last_positions),
            )
        )

    def undo(self) -> bool:
        if not self._history:
            return False
        self.cells, self.move_dirs, self.last_positions = self._history.pop()
        return True
```

### A.3 规则扫描

`src/rulebox/core/rules.py:216–244`

```python
def _scan_run_spans(tokens: list[str]) -> list[tuple[int, int, Rule]]:
    """扫描一段词块里所有合法子句；长句优先，允许子句重叠。

    例如「旗 是 箱 是 开」会同时得到「旗 是 箱」和「箱 是 开」；
    「人 旗 是 开」只取后缀「旗 是 开」；
    「旗 是 开 关」只取前缀「旗 是 开」。
    """
    candidates: list[tuple[int, int, Rule]] = []
    total = len(tokens)
    for start in range(total):
        for end in range(start + 3, total + 1):
            rule = parse_sentence(tokens[start:end])
            if rule is not None:
                candidates.append((start, end, rule))

    # 只保留不被其他合法句包含的候选，避免「人 是 你 和 推」再拆出「人 是 你」。
    kept: list[tuple[int, int, Rule]] = []
    for index, (start, end, rule) in enumerate(candidates):
        contained = any(
            other_index != index
            and other_start <= start
            and end <= other_end
            and (other_start < start or end < other_end)
            for other_index, (other_start, other_end, _other_rule) in enumerate(candidates)
        )
        if not contained:
            kept.append((start, end, rule))
    kept.sort(key=lambda item: (item[0], item[1]))
    return kept
```

### A.4 自动移动：队首排序与同格分组

`src/rulebox/core/movement.py:145–185`

```python
def _move_auto(
    world: World,
    actors: list[tuple[Entity, tuple[int, int]]],
    props: dict[str, set[str]],
    ruled: set[str],
    trail: list[Entity],
    *,
    skip: list[Entity] | None = None,
) -> bool:
    """让「移」物件按记录方向走一步；不会触发胜利，撞边/停时反向。"""
    moved = False
    ordered = sorted(
        actors,
        key=lambda item: _auto_sort_key(world, item[0], item[1]),
    )
    for entity, (dr, dc) in ordered:
        if any(candidate is entity for candidate in trail):
            continue
        if skip and any(candidate is entity for candidate in skip):
            continue
        locations = world.find(lambda candidate: candidate is entity)
        if len(locations) != 1:
            continue
        row, col = locations[0][0], locations[0][1]
        if not any(candidate is entity for candidate in world.entities_at(row, col)):
            continue
        group = [
            other
            for other, (other_dr, other_dc) in ordered
            if (other_dr, other_dc) == (dr, dc)
            and not any(candidate is other for candidate in trail)
            and not (skip and any(candidate is other for candidate in skip))
            and (other_locations := world.find(lambda candidate: candidate is other))
            and len(other_locations) == 1
            and other_locations[0][0] == row
            and other_locations[0][1] == col
        ]
        if len(group) > 1:
            if _push_group(world, group, dr, dc, props, ruled, trail):
                moved = True
            continue
```

### A.5 接触结算

`src/rulebox/core/resolve.py:119–135`

```python
def apply_contacts(
    world: World, props: dict[str, set[str]]
) -> list[tuple[int, int, Entity]]:
    """接触结算：沉 → 开/关 → 热/融 → 弱 → 败；返回被消灭的实体。"""
    removed: list[tuple[int, int, Entity]] = []
    for victims in (
        _cancel_victims(world, props),
        _shut_victims(world, props),
        _melt_victims(world, props),
        _weak_victims(world, props),
        _defeat_victims(world, props),
    ):
        for row, col, entity in victims:
            if any(current is entity for current in world.entities_at(row, col)):
                world.remove(row, col, entity)
                removed.append((row, col, entity))
    return removed
```

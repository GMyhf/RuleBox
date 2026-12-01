"""Pygame 游戏窗口：开始菜单、选关、游戏与 HUD。"""

from __future__ import annotations

import re
import sys
from pathlib import Path

from ..core.catalog import (
    Progress,
    discover_custom,
    discover_levels,
    first_unfinished,
)
from ..core.game import Game
from ..core.level import load_level, parse_level
from ..core.rules import (
    active_word_positions,
    blocked_transform_word_positions,
    effective_rules,
    parse_rules,
)
from .editor import Editor
from .sprites import animation_frame, draw_object

WIDTH, HEIGHT = 980, 680
MARGIN, TOP, BOTTOM = 40, 100, 170

BG = (24, 26, 34)
FLOOR_A = (50, 54, 66)
FLOOR_B = (56, 60, 74)
GRID_LINE = (34, 36, 46)
LIQUIDS = {"water", "lava"}
LIQUID_BORDER = (30, 24, 30)
LIQUID_STYLE = {
    "water": ((48, 105, 210), (250, 250, 245)),
    "lava": ((210, 85, 35), (25, 18, 22)),
}


def _mix(row: int, col: int, salt: int) -> int:
    n = (row * 374761393 + col * 668265263 + salt * 2246822519) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return (n ^ (n >> 16)) & 0xFFFFFFFF


def liquid_dots(row: int, col: int, width: int, height: int, pad: int):
    """每格只有 1 个点，离四边至少 pad 像素；大约三分之一的格子会闪。"""
    pad = min(pad, max(1, (min(width, height) - 1) // 2))
    span_x = max(1, width - pad * 2)
    span_y = max(1, height - pad * 2)
    h = _mix(row, col, 0)
    dx = pad + h % span_x
    dy = pad + (h >> 8) % span_y
    twinkle = _mix(row, col, 9) % 3 == 0
    return ((dx, dy, twinkle),)


def _blend(a, b, t: float):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))



def liquid_open_sides(world, row: int, col: int, liquid: str):
    """返回上/右/下/左四条边是否“露在外面”（邻居不是同种液体）。"""
    open_sides = []
    for dr, dc in ((-1, 0), (0, 1), (1, 0), (0, -1)):
        nr, nc = row + dr, col + dc
        if not (0 <= nr < world.height and 0 <= nc < world.width):
            open_sides.append(True)
            continue
        same = any(
            entity.kind == "object" and entity.id == liquid
            for entity in world.entities_at(nr, nc)
        )
        open_sides.append(not same)
    return tuple(open_sides)


def floor_color(row: int, col: int, show_grid: bool):
    """显示网格时用深浅交替的地板；隐藏网格时用单色地板。"""
    if not show_grid:
        return FLOOR_A
    return FLOOR_A if (row + col) % 2 == 0 else FLOOR_B


def entity_rect(x: int, y: int, cell: int, entity):
    """所有物件都留出内边距（水和岩浆现在是带边框的小块，不再铺满）。"""
    import pygame

    inset = max(3, cell // 12)
    return pygame.Rect(x + inset, y + inset, cell - inset * 2, cell - inset * 2)
TITLE = (236, 238, 245)
HINT = (150, 155, 170)
RULE_TEXT = (196, 202, 218)
TEXT_DARK = (26, 26, 32)
TEXT_LIGHT = (242, 242, 248)
WIN = (255, 226, 128)
LOSE = (255, 150, 150)
SELECT_BG = (62, 72, 100)
MENU_OPTIONS = ("开始游戏", "官方关卡", "自制关卡", "关卡编辑器", "退出")


class _App:
    def __init__(self, official, progress: Progress, custom=None):
        self.official = official
        self.custom = list(custom or [])
        self.entries = official
        self.progress = progress
        self.screen = "menu"  # menu | official | select | play | editor
        self.menu_index = 0
        self.official_index = 0
        self.select_index = 0
        self.select_mode = "official"
        self.select_entries = list(official)
        self.select_for_edit = False
        self.level_index: int | None = None
        self.play_entries: list = []
        self.play_return = "menu"
        self.game: Game | None = None
        self.editor: Editor | None = None
        self.layout: tuple[int, int, int] | None = None
        self.fonts: dict | None = None
        self.facing = "down"
        self.show_grid = False

    def start_index(self, index: int, entries=None) -> None:
        entries = list(entries) if entries is not None else list(self.entries)
        if not (0 <= index < len(entries)):
            return
        self.play_entries = entries
        self.level_index = index
        self.play_return = "menu"
        self._load(entries[index].path)

    def start_path(self, path: Path) -> None:
        path = Path(path)
        for entries in (self.official, self.custom):
            for index, entry in enumerate(entries):
                if entry.path.resolve() == path.resolve():
                    self.start_index(index, entries)
                    return
        self.play_entries = []
        self.level_index = None
        self.play_return = "menu"
        self._load(path)

    def _load(self, path: Path) -> None:
        self._prepare_level(load_level(path))

    def _prepare_level(self, level) -> None:
        self.game = Game(level)
        try:
            import pygame

            pygame.key.stop_text_input()
        except Exception:
            pass
        world = self.game.world
        cell = min(
            (WIDTH - MARGIN * 2) // world.width,
            (HEIGHT - TOP - BOTTOM) // world.height,
            56,
        )
        grid_w, grid_h = cell * world.width, cell * world.height
        ox = (WIDTH - grid_w) // 2
        oy = TOP + (HEIGHT - TOP - BOTTOM - grid_h) // 2
        self.layout = (ox, oy, cell)
        self.fonts = {
            "object": _font(max(14, cell // 2)),
            "word": _font(max(12, cell // 3)),
        }
        self.screen = "play"
        self.facing = "down"

    def mark_win(self) -> None:
        if self.level_index is not None and self.level_index < len(self.play_entries):
            self.progress.mark(self.play_entries[self.level_index].key)

    def next_level(self) -> None:
        if self.play_return == "editor":
            self.open_editor()
            return
        if not self.play_entries or self.level_index is None:
            self.open_select(self.select_mode)
            return
        index = self.level_index + 1
        if index < len(self.play_entries):
            self.start_index(index, self.play_entries)
        else:
            self.open_select(self.select_mode)

    def open_official(self) -> None:
        self.official_index = 0
        self.screen = "official"

    def open_select(self, mode: str = "official", for_edit: bool = False) -> None:
        self.select_mode = mode
        if mode == "tutorial":
            self.select_entries = [
                entry for entry in self.official if entry.category == "tutorial"
            ]
        elif mode == "chapter1":
            self.select_entries = [
                entry for entry in self.official if entry.chapter == 1
            ]
        elif mode == "chapter2":
            self.select_entries = [
                entry for entry in self.official if entry.chapter == 2
            ]
        elif mode == "chapter3":
            self.select_entries = [
                entry for entry in self.official if entry.chapter == 3
            ]
        elif mode == "chapter4":
            self.select_entries = [
                entry for entry in self.official if entry.chapter == 4
            ]
        elif mode == "chapter5":
            self.select_entries = [
                entry for entry in self.official if entry.chapter == 5
            ]
        elif mode == "chapter6":
            self.select_entries = [
                entry for entry in self.official if entry.chapter == 6
            ]
        elif mode == "custom":
            self.select_entries = list(self.custom)
        else:
            self.select_entries = list(self.official)
        self.select_for_edit = for_edit
        self.select_index = 0
        if self.level_index is not None and self.play_entries:
            current = self.play_entries[self.level_index]
            for index, entry in enumerate(self.select_entries):
                if entry.path.resolve() == current.path.resolve():
                    self.select_index = index
                    break
        self.screen = "select"

    def open_editor(self) -> None:
        if self.editor is None:
            self.editor = Editor(
                on_changed=self.reload_entries,
                on_back=self.back_to_menu,
                on_playtest=self.play_editor_level,
                on_open=lambda: self.open_select("custom", for_edit=True),
            )
        self.screen = "editor"
        try:
            import pygame

            pygame.key.start_text_input()
        except Exception:
            pass

    def edit_custom(self, index: int) -> None:
        if not (0 <= index < len(self.custom)):
            return
        self.open_editor()
        self.editor.load_path(self.custom[index].path)

    def play_editor_level(self, text: str) -> bool:
        try:
            level = parse_level(text, source="<editor>")
        except Exception:
            return False
        self.game = Game(level)
        self._prepare_level(level)
        self.play_entries = []
        self.level_index = None
        self.play_return = "editor"
        return True

    def back_to_menu(self) -> None:
        self.screen = "menu"
        try:
            import pygame

            pygame.key.stop_text_input()
        except Exception:
            pass

    def reload_entries(self) -> None:
        self.official = discover_levels()
        self.custom = discover_custom()
        self.entries = self.official
        if self.select_mode == "tutorial":
            self.select_entries = [
                entry for entry in self.official if entry.category == "tutorial"
            ]
        elif self.select_mode == "chapter1":
            self.select_entries = [
                entry for entry in self.official if entry.chapter == 1
            ]
        elif self.select_mode == "chapter2":
            self.select_entries = [
                entry for entry in self.official if entry.chapter == 2
            ]
        elif self.select_mode == "chapter3":
            self.select_entries = [
                entry for entry in self.official if entry.chapter == 3
            ]
        elif self.select_mode == "chapter4":
            self.select_entries = [
                entry for entry in self.official if entry.chapter == 4
            ]
        elif self.select_mode == "chapter5":
            self.select_entries = [
                entry for entry in self.official if entry.chapter == 5
            ]
        elif self.select_mode == "chapter6":
            self.select_entries = [
                entry for entry in self.official if entry.chapter == 6
            ]
        elif self.select_mode == "custom":
            self.select_entries = self.custom
        else:
            self.select_entries = self.official


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    parsed = _parse_args(args)
    if parsed is None:
        return 0
    level_path, frames, shot, debug_keys, start_editor, facing, show_grid = parsed
    if level_path is not None and not level_path.exists():
        print(f"找不到关卡：{level_path}", file=sys.stderr)
        return 2

    official = discover_levels()
    custom = discover_custom()
    progress = Progress()

    try:
        import pygame  # noqa: F401
    except ImportError:
        if level_path is not None:
            print(Game(load_level(level_path)).world.to_ascii())
        else:
            print("官方关卡：")
            for entry in official:
                mark = "*" if progress.is_completed(entry.key) else " "
                print(f"[{mark}] {entry.display_name}")
            print("自制关卡：")
            for entry in custom:
                mark = "*" if progress.is_completed(entry.key) else " "
                print(f"[{mark}] {entry.display_name}")
        print("\n安装：pip install pygame")
        return 0

    return _run(
        official,
        custom,
        progress,
        level_path,
        frames,
        shot,
        debug_keys,
        start_editor,
        facing,
        show_grid,
    )


def _parse_args(args: list[str]):
    level_path: Path | None = None
    frames = 0
    shot: Path | None = None
    debug_keys = False
    start_editor = False
    facing = "down"
    show_grid = False
    i = 0
    while i < len(args):
        arg = args[i]
        if arg in ("-h", "--help"):
            print(
                "用法：python run.py [关卡文件] [--editor] [--frames N] "
                "[--shot 图片路径] [--facing down|up|left|right] [--grid] [--debug-keys]"
            )
            return None
        if arg == "--frames":
            try:
                frames = int(args[i + 1])
            except (IndexError, ValueError):
                print("--frames 需要跟一个整数", file=sys.stderr)
                return None
            i += 2
            continue
        if arg == "--shot":
            if i + 1 >= len(args):
                print("--shot 需要跟一个图片路径", file=sys.stderr)
                return None
            shot = Path(args[i + 1])
            i += 2
            continue
        if arg == "--facing":
            if i + 1 >= len(args) or args[i + 1] not in ("down", "up", "left", "right"):
                print("--facing 需要 down/up/left/right", file=sys.stderr)
                return None
            facing = args[i + 1]
            i += 2
            continue
        if arg == "--grid":
            show_grid = True
            i += 1
            continue
        if arg == "--no-grid":
            show_grid = False
            i += 1
            continue
        if arg == "--debug-keys":
            debug_keys = True
            i += 1
            continue
        if arg == "--editor":
            start_editor = True
            i += 1
            continue
        level_path = Path(arg)
        i += 1
    return level_path, frames, shot, debug_keys, start_editor, facing, show_grid


def _run(
    official,
    custom,
    progress: Progress,
    initial_level,
    frames: int,
    shot,
    debug_keys: bool,
    start_editor: bool = False,
    facing: str = "down",
    show_grid: bool = False,
) -> int:
    import pygame

    pygame.init()
    try:
        screen = pygame.display.set_mode((WIDTH, HEIGHT))
    except pygame.error as exc:
        print(f"无法创建窗口：{exc}", file=sys.stderr)
        return 1

    try:
        pygame.key.stop_text_input()
    except AttributeError:
        pass
    _focus_window(pygame)
    pygame.key.set_repeat(0)
    clock = pygame.time.Clock()

    chrome = {
        "logo": _font(64),
        "title": _font(28),
        "menu": _font(24),
        "hint": _font(15),
        "rule": _font(18),
        "object": _font(22),
        "word": _font(14),
    }
    app = _App(official, progress, custom)
    if start_editor:
        app.open_editor()
    elif initial_level is not None:
        app.start_path(initial_level)
    else:
        app.screen = "menu"
    if app.screen == "play":
        app.facing = facing
        app.show_grid = show_grid
    moves = _move_map()

    running = True
    drawn = 0
    repeat_at = 0
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if debug_keys:
                    print(
                        f"KEY key={event.key} unicode={event.unicode!r} "
                        f"focused={pygame.key.get_focused()} screen={app.screen}"
                    )
                if event.key in moves:
                    repeat_at = pygame.time.get_ticks() + 180
                if not _handle_event(app, event.key, event.unicode, moves):
                    running = False
            elif (
                event.type == pygame.TEXTINPUT
                and app.screen == "editor"
                and app.editor is not None
            ):
                app.editor.handle_text(event.text)
            elif (
                event.type == pygame.MOUSEBUTTONDOWN
                and app.screen == "editor"
                and app.editor is not None
            ):
                app.editor.handle_click(event.pos, event.button)

        now = pygame.time.get_ticks()
        game = app.game
        if (
            running
            and app.screen == "play"
            and game is not None
            and not game.won
            and not game.lost
            and now >= repeat_at
        ):
            pressed = pygame.key.get_pressed()
            for key, (dr, dc) in moves.items():
                if pressed[key]:
                    _move_game(app, dr, dc)
                    repeat_at = now + 110
                    break

        _draw(screen, app, chrome)
        pygame.display.flip()

        drawn += 1
        if shot is not None and drawn == 1:
            shot.parent.mkdir(parents=True, exist_ok=True)
            pygame.image.save(screen, str(shot))
            running = False
        if frames and drawn >= frames:
            running = False
        clock.tick(60)

    pygame.quit()
    return 0


def _move_map() -> dict[int, tuple[int, int]]:
    import pygame

    return {
        pygame.K_UP: (-1, 0),
        pygame.K_w: (-1, 0),
        pygame.K_DOWN: (1, 0),
        pygame.K_s: (1, 0),
        pygame.K_LEFT: (0, -1),
        pygame.K_a: (0, -1),
        pygame.K_RIGHT: (0, 1),
        pygame.K_d: (0, 1),
    }


def _handle_event(app: _App, key: int, text: str, moves) -> bool:
    if app.screen == "menu":
        return _handle_menu(app, key)
    if app.screen == "official":
        return _handle_official(app, key)
    if app.screen == "select":
        return _handle_select(app, key)
    if app.screen == "editor":
        return _handle_editor(app, key, text)
    return _handle_play(app, key, text, moves)


def _handle_editor(app: _App, key: int, text: str) -> bool:
    import pygame

    if app.editor is None:
        app.screen = "menu"
        return True
    if app.editor.handle_key(key, text, pygame.key.get_mods()) == "back":
        app.back_to_menu()
    return True


def _handle_menu(app: _App, key: int) -> bool:
    import pygame

    if key in (pygame.K_UP, pygame.K_w):
        app.menu_index = (app.menu_index - 1) % len(MENU_OPTIONS)
    elif key in (pygame.K_DOWN, pygame.K_s):
        app.menu_index = (app.menu_index + 1) % len(MENU_OPTIONS)
    elif key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
        if app.menu_index == 0:
            app.start_index(first_unfinished(app.official, app.progress))
        elif app.menu_index == 1:
            app.open_official()
        elif app.menu_index == 2:
            app.open_select("custom")
        elif app.menu_index == 3:
            app.open_editor()
        else:
            return False
    elif key == pygame.K_ESCAPE:
        return False
    return True


def _handle_official(app: _App, key: int) -> bool:
    import pygame

    options = ("tutorial", "chapter1", "chapter2", "chapter3", "chapter4", "chapter5", "chapter6")
    if key in (pygame.K_UP, pygame.K_w):
        app.official_index = (app.official_index - 1) % len(options)
    elif key in (pygame.K_DOWN, pygame.K_s):
        app.official_index = (app.official_index + 1) % len(options)
    elif key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
        app.open_select(options[app.official_index])
    elif key == pygame.K_ESCAPE:
        app.screen = "menu"
    return True


def _handle_select(app: _App, key: int) -> bool:
    import pygame

    entries = app.select_entries
    if not entries:
        if key == pygame.K_ESCAPE:
            if app.select_for_edit:
                app.open_editor()
            elif app.select_mode in ("tutorial", "chapter1", "chapter2", "chapter3", "chapter4", "chapter5", "chapter6"):
                app.screen = "official"
            else:
                app.screen = "menu"
        return True
    if key in (pygame.K_UP, pygame.K_w):
        app.select_index = (app.select_index - 1) % len(entries)
    elif key in (pygame.K_DOWN, pygame.K_s):
        app.select_index = (app.select_index + 1) % len(entries)
    elif key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
        if app.select_for_edit:
            app.edit_custom(app.select_index)
        else:
            app.start_index(app.select_index, entries)
    elif key == pygame.K_ESCAPE:
        if app.select_for_edit:
            app.open_editor()
        elif app.select_mode in ("tutorial", "chapter1", "chapter2", "chapter3", "chapter4", "chapter5", "chapter6"):
            app.screen = "official"
        else:
            app.screen = "menu"
    return True


def _handle_play(app: _App, key: int, text: str, moves) -> bool:
    import pygame

    game = app.game
    if game is None:
        app.screen = "menu"
        return True

    if key == pygame.K_ESCAPE:
        if app.play_return == "editor":
            app.open_editor()
        else:
            app.back_to_menu()
        return True
    if (
        game.won
        and app.play_return != "editor"
        and (
            key in (pygame.K_n, pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE)
            or (text or "").lower() == "n"
        )
    ):
        app.next_level()
        return True

    if key == pygame.K_g or (text or "").lower() == "g":
        app.show_grid = not app.show_grid
        return True

    direction = moves.get(key)
    if direction is not None and not game.won and not game.lost:
        dr, dc = direction
        app.facing = "up" if dr < 0 else "down" if dr > 0 else "left" if dc < 0 else "right"
    if key == pygame.K_r or (text or "").lower() == "r":
        app.facing = "down"

    _handle_key(game, key, text, moves)
    if game.won:
        app.mark_win()
    return True


def _move_game(app: _App, dr: int, dc: int) -> None:
    if app.game is None:
        return
    app.facing = "up" if dr < 0 else "down" if dr > 0 else "left" if dc < 0 else "right"
    if app.game.move(dr, dc).won:
        app.mark_win()


def _handle_key(game: Game, key: int, text: str, moves: dict[int, tuple[int, int]]) -> bool:
    """处理一次游戏内按键；返回 False 表示退出游戏。"""
    import pygame

    text = (text or "").lower()
    if key == pygame.K_ESCAPE:
        return False
    if key == pygame.K_r or text == "r":
        game.reset()
        return True
    if key == pygame.K_z or text == "z":
        game.undo()
        return True
    if key == pygame.K_SPACE:
        game.wait()
        return True
    if key in moves and not game.won and not game.lost:
        dr, dc = moves[key]
        game.move(dr, dc)
    return True


def _font(size: int):
    import pygame

    path = pygame.font.match_font(
        "microsoftyahei,msyh,simhei,simsun,notosanscjksc,wenquanyimicrohei"
    )
    if path:
        return pygame.font.Font(path, size)
    return pygame.font.Font(None, size)


def _draw(screen, app: _App, chrome) -> None:
    import pygame

    if app.screen == "menu":
        _draw_menu(screen, app, chrome)
    elif app.screen == "official":
        _draw_official(screen, app, chrome)
    elif app.screen == "select":
        _draw_select(screen, app, chrome)
    elif app.screen == "editor" and app.editor is not None:
        app.editor.draw(screen, chrome)
    else:
        _draw_play(screen, app, chrome)

    if pygame.display.get_driver() != "dummy" and not pygame.key.get_focused():
        hint = chrome["rule"].render("点击窗口后使用键盘", True, (255, 210, 120))
        screen.blit(hint, hint.get_rect(center=(WIDTH // 2, HEIGHT - 22)))


def _draw_menu(screen, app: _App, chrome) -> None:
    import pygame

    screen.fill(BG)
    logo = chrome["logo"].render("RuleBox", True, TITLE)
    screen.blit(logo, logo.get_rect(center=(WIDTH // 2, 150)))
    sub = chrome["title"].render("推得动箱子，也推得动规则", True, HINT)
    screen.blit(sub, sub.get_rect(center=(WIDTH // 2, 215)))

    for index, option in enumerate(MENU_OPTIONS):
        color = TITLE if index == app.menu_index else HINT
        label = chrome["menu"].render(option, True, color)
        rect = label.get_rect(center=(WIDTH // 2, 310 + index * 52))
        if index == app.menu_index:
            pygame.draw.rect(screen, SELECT_BG, rect.inflate(150, 18), border_radius=10)
        screen.blit(label, rect)

    done = len([entry for entry in app.official if app.progress.is_completed(entry.key)])
    status = chrome["hint"].render(
        f"官方关卡 {done} / {len(app.official)} · 自制关卡 {len(app.custom)}", True, HINT
    )
    screen.blit(status, status.get_rect(center=(WIDTH // 2, 575)))
    tip = chrome["hint"].render("↑↓ 选择 · Enter 确认 · Esc 退出", True, HINT)
    screen.blit(tip, tip.get_rect(center=(WIDTH // 2, 630)))


def _draw_official(screen, app: _App, chrome) -> None:
    import pygame

    screen.fill(BG)
    title = chrome["title"].render("官方关卡", True, TITLE)
    screen.blit(title, title.get_rect(center=(WIDTH // 2, 100)))

    tutorials = [entry for entry in app.official if entry.category == "tutorial"]
    chapter1 = [entry for entry in app.official if entry.chapter == 1]
    chapter2 = [entry for entry in app.official if entry.chapter == 2]
    chapter3 = [entry for entry in app.official if entry.chapter == 3]
    chapter4 = [entry for entry in app.official if entry.chapter == 4]
    chapter5 = [entry for entry in app.official if entry.chapter == 5]
    chapter6 = [entry for entry in app.official if entry.chapter == 6]
    options = [
        (f"教程（{len(tutorials)} 关）", "tutorial"),
        (f"第一章（{len(chapter1)} 关）", "chapter1"),
        (f"第二章（{len(chapter2)} 关）", "chapter2"),
        (f"第三章（{len(chapter3)} 关）", "chapter3"),
        (f"第四章（{len(chapter4)} 关）", "chapter4"),
        (f"第五章（{len(chapter5)} 关）", "chapter5"),
        (f"第六章（{len(chapter6)} 关）", "chapter6"),
    ]
    for index, (label, _mode) in enumerate(options):
        color = TITLE if index == app.official_index else HINT
        text = chrome["menu"].render(label, True, color)
        rect = text.get_rect(center=(WIDTH // 2, 250 + index * 48))
        if index == app.official_index:
            pygame.draw.rect(screen, SELECT_BG, rect.inflate(220, 16), border_radius=10)
        screen.blit(text, rect)

    tip = chrome["hint"].render("↑↓ 选择 · Enter 进入 · Esc 返回", True, HINT)
    screen.blit(tip, tip.get_rect(center=(WIDTH // 2, 620)))


def _draw_select(screen, app: _App, chrome) -> None:
    import pygame

    screen.fill(BG)
    if app.select_for_edit:
        heading = "选择要编辑的自制关卡"
    elif app.select_mode == "tutorial":
        heading = "教程"
    elif app.select_mode == "chapter1":
        heading = "第一章"
    elif app.select_mode == "chapter2":
        heading = "第二章"
    elif app.select_mode == "chapter3":
        heading = "第三章"
    elif app.select_mode == "chapter4":
        heading = "第四章"
    elif app.select_mode == "chapter5":
        heading = "第五章"
    elif app.select_mode == "chapter6":
        heading = "第六章"
    elif app.select_mode == "custom":
        heading = "自制关卡"
    else:
        heading = "官方关卡"
    title = chrome["title"].render(heading, True, TITLE)
    screen.blit(title, title.get_rect(center=(WIDTH // 2, 100)))

    entries = app.select_entries
    if not entries:
        if app.select_mode == "tutorial":
            message = "教程还没有关卡"
        elif app.select_mode == "chapter1":
            message = "第一章还没有关卡"
        elif app.select_mode == "chapter2":
            message = "第二章还没有关卡"
        elif app.select_mode == "chapter3":
            message = "第三章还没有关卡"
        elif app.select_mode == "chapter4":
            message = "第四章还没有关卡"
        elif app.select_mode == "chapter5":
            message = "第五章还没有关卡"
        elif app.select_mode == "chapter6":
            message = "第六章还没有关卡"
        elif app.select_mode == "custom":
            message = "还没有自制关卡，去关卡编辑器做一个"
        else:
            message = "content/levels 下还没有官方关卡"
        empty = chrome["rule"].render(message, True, HINT)
        screen.blit(empty, empty.get_rect(center=(WIDTH // 2, 300)))
    else:
        max_rows = 10
        start = max(0, min(app.select_index - 3, len(entries) - max_rows))
        start = max(0, start)
        for offset, entry in enumerate(entries[start : start + max_rows]):
            index = start + offset
            completed = app.progress.is_completed(entry.key)
            color = TITLE if index == app.select_index else (RULE_TEXT if completed else HINT)
            label = chrome["menu"].render(entry.display_name, True, color)
            rect = label.get_rect(center=(WIDTH // 2, 180 + offset * 46))
            if index == app.select_index:
                pygame.draw.rect(screen, SELECT_BG, rect.inflate(260, 14), border_radius=10)
            screen.blit(label, rect)

    action = "Enter 编辑 · Esc 返回" if app.select_for_edit else "↑↓ 选择 · Enter 开始 · Esc 返回"
    tip = chrome["hint"].render(action, True, HINT)
    screen.blit(tip, tip.get_rect(center=(WIDTH // 2, 650)))


def _draw_liquid(screen, world, entity, x: int, y: int, cell: int, row: int, col: int, floor, frame: int) -> bool:
    """水/岩浆铺满整格：纯色底 + 不规则的点；部分点闪一下，模拟光反射。"""
    import pygame

    base, dot_color = LIQUID_STYLE[entity.id]
    pygame.draw.rect(screen, base, (x, y, cell, cell))

    top, right, bottom, left = liquid_open_sides(world, row, col, entity.id)
    gap = max(2, cell // 16)
    border = max(1, cell // 24)
    inset_left = gap + border if left else 0
    inset_right = gap + border if right else 0
    inset_top = gap + border if top else 0
    inset_bottom = gap + border if bottom else 0
    inner = pygame.Rect(
        x + inset_left,
        y + inset_top,
        cell - inset_left - inset_right,
        cell - inset_top - inset_bottom,
    )

    size = max(2, cell // 12)
    shift = max(2, cell // 14)
    dim = _blend(dot_color, base, 0.55)
    pad = size + shift + 2
    if inner.width > pad * 2 and inner.height > pad * 2:
        for dx, dy, twinkle in liquid_dots(row, col, inner.width, inner.height, pad):
            px = inner.x + dx
            py = inner.y + dy
            if twinkle and frame % 2 == 1:
                # 右上角冒出一个同样的点，原点变暗；下一帧消失、原点恢复。
                pygame.draw.rect(screen, dot_color, (px + shift, py - shift, size, size))
                pygame.draw.rect(screen, dim, (px, py, size, size))
            else:
                pygame.draw.rect(screen, dot_color, (px, py, size, size))

    if top:
        pygame.draw.rect(screen, floor, (x, y, cell, gap))
        pygame.draw.rect(screen, LIQUID_BORDER, (x, y + gap, cell, border))
    if bottom:
        pygame.draw.rect(screen, floor, (x, y + cell - gap, cell, gap))
        pygame.draw.rect(screen, LIQUID_BORDER, (x, y + cell - gap - border, cell, border))
    if left:
        pygame.draw.rect(screen, floor, (x, y, gap, cell))
        pygame.draw.rect(screen, LIQUID_BORDER, (x + gap, y, border, cell))
    if right:
        pygame.draw.rect(screen, floor, (x + cell - gap, y, gap, cell))
        pygame.draw.rect(screen, LIQUID_BORDER, (x + cell - gap - border, y, border, cell))
    return True


def _draw_play(screen, app: _App, chrome) -> None:
    import pygame

    game = app.game
    if game is None or app.layout is None or app.fonts is None:
        return
    world = game.world
    ox, oy, cell = app.layout
    fonts = {**chrome, **app.fonts}
    screen.fill(BG)
    ticks = pygame.time.get_ticks()
    active_words = active_word_positions(world)
    blocked_words = blocked_transform_word_positions(world)

    screen.blit(fonts["title"].render(_display_title(world.name), True, TITLE), (MARGIN, 24))
    moves_text = fonts["hint"].render(f"步数 {game.moves}", True, HINT)
    screen.blit(moves_text, (WIDTH - MARGIN - moves_text.get_width(), 34))

    for row in range(world.height):
        for col in range(world.width):
            x, y = ox + col * cell, oy + row * cell
            pygame.draw.rect(screen, floor_color(row, col, app.show_grid), (x, y, cell, cell))
            if app.show_grid:
                pygame.draw.rect(screen, GRID_LINE, (x, y, cell, cell), 1)

            for entity in world.entities_at(row, col):
                frame = animation_frame(entity.id, ticks)
                if entity.kind == "object" and entity.id in LIQUIDS:
                    floor = floor_color(row, col, app.show_grid)
                    _draw_liquid(screen, world, entity, x, y, cell, row, col, floor, frame)
                    continue
                rect = entity_rect(x, y, cell, entity)
                if draw_object(screen, entity, rect, frame, app.facing):
                    continue
                color = entity.color
                if entity.is_word and (row, col) not in active_words:
                    color = _dim_color(color)
                radius = max(4, cell // 8)
                pygame.draw.rect(screen, color, rect, border_radius=radius)
                pygame.draw.rect(screen, (18, 18, 24), rect, 1, border_radius=radius)

                if entity.id == "wall":
                    inner = rect.inflate(-max(6, cell // 5), -max(6, cell // 5))
                    pygame.draw.rect(
                        screen, (68, 72, 90), inner, 2, border_radius=max(2, radius - 2)
                    )
                else:
                    font = fonts["word"] if entity.is_word else fonts["object"]
                    label = font.render(entity.text, True, _text_color(color))
                    screen.blit(label, label.get_rect(center=rect.center))
                    if entity.is_word and (row, col) in blocked_words:
                        _draw_cross(screen, rect)

    rules = effective_rules(parse_rules(world))
    panel_y = oy + world.height * cell + 18
    screen.blit(fonts["hint"].render("规则", True, HINT), (ox, panel_y))
    panel_y += 24
    if not rules:
        screen.blit(fonts["rule"].render("（没有生效的规则）", True, RULE_TEXT), (ox, panel_y))
    else:
        visible = rules[:6]
        if len(visible) <= 3:
            columns = [(ox, visible)]
        else:
            split = (len(visible) + 1) // 2
            columns = [(ox, visible[:split]), (ox + 280, visible[split:])]
        for x, column in columns:
            line_y = panel_y
            for rule in column:
                screen.blit(
                    fonts["rule"].render("· " + rule.display(), True, RULE_TEXT),
                    (x, line_y),
                )
                line_y += 18
        if len(rules) > 6:
            screen.blit(fonts["hint"].render("…", True, HINT), (ox, panel_y + 54))

    hint = "方向键 / WASD 移动 · 空格等待 · Z 撤销 · R 重开 · G 网格 · Esc 菜单"
    screen.blit(fonts["hint"].render(hint, True, HINT), (MARGIN, HEIGHT - 34))

    if game.won or game.lost:
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((10, 10, 16, 170))
        screen.blit(overlay, (0, 0))

    if game.won:
        big = fonts["title"].render("过关！", True, WIN)
        screen.blit(big, big.get_rect(center=(WIDTH // 2, 300)))
        if app.play_return == "editor":
            tail = "试玩结束 · Esc 回编辑器"
        else:
            last = app.level_index is not None and app.level_index >= len(app.play_entries) - 1
            tail = "这是最后一关 · Esc 选关" if last else "Enter / N 下一关 · R 重来 · Esc 菜单"
        sub = fonts["rule"].render(f"用了 {game.moves} 步 · {tail}", True, (232, 232, 240))
        screen.blit(sub, sub.get_rect(center=(WIDTH // 2, 345)))
    elif game.lost:
        big = fonts["title"].render("失败", True, LOSE)
        screen.blit(big, big.get_rect(center=(WIDTH // 2, 300)))
        back = "Esc 回编辑器" if app.play_return == "editor" else "Esc 菜单"
        sub = fonts["rule"].render(f"R 重开 · {back}", True, (232, 232, 240))
        screen.blit(sub, sub.get_rect(center=(WIDTH // 2, 345)))


def _text_color(bg: tuple[int, int, int]) -> tuple[int, int, int]:
    r, g, b = bg
    luminance = 0.299 * r + 0.587 * g + 0.114 * b
    return TEXT_DARK if luminance > 140 else TEXT_LIGHT


def _dim_color(color: tuple[int, int, int], factor: float = 0.48) -> tuple[int, int, int]:
    return tuple(max(0, int(channel * factor)) for channel in color)


def _draw_cross(screen, rect, color=(238, 82, 82)) -> None:
    import pygame

    inset = max(4, rect.width // 5)
    pygame.draw.line(
        screen,
        color,
        (rect.left + inset, rect.top + inset),
        (rect.right - inset, rect.bottom - inset),
        3,
    )
    pygame.draw.line(
        screen,
        color,
        (rect.right - inset, rect.top + inset),
        (rect.left + inset, rect.bottom - inset),
        3,
    )


def _display_title(text: str) -> str:
    return re.sub(r"^\s*\d+\s+", "", text).strip() or text


def _focus_window(pygame) -> None:
    """Windows 下尽量把游戏窗口提到前台，避免键盘事件都进终端。"""
    try:
        import ctypes

        hwnd = pygame.display.get_wm_info().get("window")
        if not hwnd:
            return
        user32 = ctypes.windll.user32
        user32.ShowWindow(hwnd, 5)
        user32.SetForegroundWindow(hwnd)
    except Exception:
        pass

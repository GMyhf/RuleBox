"""属性查询：谁是「你」、谁可推、谁挡路，以及传送与开关/水/热的接触结算。

处理 YOU / PUSH / STOP / WIN / FLOAT / HOT / MELT / OPEN / SHUT / TELE。
"""

from __future__ import annotations

from .entities import Entity, make_object
from .world import World


def has_prop(entity: Entity | None, props: dict[str, set[str]], prop: str) -> bool:
    """物件是否拥有某个属性；词块统一读取「词」名词的属性。"""
    if entity is None:
        return False
    if entity.kind == "word":
        return prop in props.get("word", ())
    return entity.kind == "object" and prop in props.get(entity.id, ())


def is_floating(entity: Entity | None, props: dict[str, set[str]]) -> bool:
    return has_prop(entity, props, "FLOAT")


def same_layer(
    first: Entity | None, second: Entity | None, props: dict[str, set[str]]
) -> bool:
    """浮物件与普通物件分处两层；词块也按「词」属性进入对应层。"""
    return is_floating(first, props) == is_floating(second, props)


def you_positions(world: World, props: dict[str, set[str]]) -> list[tuple[int, int]]:
    found: list[tuple[int, int]] = []
    for row in range(world.height):
        for col in range(world.width):
            entities = world.entities_at(row, col)
            if any(has_prop(entity, props, "YOU") for entity in entities):
                found.append((row, col))
    return found


def apply_transforms(world: World, transforms: dict[str, str]) -> None:
    """按回合开始时的物件身份统一变形一次，词块不参与。"""
    pending = [
        (row, col, entity, transforms[entity.id])
        for row, col, entity in world.find(
            lambda entity: entity.kind == "object" and entity.id in transforms
        )
    ]
    for row, col, entity, target_id in pending:
        if target_id != entity.id:
            world.replace(row, col, entity, make_object(target_id))


def is_hazard(entity: Entity, props: dict[str, set[str]]) -> bool:
    """带 HOT 的物件本身不挡路，同格来客交给接触结算。水不再有内建行为。"""
    return has_prop(entity, props, "HOT")


def is_obstacle(
    entity: Entity,
    props: dict[str, set[str]],
    *,
    opener: bool = False,
    ruled: set[str] | None = None,
    mover: Entity | None = None,
) -> bool:
    """对正在进入该格的移动方来说，这个实体是否算「占用」。

    沉/热/传送门不占地；没有规则限定的物件只是背景，不占位。
    带 SINK 的移动方可以进入 DEFEAT 物件所在格，随后由接触结算互相抵消。
    SHUT 只对带 OPEN 的移动方让路。
    """
    if entity.kind == "object" and ruled is not None and entity.id not in ruled:
        return False
    # 败物件不占地：可以走进去/被推进去，是否死亡交给接触结算。
    if has_prop(entity, props, "DEFEAT"):
        return False
    if (
        is_hazard(entity, props)
        or has_prop(entity, props, "SINK")
        or has_prop(entity, props, "TELE")
    ):
        return False
    return not (opener and has_prop(entity, props, "SHUT"))


def apply_teleports(
    world: World, props: dict[str, set[str]], moved: list[Entity]
) -> None:
    """同层恰好两个 TELE 格时，把这一步「走进」其中一个格子的物件换到另一个格子。

    传送也遵守浮层：普通物件不会触发浮传送门，反之亦然。
    按移动后的实际位置判定，所以只结算一次：到目的地不再连锁；
    原地不动的住户、词块和 TELE 自身都不传。
    """
    for entity in moved:
        if entity.is_word or has_prop(entity, props, "TELE"):
            continue
        sites: list[tuple[int, int]] = []
        for row, col, portal in world.find(
            lambda candidate: has_prop(candidate, props, "TELE")
            and same_layer(candidate, entity, props)
        ):
            if (row, col) not in sites:
                sites.append((row, col))
        if len(sites) != 2:
            continue
        for index, site in enumerate(sites):
            if not any(other is entity for other in world.entities_at(*site)):
                continue
            dest = sites[1 - index]
            world.set_last_pos(entity, site[0], site[1])
            world.remove(site[0], site[1], entity)
            world.add(dest[0], dest[1], entity)
            break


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


def spawn_destroyed(
    world: World,
    destroyed: list[tuple[int, int, Entity]],
    spawns: dict[str, list[str]],
    props: dict[str, set[str]] | None = None,
) -> None:
    """「A 有 B 和 C」：A 被接触消灭后，在死亡格按顺序生成所有目标。

    WEAK 被停/你撞掉时，如果记录了移动前的位置，就回到原格生成，
    避免和仍然留在死亡格的停物件重叠。
    """
    for row, col, entity in destroyed:
        targets = spawns.get("word" if entity.is_word else entity.id, ())
        if not targets:
            continue
        spawn_row, spawn_col = row, col
        if props is not None and (
            has_prop(entity, props, "WEAK")
            or any(
                has_prop(other, props, "DEFEAT")
                for other in world.entities_at(row, col)
            )
        ):
            last = world.get_last_pos(entity)
            if last is not None:
                spawn_row, spawn_col = last
        for target in targets:
            world.add(spawn_row, spawn_col, make_object(target))


def _cancel_victims(world: World, props: dict[str, set[str]]) -> list[tuple[int, int, Entity]]:
    """沉只和非浮物件/词块反应；所有带浮的实体都免疫。"""
    victims: list[tuple[int, int, Entity]] = []
    for row, col in _cells(world):
        cell = world.entities_at(row, col)
        if len(cell) < 2:
            continue
        sinkers = [
            entity
            for entity in cell
            if has_prop(entity, props, "SINK") and not is_floating(entity, props)
        ]
        if not sinkers:
            continue
        nonfloat = [entity for entity in cell if not is_floating(entity, props)]
        if len(nonfloat) < 2 and not any(entity not in sinkers for entity in nonfloat):
            continue
        victims.extend((row, col, entity) for entity in nonfloat)
    return victims


def _defeat_victims(world: World, props: dict[str, set[str]]) -> list[tuple[int, int, Entity]]:
    """「你」与同层 DEFEAT 物件同格时消失；多个「你」要分别判定。"""
    victims: list[tuple[int, int, Entity]] = []
    for row, col in _cells(world):
        cell = world.entities_at(row, col)
        for you in cell:
            if not has_prop(you, props, "YOU"):
                continue
            if any(
                other is not you
                and has_prop(other, props, "DEFEAT")
                and same_layer(you, other, props)
                for other in cell
            ):
                victims.append((row, col, you))
    return victims


def _shut_victims(world: World, props: dict[str, set[str]]) -> list[tuple[int, int, Entity]]:
    """同层同格每次只让一对 OPEN/SHUT 抵消；不同层互不影响。"""
    victims: list[tuple[int, int, Entity]] = []
    seen: set[int] = set()
    for row, col in _cells(world):
        cell = world.entities_at(row, col)
        for floating in (False, True):
            layer = [entity for entity in cell if is_floating(entity, props) == floating]
            opens = [entity for entity in layer if has_prop(entity, props, "OPEN")]
            shuts = [entity for entity in layer if has_prop(entity, props, "SHUT")]
            if not opens or not shuts:
                continue
            open_entity = next(
                (
                    candidate
                    for candidate in reversed(opens)
                    if any(other is not candidate for other in shuts)
                ),
                None,
            )
            if open_entity is None:
                continue
            shut_entity = next(
                other for other in reversed(shuts) if other is not open_entity
            )
            for entity in (open_entity, shut_entity):
                if id(entity) not in seen:
                    seen.add(id(entity))
                    victims.append((row, col, entity))
    return victims


def _melt_victims(world: World, props: dict[str, set[str]]) -> list[tuple[int, int, Entity]]:
    """同层 HOT 与 MELT 接触时融化；不同层互不影响。"""
    victims: list[tuple[int, int, Entity]] = []
    for row, col in _cells(world):
        cell = world.entities_at(row, col)
        for hot in cell:
            if not has_prop(hot, props, "HOT"):
                continue
            victims += [
                (row, col, entity)
                for entity in cell
                if same_layer(hot, entity, props)
                and has_prop(entity, props, "MELT")
                and not has_prop(entity, props, "HOT")
            ]
    return victims


def _weak_victims(world: World, props: dict[str, set[str]]) -> list[tuple[int, int, Entity]]:
    """WEAK 碰到同层任何不可推的东西就消失；可推物件不算接触。"""
    victims: list[tuple[int, int, Entity]] = []
    seen: set[int] = set()
    for row, col in _cells(world):
        cell = world.entities_at(row, col)
        for weak in cell:
            if not has_prop(weak, props, "WEAK"):
                continue
            if not any(
                other is not weak
                and same_layer(weak, other, props)
                and not _is_pushable(other, props)
                for other in cell
            ):
                continue
            if id(weak) not in seen:
                seen.add(id(weak))
                victims.append((row, col, weak))
    return victims


def _is_pushable(entity: Entity, props: dict[str, set[str]]) -> bool:
    return entity.is_word or has_prop(entity, props, "PUSH")


def _cells(world: World) -> list[tuple[int, int]]:
    return [(row, col) for row in range(world.height) for col in range(world.width)]

"""多个「你」的移动顺序与实体身份。"""

import pytest

from rulebox.core.entities import make_object, make_word
from rulebox.core.level import Level
from rulebox.core.movement import try_move
from rulebox.core.world import World


def make_world(objects, stacks=None, width=8, height=6) -> World:
    cells: list[list] = [[None] * width for _ in range(height)]
    for col, text in enumerate(("人", "是", "你")):
        cells[0][col] = make_word(text)
    for row, col, object_id in objects:
        cells[row][col] = make_object(object_id)
    return World(Level("multi-you", width, height, cells, stacks or {}))


def baba_cells(world: World) -> list[tuple[int, int]]:
    return sorted((row, col) for row, col, _ in world.find(lambda e: e.id == "baba"))


@pytest.mark.parametrize(
    ("objects", "direction", "expected"),
    [
        ([(3, 3, "baba"), (3, 4, "baba")], (0, 1), [(3, 4), (3, 5)]),
        ([(3, 3, "baba"), (3, 4, "baba")], (0, -1), [(3, 2), (3, 3)]),
        ([(2, 3, "baba"), (3, 3, "baba")], (1, 0), [(3, 3), (4, 3)]),
        ([(2, 3, "baba"), (3, 3, "baba")], (-1, 0), [(1, 3), (2, 3)]),
    ],
)
def test_adjacent_yous_move_together_in_every_direction(objects, direction, expected):
    """并排的「你」四个方向都应一起走，不能只有向左/向上时才都能动。"""
    world = make_world(objects)
    assert try_move(world, *direction).moved
    assert baba_cells(world) == expected


def test_equal_entities_keep_their_own_identity():
    """两个同种物件叠在一格时，移走其中一个不能删掉另一个、也不能复制自己。"""
    world = make_world([(3, 2, "baba")], stacks={(3, 2): [make_object("baba")]})
    bottom, top = world.entities_at(3, 2)
    assert bottom is not top

    assert try_move(world, 0, 1).moved
    assert try_move(world, 0, 1).moved

    found = world.find(lambda e: e.id == "baba")
    assert len(found) == 2
    assert len({id(entity) for _, _, entity in found}) == 2
    assert {id(bottom), id(top)} == {id(entity) for _, _, entity in found}


def test_remove_uses_identity_not_value():
    world = make_world([(3, 2, "box")], stacks={(3, 2): [make_object("box")]})
    first, second = world.entities_at(3, 2)
    world.remove(3, 2, second)
    assert world.entities_at(3, 2)[0] is first

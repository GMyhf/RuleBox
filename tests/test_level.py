from pathlib import Path

import pytest

from rulebox.core.level import LevelFormatError, load_level, parse_level
from rulebox.core.movement import try_wait
from rulebox.core.world import World

LEVEL = Path(__file__).resolve().parents[1] / "content" / "levels" / "01-first-step.txt"
LEVEL3 = Path(__file__).resolve().parents[1] / "content" / "levels" / "03-blocked-road.txt"


def test_load_first_level():
    level = load_level(LEVEL)
    assert (level.width, level.height) == (11, 7)
    assert level.entity_at(2, 3).id == "baba"
    assert level.entity_at(5, 9).id == "flag"
    assert level.entity_at(0, 0).id == "wall"
    assert level.entity_at(1, 1) is None


def test_word_entity():
    level = load_level(LEVEL)
    person = level.entity_at(3, 7)
    assert person is not None
    assert person.is_word and person.text == "人"
    assert level.entity_at(3, 8).text == "是"
    assert level.entity_at(3, 9).text == "你"


def test_same_object_symbol_creates_distinct_entities():
    text = (
        "name multi dog\n"
        "size 10 8\n"
        "legend\n"
        "  . empty\n"
        "  @ baba\n"
        "  d dog\n"
        "  1 word 人\n"
        "  2 word 是\n"
        "  3 word 你\n"
        "  4 word 狗\n"
        "  5 word 是\n"
        "  6 word 移\n"
        "grid\n"
        "  ..........\n"
        "  ..........\n"
        "  ...123....\n"
        "  ...426....\n"
        "  ..........\n"
        "  .d........\n"
        "  .d........\n"
        "  ......@...\n"
    )
    level = parse_level(text)
    first = level.entity_at(5, 1)
    second = level.entity_at(6, 1)
    assert first is not None and second is not None
    assert first is not second

    world = World(level)
    result = try_wait(world)

    assert result.moved and not result.lost
    assert world.get(5, 2).id == "dog"
    assert world.get(6, 2).id == "dog"


def test_unknown_symbol():
    text = (
        "name bad\n"
        "size 3 3\n"
        "legend\n"
        "  # wall\n"
        "  . empty\n"
        "grid\n"
        "  ###\n"
        "  #?#\n"
        "  ###\n"
    )
    with pytest.raises(LevelFormatError) as exc:
        parse_level(text, source="bad.txt")
    assert "bad.txt" in str(exc.value)
    assert "?" in str(exc.value)


def test_wrong_width():
    text = (
        "name bad\n"
        "size 3 3\n"
        "legend\n"
        "  # wall\n"
        "  . empty\n"
        "grid\n"
        "  ##\n"
        "  ###\n"
        "  ###\n"
    )
    with pytest.raises(LevelFormatError):
        parse_level(text)


def test_missing_size():
    text = "name bad\nlegend\n  # wall\ngrid\n  #\n"
    with pytest.raises(LevelFormatError):
        parse_level(text)


def test_blocked_road_level_layout():
    level = load_level(LEVEL3)
    assert (level.width, level.height) == (11, 8)
    assert level.entity_at(4, 2).id == "baba"
    assert level.entity_at(4, 5) is None
    assert level.entity_at(5, 5).id == "box"
    assert level.entity_at(6, 9).id == "flag"


def test_stack_section_parses():
    text = (
        "name stacked\n"
        "size 3 3\n"
        "legend\n"
        "  # wall\n"
        "  . empty\n"
        "  @ baba\n"
        "  4 word 墙\n"
        "grid\n"
        "  ###\n"
        "  #@#\n"
        "  ###\n"
        "stack\n"
        "  2 2 4\n"
    )
    level = parse_level(text)

    assert len(level.stacks[(1, 1)]) == 1
    assert level.stacks[(1, 1)][0].text == "墙"

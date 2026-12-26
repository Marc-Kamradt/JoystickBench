import numpy as np
import pytest

from arena_distill.arena import CRATE, FLOOR, GEM, PULSE, SEATS, START, WAIT, WALL, Arena, boards
from arena_distill.league import evaluate
from arena_distill.policy import Policy


def arena():
    g = Arena(np.array([1]), np.array([0]))
    g.tiles[0].reshape(11, 11)[1:10, 1:10] = FLOOR
    return g


def test_fair_seats_and_batch_independent_layouts():
    a = Arena(np.full(5, 21), np.arange(5))
    for i in range(5):
        assert set(a.pos[:, i]) == set(START)
        np.testing.assert_array_equal(a.tiles[i], boards(np.array([21]))[0])
    assert not np.array_equal(a.tiles[0], boards(np.array([22]))[0])


def test_simultaneous_collision_holds_both():
    g = arena()
    g.pos[0, :2] = [57, 59]
    t = g.observe()
    g.step(t, np.array([[1, 3, WAIT, WAIT, WAIT]]))
    assert list(g.pos[0, :2]) == [57, 59]
    with pytest.raises(ValueError, match="Stale"):
        g.step(t, np.full((1, 5), WAIT))


def test_fuse_destroy_and_collect():
    g = arena()
    g.tiles[0, 25] = CRATE
    g.tiles[0, 35] = GEM

    def step(action):
        return g.step(g.observe(), np.array([[action, WAIT, WAIT, WAIT, WAIT]]))

    step(PULSE)
    assert g.fuse[0, 0] == 3
    assert step(2)[0, 0] == 0.02
    assert g.tiles[0, 35] == FLOOR
    step(1)
    assert g.tiles[0, 25] == CRATE
    assert step(WAIT)[0, 0] == 0.02
    assert g.tiles[0, 25] == FLOOR and g.alive[0, 0]


def test_crates_and_walls_block_pulses():
    g = arena()
    g.tiles[0, 25] = CRATE
    g.tiles[0, 35] = WALL
    rays = g.rays(g.pos)[0, 0]
    assert 25 in rays and not set(rays) & {26, 35, 46}


def test_last_two_hit_simultaneously_draw():
    g = arena()
    g.alive[0, 2:] = False
    g.pos[0, :2] = [35, 37]
    g.charges[0, 0] = 36
    g.fuse[0, 0] = 1
    for cell in (24, 46, 26, 48, 38, 34):
        g.tiles[0, cell] = WALL
    t = g.observe()
    g.step(t, np.full((1, 5), WAIT))
    assert g.done.all() and g.outcome()[0] == -1


def test_illegal_move_and_unfinished_result():
    g = arena()
    g.tiles[0, 25] = WALL
    with pytest.raises(ValueError, match="Illegal"):
        g.step(g.observe(), np.array([[1, WAIT, WAIT, WAIT, WAIT]]))
    with pytest.raises(ValueError, match="Unfinished"):
        g.outcome()


def test_match_accounting_and_determinism():
    team = [Policy.new(i) for i in range(SEATS)]
    result = evaluate(team, 43, 675)
    assert result == evaluate(team, 43, 675)
    assert result["games"] == sum(result["wins"]) + result["draws"] == 215
    assert [sum(row) for row in result["wins_by_start"]] == result["wins"]
    assert np.asarray(result["by_layout"]).shape == (43, 5)

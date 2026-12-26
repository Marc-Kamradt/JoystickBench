import numpy as np
import pytest

from arena_distill.live import Controller
from arena_distill.options import path_menu
from arena_distill.policy import Adam, Batch, Policy, features, likelihood_gradient
from arena_distill.scenarios import practice
from arena_distill.schema import Intent, Option, menus_doc, parse_cases


def test_practice_is_unique_and_round_trips():
    bank = practice(250, 123)
    assert bank == practice(250, 123) == parse_cases(menus_doc(bank))
    assert bank != practice(250, 124)
    with pytest.raises(ValueError):
        parse_cases(menus_doc((bank[0], bank[0][::-1])))


@pytest.mark.parametrize(
    "row",
    [
        ["exploit", 0, 1, 1],
        ["clear", False, 1, 2],
        ["clear", 4, 9, 10],
        ["chase", 4, 1, -1],
        ["cover", 3, 1, 101],
        ["attack", 1.5, 2, 9],
        "invalid",
    ],
)
def test_bad_option(row):
    with pytest.raises(ValueError):
        Option.parse(row)


def test_same_features_in_both_paths():
    opt = Option(Intent.CLEAR, 3, 2, 45)
    a = Batch.from_menus(((opt,),))
    b = features(*(np.array([[v]]) for v in [4, 3, 2, 45]))
    np.testing.assert_array_equal(a.x[:, :1], b)
    assert path_menu([dict(reason="clear", free=3, distance=2, risk=0.45)]) == (opt,)


def test_padding_and_permutation_equivariance():
    p = Policy.new(147)
    menu = practice(1, 334)[0]
    batch = Batch.from_menus((menu, menu[::-1]))
    prob, _ = p.predict(batch)
    assert not prob[~batch.legal].any()
    np.testing.assert_allclose(prob[0, : len(menu)], prob[1, : len(menu)][::-1])
    np.testing.assert_allclose(prob.sum(axis=1), [1, 1])
    assert p.choose((menu[0],)) == 0
    batch.legal[0] = False
    with pytest.raises(ValueError):
        p.predict(batch)


@pytest.mark.parametrize("weighted", [True, False])
def test_backprop_matches_central_difference(weighted):
    p = Policy.new(13)
    batch = Batch.from_menus(practice(5, 913))
    y = np.array([0, 1, 1, 0, 1])
    adv = np.array([-0.7, -0.1, 0.2, 0.0, 1.0]) if weighted else None

    def loss():
        nll = -np.log(p.predict(batch)[0][np.arange(5), y])
        return (nll if adv is None else nll * adv).mean()

    gradients = likelihood_gradient(p, batch, y, adv)
    for param, grad in zip(p.params, gradients, strict=True):
        for i in np.linspace(0, param.size - 1, 12, dtype=int):
            old = param.flat[i]
            param.flat[i] = old + 1e-6
            plus = loss()
            param.flat[i] = old - 1e-6
            minus = loss()
            param.flat[i] = old
            assert grad.flat[i] == pytest.approx((plus - minus) / 2e-6, abs=1e-7)


def test_weight_serialization_and_invalid_training():
    policy = Policy.new(12)
    restored = Policy.restore(policy.export())
    for original, copy in zip(policy.params, restored.params, strict=True):
        np.testing.assert_array_equal(original, copy)
    data = policy.export()
    data["weights"][0][0][0] = float("nan")
    with pytest.raises(ValueError):
        Policy.restore(data)
    with pytest.raises(FloatingPointError):
        Adam(restored, 0.01).step((np.array([np.inf]), *restored.params[1:]))
    with pytest.raises(ValueError):
        likelihood_gradient(policy, Batch.from_menus(practice(1, 12)), np.array([5]))


def test_live_rotation_and_stale_observation():
    team = [Policy.new(i) for i in range(5)]
    menus = practice(5, 321)
    seen = set()
    for rotation in range(5):
        ctl = Controller(team, rotation=rotation)
        d = ctl.choose(45, menus)
        seen.update(enumerate(d.order))
        for slot, agent in enumerate(d.order):
            assert d.indices[slot] == team[agent].choose(menus[slot])
        with pytest.raises(ValueError, match="fresh frame"):
            ctl.choose(45, menus)
    assert len(seen) == 25
    a, b = (Controller(team, seed=12, temperature=0.5) for _ in range(2))
    for k in range(50):
        assert a.choose(k, menus).indices == b.choose(k, menus).indices

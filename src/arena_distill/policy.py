"""A small shared scorer applied independently to each legal action.

The axis order is [decision, candidate, feature]. Missing options are masked,
so the network cannot infer a teacher's answer from the padding order.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, TypeAlias

import numpy as np
from numpy.typing import NDArray

from .schema import ACTIONS, FEATURES, Cases, Intent, Menu

Float: TypeAlias = NDArray[np.float64]
Bool: TypeAlias = NDArray[np.bool_]
Int: TypeAlias = NDArray[np.int64]
Grad: TypeAlias = tuple[Float, Float, Float]
HIDDEN = 24
SHAPES = ((FEATURES, HIDDEN), (HIDDEN,), (HIDDEN,))
INTENTS = np.eye(len(Intent), dtype=float)


def features(intent: Int, exits: Int, steps: Int, risk: Int) -> Float:
    """The same encoding for simulated and recorded decision menus."""
    extra = np.stack((exits / 2 - 1, steps / 4 - 1, risk / 50 - 1), axis=-1)
    return np.concatenate((INTENTS[intent], extra), axis=-1)


@dataclass(frozen=True)
class Batch:
    x: Float
    legal: Bool

    @classmethod
    def from_menus(cls, menus: Cases) -> Batch:
        if not menus or any(not 1 <= len(menu) <= ACTIONS for menu in menus):
            raise ValueError("Invalid decision menu size")
        x = np.zeros((len(menus), ACTIONS, FEATURES))
        mask = np.zeros(x.shape[:2], dtype=bool)
        for i, menu in enumerate(menus):
            for j, opt in enumerate(menu):
                x[i, j, int(opt.intent)] = 1
                x[i, j, -3:] = [opt.exits / 2 - 1, opt.steps / 4 - 1, opt.risk / 50 - 1]
                mask[i, j] = True
        return cls(x, mask)

    def subset(self, indices: Int) -> Batch:
        return Batch(self.x[indices], self.legal[indices])


@dataclass
class Policy:
    weights: Float
    bias: Float
    output: Float

    @property
    def params(self) -> Grad:
        return self.weights, self.bias, self.output

    @classmethod
    def new(cls, seed: int) -> Policy:
        rng = np.random.default_rng(seed)
        return cls(
            rng.normal(0, FEATURES**-0.5, SHAPES[0]),
            np.zeros(HIDDEN),
            rng.normal(0, HIDDEN**-0.5, HIDDEN),
        )

    def predict(self, batch: Batch) -> tuple[Float, Float]:
        # A stable softmax over legal actions only.
        if not np.all(batch.legal.any(axis=1)):
            raise ValueError("Every decision requires at least one legal action")
        hidden = np.tanh(batch.x @ self.weights + self.bias)
        scores = np.where(batch.legal, hidden @ self.output, -np.inf)
        scores -= scores.max(axis=1, keepdims=True)
        weights = np.exp(scores)
        return weights / weights.sum(axis=1, keepdims=True), hidden

    def choose(self, menu: Menu) -> int:
        probs, _ = self.predict(Batch.from_menus((menu,)))
        return int(probs[0].argmax())

    def grad(self, batch: Batch, hidden: Float, d_logits: Float) -> Grad:
        activations = hidden.reshape(-1, HIDDEN)
        delta = d_logits.reshape(-1)
        d_hidden = delta[:, None] * self.output * (1 - activations**2)
        return (
            batch.x.reshape(-1, FEATURES).T @ d_hidden,
            d_hidden.sum(axis=0),
            activations.T @ delta,
        )

    def export(self) -> dict[str, Any]:
        return {"version": 1, "weights": [v.tolist() for v in self.params]}

    @classmethod
    def restore(cls, data: dict[str, Any]) -> Policy:
        if (
            not isinstance(data, dict)
            or type(data.get("version")) is not int
            or data.get("version") != 1
            or not isinstance(data.get("weights"), list)
        ):
            raise ValueError("Bad policy schema")
        arrays = []
        for raw, shape in zip(data["weights"], SHAPES, strict=True):
            a = np.asarray(raw, dtype=object)
            if a.shape != shape or any(type(x) not in (int, float) for x in a.flat):
                raise ValueError("Invalid policy weights")
            a = a.astype(float)
            if not np.isfinite(a).all() or np.max(np.abs(a)) > 100:
                raise ValueError("Invalid policy weights")
            arrays.append(a)
        return cls(*arrays)


class Adam:
    """Adam with a single global gradient norm limit per student."""

    def __init__(self, policy: Policy, lr: float):
        self.policy = policy
        self.lr = lr
        self.first = [np.zeros_like(p) for p in policy.params]
        self.second = [np.zeros_like(p) for p in policy.params]
        self.t = 0

    def step(self, grad: Grad) -> None:
        norm = float(np.sqrt(sum(float((g * g).sum()) for g in grad)))
        if not np.isfinite(norm):
            raise FloatingPointError("Non-finite gradient")
        self.t += 1
        for param, g, m, v in zip(self.policy.params, grad, self.first, self.second, strict=True):
            scaled = g / max(norm, 1.0)
            m *= 0.9
            m += 0.1 * scaled
            v *= 0.999
            v += 0.001 * scaled**2
            m_hat = m / (1 - 0.9**self.t)
            v_hat = v / (1 - 0.999**self.t)
            param -= self.lr * m_hat / (np.sqrt(v_hat) + 1e-8)


def likelihood_gradient(
    policy: Policy, batch: Batch, actions: Int, advantages: Float | None = None
) -> Grad:
    """Cross-entropy for unit weights or REINFORCE with signed advantages."""
    probs, hidden = policy.predict(batch)
    rows = np.arange(len(probs))
    if (
        actions.shape != (len(rows),)
        or actions.dtype.kind not in "iu"
        or np.any(actions < 0)
        or np.any(actions >= ACTIONS)
        or not batch.legal[rows, actions].all()
    ):
        raise ValueError("A label selected an unavailable action")
    probs[rows, actions] -= 1
    if advantages is not None:
        probs *= advantages[:, None]
    return policy.grad(batch, hidden, probs / len(rows))

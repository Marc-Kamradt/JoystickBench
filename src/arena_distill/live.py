"""One synchronous decision for five seats, without language model calls."""

from __future__ import annotations

from dataclasses import dataclass
from time import perf_counter_ns

import numpy as np

from .policy import Batch, Policy
from .schema import SEATS, Cases


@dataclass(frozen=True)
class Decision:
    indices: tuple[int, ...]
    order: tuple[int, ...]
    elapsed_ns: int


class Controller:
    """Map seats to students. A fixed stream per student permits paired rotations."""

    def __init__(
        self, team: list[Policy], *, rotation: int = 0, temperature: float = 0.0, seed: int = 0
    ):
        if len(team) != SEATS or type(rotation) is not int or not 0 <= rotation < SEATS:
            raise ValueError("Invalid team or rotation")
        if not np.isfinite(temperature) or not 0 <= temperature <= 10:
            raise ValueError("Temperature must be finite and in [0, 10]")
        self.team = team
        self.order = tuple((seat - rotation) % SEATS for seat in range(SEATS))
        self.temperature = temperature
        self.rng = np.random.default_rng(seed)
        self.last_frame = -1

    def choose(self, frame: int, menus: Cases) -> Decision:
        start = perf_counter_ns()
        if type(frame) is not int or frame <= self.last_frame or len(menus) != SEATS:
            raise ValueError("Need five simultaneous menus at a fresh frame")
        batch = Batch.from_menus(menus)
        samples = self.rng.random(SEATS)
        result = []
        for seat, index in enumerate(self.order):
            single = Batch(batch.x[seat : seat + 1], batch.legal[seat : seat + 1])
            probs = self.team[index].predict(single)[0][0]
            if self.temperature == 0:
                choice = int(probs.argmax())
            else:
                scaled = (probs / probs.max()) ** (1 / self.temperature)
                cdf = np.cumsum(scaled[: len(menus[seat])])
                cdf /= cdf[-1]
                choice = int(np.searchsorted(cdf, samples[index], side="right"))
            result.append(choice)
        self.last_frame = frame
        return Decision(tuple(result), self.order, perf_counter_ns() - start)

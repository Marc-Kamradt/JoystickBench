"""An original, headless survival task for fast public self-play.

One batch contains many independent boards. Every policy reads the same
pre-turn state. Contested destinations block all entrants. Charges resolve
together against the pre-explosion terrain; simultaneous last deaths draw.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .policy import Bool, Float, Int, features
from .schema import ACTIONS, SEATS, Intent

SIDE = 11  # nine playable rows plus an impassable rim
CELLS = SIDE * SIDE
TURNS = 48
FUSE = 3
WAIT = 4
PULSE = 5
FLOOR, WALL, CRATE, GEM = range(4)
CELLS_BY_ID = np.arange(CELLS)
ROW, COL = np.divmod(CELLS_BY_ID, SIDE)
EDGE: Int = np.stack((ROW, COL, SIDE - 1 - ROW, SIDE - 1 - COL)).min(axis=0)
DIRECTIONS = np.array([-SIDE, 1, SIDE, -1])
NEIGHBORS = np.clip(CELLS_BY_ID[:, None] + DIRECTIONS, 0, CELLS - 1)
START = np.array([24, 30, 60, 90, 96])
DISTANCE = np.abs(ROW[:, None] - ROW) + np.abs(COL[:, None] - COL)
OFF_DIAGONAL = ~np.eye(SEATS, dtype=bool)


@dataclass(frozen=True)
class Turn:
    x: Float
    legal: Bool
    targets: Int


def boards(seeds: Int) -> Int:
    """One generator per seed prevents changes when varying the batch size."""
    if len(seeds) == 0:
        raise ValueError("No boards requested")
    tiles = np.stack(
        [
            np.random.default_rng(int(s)).choice(4, CELLS, p=[0.59, 0.055, 0.285, 0.07])
            for s in seeds
        ]
    ).astype(np.int64)
    tiles[:, EDGE == 0] = WALL
    tiles[:, EDGE == 5] = FLOOR
    tiles[:, START] = FLOOR
    tiles[:, NEIGHBORS[START].ravel()] = FLOOR
    return tiles


class Arena:
    def __init__(self, seeds: Int, offsets: Int):
        if seeds.shape != offsets.shape or seeds.ndim != 1:
            raise ValueError("Expected one seat rotation per board")
        self.tiles = boards(seeds)
        self.pos = START[(np.arange(SEATS) + offsets[:, None]) % SEATS]
        self.alive = np.ones(self.pos.shape, dtype=bool)
        self.fuse = np.zeros_like(self.pos)
        self.charges = self.pos.copy()
        self._current: Turn | None = None
        self.tick = 0
        self.rounds = np.arange(len(seeds))
        self.done = np.zeros(len(seeds), dtype=bool)
        self.duration = np.zeros(len(seeds), dtype=np.int64)

    def field(self, ids: Int, active: Bool) -> Bool:
        mask = np.zeros(self.tiles.shape, dtype=bool)
        idx = np.nonzero(active)
        mask[idx[0], ids[idx]] = True
        return mask

    def rays(self, centers: Int) -> Int:
        """Blocked rays fold onto the source. Crates absorb the first hit."""
        b = self.rounds[:, None, None]
        near = NEIGHBORS[centers]
        first = self.tiles[b, near]
        far = np.clip(near + DIRECTIONS, 0, CELLS - 1)
        blocked = (first == WALL) | (first == CRATE) | (self.tiles[b, far] == WALL)
        far = np.where(blocked, centers[..., None], far)
        near = np.where(first == WALL, centers[..., None], near)
        return np.concatenate([centers[..., None], near, far], axis=-1)

    def closing(self, ahead: int) -> Bool:
        # A visible edge contracts every seven turns from turn 20.
        return max(0, 1 + (self.tick + ahead - 20) // 7) >= EDGE

    def observe(self) -> Turn:
        b = self.rounds[:, None, None]
        occupied = self.field(self.pos, self.alive)
        armed = self.field(self.charges, self.fuse > 0)
        free = (self.tiles != WALL) & (self.tiles != CRATE) & ~occupied & ~armed
        rays = self.rays(self.charges)
        danger = self.field(
            rays, np.broadcast_to((self.fuse > 0)[..., None], rays.shape)
        ) | self.closing(2)
        immediate = self.field(
            rays, np.broadcast_to((self.fuse == 1)[..., None], rays.shape)
        ) | self.closing(0)
        targets = np.concatenate(
            [NEIGHBORS[self.pos], self.pos[..., None], self.pos[..., None]], axis=-1
        )
        exits = (free & ~danger)[:, NEIGHBORS].sum(-1)
        choices = exits[b, targets]
        threatened = danger[b, targets]
        current = threatened[..., WAIT]
        hard_to_escape = immediate[b, targets]
        close_crate = (self.tiles[:, NEIGHBORS] == CRATE).any(-1)
        ranges = DISTANCE[targets[..., None], self.pos[:, None, None, :]]
        foes = self.alive[:, None, :] & OFF_DIAGONAL
        nearest = np.where(foes[:, :, None, :], ranges, 2 * SIDE).min(-1)
        closing_in = nearest < nearest[..., WAIT, None]
        intents = np.where(closing_in, Intent.CHASE, Intent.ROAM)
        intents = np.where(close_crate[b, targets], Intent.APPROACH, intents)
        intents = np.where(self.tiles[b, targets] == GEM, Intent.COLLECT, intents)
        intents[..., WAIT] = np.where(self.fuse > 0, Intent.COVER, Intent.WAIT)
        intents = np.where(current[..., None] & ~threatened, Intent.EVADE, intents)
        hit = self.rays(self.pos)
        attack = (occupied[b, hit] & (hit != self.pos[..., None])).any(-1)
        can_clear = (self.tiles[b, hit] == CRATE).any(-1)
        intents[..., PULSE] = np.where(attack, Intent.ATTACK, Intent.CLEAR)
        active = self.alive & ~self.done[:, None]
        legal = free[b, targets]
        legal[..., WAIT] = True
        legal[..., PULSE] = (
            (self.fuse == 0) & ~current & (attack | can_clear) & (choices[..., PULSE] > 0)
        )
        # Keep escape available even if all legal destinations are hazardous.
        safe = legal & ~hard_to_escape
        legal = np.where(safe.any(-1, keepdims=True), safe, legal)
        legal &= active[..., None]
        legal[..., WAIT] |= ~active
        risk = np.minimum(
            100,
            11 * (4 - choices)
            + 22 // np.maximum(nearest, 1)
            + 45 * threatened
            + 10 * (np.arange(ACTIONS) == PULSE),
        )
        steps = np.ones_like(intents)
        steps[..., WAIT] = 0
        steps[..., PULSE] = 2
        self._current = Turn(features(intents, choices, steps, risk), legal, targets)
        return self._current

    def step(self, turn: Turn, actions: Int) -> Float:
        if self.tick >= TURNS or self.done.all():
            raise ValueError("No active game")
        if turn is not self._current:
            raise ValueError("Stale or foreign turn")
        if (
            actions.shape != self.pos.shape
            or actions.dtype.kind not in "iu"
            or np.any((actions < 0) | (actions >= ACTIONS))
        ):
            raise ValueError("Invalid action indices")
        indices = actions[..., None]
        if not np.take_along_axis(turn.legal, indices, axis=-1).all():
            raise ValueError("Illegal action")
        b = self.rounds[:, None]
        active = self.alive & ~self.done[:, None]
        target = np.take_along_axis(turn.targets, indices, axis=-1)[..., 0]
        conflict = (
            (target[:, :, None] == target[:, None, :]) & active[:, None, :] & OFF_DIAGONAL
        ).any(-1)
        self._current = None
        self.pos = np.where(conflict, self.pos, target)
        collected = active & (self.tiles[b, self.pos] == GEM)
        self.tiles[self.field(self.pos, collected)] = FLOOR

        burst = (self.fuse == 1) & ~self.done[:, None]
        rays = self.rays(self.charges)
        impacts = self.field(rays, np.broadcast_to(burst[..., None], rays.shape))
        cracked = burst & (self.tiles[b[:, :, None], rays] == CRATE).any(-1)
        self.tiles[impacts & (self.tiles == CRATE)] = FLOOR
        reached = (rays[..., None] == self.pos[:, None, None, :]).any(axis=2)
        hits = burst[:, :, None] & reached & active[:, None, :] & OFF_DIAGONAL
        dead = active & (impacts[b, self.pos] | self.closing(0)[self.pos])
        self.alive &= ~dead
        planted = actions == PULSE
        self.charges = np.where(planted, self.pos, self.charges)
        self.fuse = np.where(planted, FUSE, np.maximum(self.fuse - 1, 0))
        self.duration += ~self.done
        self.tick += 1
        self.done |= (self.alive.sum(1) <= 1) | (self.tick == TURNS)
        won = self.done[:, None] & self.alive & active & (self.alive.sum(1, keepdims=True) == 1)
        rewards: Float = (
            won.astype(float) - dead + 0.20 * hits.sum(-1) + 0.02 * cracked + 0.02 * collected
        ) * active
        return rewards

    def outcome(self) -> Int:
        if not self.done.all():
            raise ValueError("Unfinished games")
        return np.where(self.alive.sum(1) == 1, self.alive.argmax(1), -1)

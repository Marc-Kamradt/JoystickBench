"""Translate pre-screened path candidates to an observation-only action menu."""

from collections.abc import Mapping, Sequence
from typing import Any

from .schema import ACTIONS, Intent, Menu, Option

REASONS = {
    "hold": Intent.WAIT,
    "cover": Intent.COVER,
    "danger": Intent.EVADE,
    "approach": Intent.APPROACH,
    "clear": Intent.CLEAR,
    "approach_player": Intent.CHASE,
    "pressure": Intent.ATTACK,
    "item": Intent.COLLECT,
    "space": Intent.ROAM,
    # Forced singletons still need a valid feature vector.
    "align": Intent.ROAM,
    "unklar": Intent.WAIT,
}


def _option(candidate: Mapping[str, Any]) -> Option:
    if not isinstance(candidate, Mapping):
        raise ValueError("Expected a candidate object")
    reason = candidate.get("reason")
    risk = candidate.get("risk")
    steps = candidate.get("distance")
    if not isinstance(reason, str) or reason not in REASONS:
        raise ValueError("Unknown path reason")
    if isinstance(risk, bool) or not isinstance(risk, int | float) or not 0 <= risk <= 1:
        raise ValueError("Expected a risk fraction in [0, 1]")
    if type(steps) is not int or steps < 0:
        raise ValueError("Expected a nonnegative path length")
    return Option(REASONS[reason], candidate.get("free", -1), min(steps, 8), round(100 * risk))


def path_menu(candidates: Sequence[Mapping[str, Any]]) -> Menu:
    """Preserve the adapter's action order so indices can be applied directly."""
    if not 1 <= len(candidates) <= ACTIONS:
        raise ValueError("Expected one to six candidate actions")
    return tuple(_option(candidate) for candidate in candidates)

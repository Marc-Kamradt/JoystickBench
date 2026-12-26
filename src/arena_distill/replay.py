"""Audit live choices using their original menus and a frozen checkpoint."""

from collections.abc import Iterable
from dataclasses import dataclass

from .live import Controller
from .schema import SEATS, Cases, Option, decode


@dataclass(frozen=True)
class Replay:
    frames: int
    seats: int
    distinct: int


def request(packet: object) -> tuple[int, Cases]:
    """Decode one complete, simultaneous observation in seat order."""
    if not isinstance(packet, dict) or type(packet.get("frame")) is not int:
        raise ValueError("Expected a frame number")
    menus = packet.get("menus")
    if not isinstance(menus, list) or len(menus) != SEATS:
        raise ValueError("Expected five menus")
    if any(not isinstance(menu, list) for menu in menus):
        raise ValueError("Expected a list of actions per seat")
    return packet["frame"], tuple(tuple(Option.parse(o) for o in row) for row in menus)


def replay(controller: Controller, lines: Iterable[str]) -> Replay:
    """Stop at the first discrepancy. Call with a fresh controller for each match."""
    total = distinct = 0
    for line in lines:
        packet = decode(line)
        frame, menus = request(packet)
        actual = controller.choose(frame, menus)
        recorded = packet.get("indices")
        if (
            not isinstance(recorded, list)
            or any(type(i) is not int for i in recorded)
            or tuple(recorded) != actual.indices
        ):
            raise ValueError(f"Decision mismatch at frame {frame}")
        distinct += sum(len(set(menu)) > 1 for menu in menus)
        total += 1
    if not total:
        raise ValueError("Empty decision log")
    return Replay(total, total * SEATS, distinct)

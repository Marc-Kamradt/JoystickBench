"""Record 30 synthetic controller observations for the offline replay example."""

from argparse import ArgumentParser
from pathlib import Path

from arena_distill.experiment import load_team
from arena_distill.live import Controller
from arena_distill.scenarios import practice
from arena_distill.schema import SEATS, canonical, menus_doc


def record(checkpoint: Path, destination: Path) -> None:
    controller = Controller(load_team(checkpoint), seed=41, temperature=0.65)
    observations = practice(SEATS * 30, seed=18)
    destination.parent.mkdir(exist_ok=True, parents=True)
    with destination.open("x", encoding="utf-8", newline="\n") as log:
        for tick in range(30):
            menus = observations[tick * SEATS : (tick + 1) * SEATS]
            frame = tick * 4
            decision = controller.choose(frame, menus)
            row = {"frame": frame, "menus": menus_doc(menus), "indices": decision.indices}
            log.write(canonical(row) + "\n")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("checkpoint", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    record(args.checkpoint, args.destination)

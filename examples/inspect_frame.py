"""Print a recorded decision alongside each option's original softmax score."""

from argparse import ArgumentParser
from pathlib import Path

from arena_distill.experiment import load_team
from arena_distill.live import Controller
from arena_distill.policy import Batch
from arena_distill.replay import request
from arena_distill.schema import decode


def inspect_frame(checkpoint: Path, log: Path, target: int, rotation: int) -> None:
    controller = Controller(load_team(checkpoint), rotation=rotation)
    with log.open(encoding="utf-8") as lines:
        for line in lines:
            packet = decode(line)
            frame, menus = request(packet)
            if frame != target:
                continue
            print("Seat Student Pick Intent    Exits Steps Risk  Softmax")
            for seat, menu in enumerate(menus):
                student = controller.order[seat]
                policy = controller.team[student]
                p, _ = policy.predict(Batch.from_menus((menu,)))
                for i, option in enumerate(menu):
                    mark = "*" if packet["indices"][seat] == i else " "
                    print(
                        f"{seat:4} {student:7} {mark:>4} {option.intent.name.lower():9} "
                        f"{option.exits:5} {option.steps:5} {option.risk:4} {p[0, i]:8.1%}"
                    )
            return
    raise ValueError(f"No recorded decision at frame {target}")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("checkpoint", type=Path)
    parser.add_argument("log", type=Path)
    parser.add_argument("--frame", required=True, type=int)
    parser.add_argument("--rotation", type=int, default=0)
    args = parser.parse_args()
    inspect_frame(args.checkpoint, args.log, args.frame, args.rotation)

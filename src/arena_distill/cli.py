"""Command line entry points for an auditable training and evaluation workflow."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from http.client import HTTPException
from pathlib import Path
from typing import Any

from .comparison import compare
from .experiment import Settings, experiment, load_teachers, load_team, scripted
from .league import evaluate
from .live import Controller
from .replay import replay, request
from .scenarios import from_trace, practice
from .schema import SEATS, canonical, decode, menus_doc, parse_cases, read, save
from .teachers import Teacher, collect


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(prog="arena-distill", description=__doc__)
    sub = root.add_subparsers(dest="command", required=True)
    bank = sub.add_parser("cases", help="Create public practice menus")
    bank.add_argument("output", type=Path)
    bank.add_argument("--count", type=int, default=480)
    bank.add_argument(
        "--trace",
        type=Path,
        help="Sample this many unique trace decisions, then add one practice case per three",
    )
    bank.add_argument("--seed", type=int, default=31052)
    label = sub.add_parser("collect", help="Collect or resume one local teacher")
    label.add_argument("bank", type=Path)
    label.add_argument("output", type=Path)
    label.add_argument("--backend", choices=("ollama", "vllm", "llamacpp"), required=True)
    label.add_argument("--model", required=True)
    label.add_argument("--port", type=int, required=True)
    label.add_argument("--batch-size", type=int, default=12)
    train = sub.add_parser("train", help="Train students from five paired label sets")
    train.add_argument("bank", type=Path)
    train.add_argument("teachers", type=Path, nargs=SEATS)
    demo = sub.add_parser("demo", help="Offline demonstration with scripted teachers")
    demo.add_argument("--count", type=int, default=240)
    for p in (demo, train):
        p.add_argument("--out", type=Path, required=True, help="A new run directory")
        p.add_argument("--games", type=int, default=500 if p is demo else 5000)
        p.add_argument("--layouts", type=int, default=20 if p is demo else 200)
        p.add_argument("--epochs", type=int, default=45)
        p.add_argument("--seed", type=int, default=73)
    bench = sub.add_parser("evaluate", help="Evaluate a frozen checkpoint on new boards")
    bench.add_argument("team", type=Path)
    bench.add_argument("--layouts", type=int, default=200)
    bench.add_argument("--seed", type=int, default=2_000_000)
    bench.add_argument("--out", type=Path, required=True)
    comp = sub.add_parser("compare", help="Substitute one policy at a time against frozen rivals")
    comp.add_argument("reference", type=Path)
    comp.add_argument("trained", type=Path)
    comp.add_argument("--layouts", type=int, default=200)
    comp.add_argument("--seed", type=int, default=3_000_000)
    comp.add_argument("--out", type=Path, required=True)
    play = sub.add_parser(
        "serve", help="Stream legal menus in and decision indices out via JSON lines"
    )
    verify = sub.add_parser("replay", help="Verify every saved decision against a frozen team")
    for p in (play, verify):
        p.add_argument("team", type=Path)
        p.add_argument("--rotation", type=int, default=0)
        p.add_argument("--temperature", type=float, default=0.0)
        p.add_argument("--seed", type=int, default=0)
    verify.add_argument("log", type=Path)
    return root


def summary(data: dict[str, Any]) -> dict[str, Any]:
    return {k: data[k] for k in ("games", "wins", "draws", "mean_turns")}


def dispatch(args: argparse.Namespace) -> None:
    if args.command == "cases":
        if args.output.exists():
            raise FileExistsError(args.output)
        if args.trace:
            with args.trace.open(encoding="utf-8") as lines:
                result_cases = from_trace(lines, args.count, args.seed)
        else:
            result_cases = practice(args.count, args.seed)
        doc = menus_doc(result_cases)
        parse_cases(doc)
        save(args.output, doc)
    elif args.command == "collect":
        bank = parse_cases(read(args.bank))
        teacher = Teacher(args.model, args.backend, args.port)
        collect(bank, teacher, args.output, batch_size=args.batch_size)
    elif args.command in ("demo", "train"):
        cfg = Settings(seed=args.seed, games=args.games, layouts=args.layouts, epochs=args.epochs)
        if args.command == "demo":
            bank = practice(args.count, args.seed)
            names, labels = scripted(bank)
            source = "scripted"
        else:
            bank = parse_cases(read(args.bank))
            names, labels = load_teachers(bank, args.teachers)
            source = "local-models"
        result = experiment(bank, names, labels, cfg, args.out, source=source)
        print(
            json.dumps(
                {
                    "teachers": names,
                    "source": source,
                    "before": summary(result["before"]),
                    "after": summary(result["after"]),
                },
                indent=2,
            )
        )
    elif args.command == "compare":
        if args.out.exists():
            raise FileExistsError(args.out)
        paired = compare(
            load_team(args.reference), load_team(args.trained), args.layouts, args.seed
        )
        save(args.out, paired)
        for row in paired["students"]:
            print(canonical({k: v for k, v in row.items() if k != "by_layout"}))
    elif args.command == "evaluate":
        if args.out.exists():
            raise FileExistsError(args.out)
        if not 1 <= args.layouts <= 100_000 or not 0 <= args.seed < 2**32:
            raise ValueError("Invalid benchmark size or starting seed")
        scores = evaluate(load_team(args.team), args.layouts, args.seed)
        save(args.out, scores)
        print(canonical(summary(scores)))
    else:
        controller = Controller(
            load_team(args.team),
            rotation=args.rotation,
            temperature=args.temperature,
            seed=args.seed,
        )
        if args.command == "replay":
            with args.log.open(encoding="utf-8") as lines:
                print(canonical(asdict(replay(controller, lines))))
            return
        for line in sys.stdin:
            frame, menus = request(decode(line))
            move = controller.choose(frame, menus)
            print(
                canonical({"frame": frame, "students": move.order, "indices": move.indices}),
                flush=True,
            )


def main(argv: list[str] | None = None) -> int:
    cli = parser()
    try:
        dispatch(cli.parse_args(argv))
    except (
        OSError,
        HTTPException,
        ArithmeticError,
        ValueError,
        TypeError,
        KeyError,
        IndexError,
        RuntimeError,
    ) as exc:
        cli.error(str(exc))
    return 0

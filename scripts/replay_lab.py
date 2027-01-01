"""Synthetic data preparation, deterministic replay and detector inspection."""

from argparse import ArgumentParser
from dataclasses import asdict
from pathlib import Path

from integrations.simulator.tape import COMBINED, SCENARIOS, Clock, Config, generate
from intelligence.detectors import METHODS, detect, reference
from intelligence.evaluation.study import CAUSES, Fault, ledger
from intelligence.quality import clean, encode, export
from intelligence.windows import aggregate, features


def main() -> None:
    p = ArgumentParser()
    p.add_argument("mode", choices=["generate", "replay", "detect", "reference"])
    p.add_argument("--seed", type=int, default=41)
    p.add_argument("--population", type=int, default=40)
    p.add_argument("--case", choices=SCENARIOS + COMBINED, default="healthy")
    p.add_argument("--method", choices=METHODS, default="handbook")
    p.add_argument("--through", type=float, default=3900)
    args = p.parse_args()
    if args.mode == "reference":
        print(encode(asdict(detect(reference())[0])))
        return
    c = Config(args.seed, args.population)
    faults: list[Fault] = []

    def record(f: str, scope: str, start: int, stop: int, ids: list[str]) -> None:
        cause, response = CAUSES[f]
        faults.append(Fault(f"f{len(faults)}", cause, scope, start, stop, ids, response))

    t = generate(c, args.case, record)
    if args.mode == "generate":
        root = Path("artifacts")
        export(t, root / "tape")
        private = root / "private"
        private.mkdir(parents=True, exist_ok=True)
        (private / "truth.json").write_text(encode(ledger(faults)) + "\n")
        (private / "exercise.json").write_text(
            encode({"case": args.case, "config": asdict(c)}) + "\n"
        )
        print("Wrote artifacts/tape and isolated evaluation ledger")
        return
    q = clean(t)
    replay = Clock(q.accepted + q.duplicates)
    replay.start()
    delivered = replay.advance(args.through)
    rows = [w for w in features(aggregate(c, delivered)) if w.available <= args.through]
    print(encode(dict(delivered=len(delivered), features=len(rows), clock=replay.now)))
    if args.mode == "detect":
        for a in detect(rows, args.method):
            print(encode(asdict(a)))


if __name__ == "__main__":
    main()

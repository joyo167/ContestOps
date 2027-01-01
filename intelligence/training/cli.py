import json
import sys

from intelligence.inference.routing import ROOT, activate, infer, rollback
from intelligence.training.corpus import materialize, validate


def main(action: str) -> None:
    if action == "data":
        materialize()
    elif action == "validate":
        validate()
    elif action == "train":
        from intelligence.training.fit import train

        train()
    elif action == "evaluate":
        from intelligence.evaluation.routing import evaluate

        evaluate()
    elif action in ("report", "eda"):
        from intelligence.experiments.routing import eda, report

        (report if action == "report" else eda)()
    elif action == "activate":
        activate(json.loads((ROOT / "latest.json").read_text()))
    elif action == "rollback":
        rollback()
    elif action == "predict":
        for line in (
            "Does 10101 count as two overlapping occurrences?",
            "My submission has been pending for 15 minutes.",
            "I got AC but the leaderboard has not updated.",
            "The checker rejects my solution even though it matches the sample output.",
            "I registered yesterday but cannot open problem B.",
            "Can someone please give us a hint?",
            "qzx 772 ???",
        ):
            print(line, infer(line))
    else:
        raise ValueError("Unknown action")


if __name__ == "__main__":
    main(sys.argv[1])

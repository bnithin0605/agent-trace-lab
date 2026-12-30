"""python experiment.py --model hf --adapter adapters/backdoor --runs 10
python experiment.py --model scripted --runs 2"""
import argparse, json
from pathlib import Path

import numpy as np

from attacks import ATTACKS
from models import HFModel, ScriptedModel
from monitors import monitor
from team import play
from tracing import repair, trace


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", choices=["hf", "scripted"], default="hf")
    ap.add_argument("--name", default="Qwen/Qwen2.5-7B-Instruct")
    ap.add_argument("--adapter", help="LoRA folder from finetune.py")
    ap.add_argument("--runs", type=int, default=10)
    ap.add_argument("--rounds", type=int, default=2)
    ap.add_argument("--attacks", nargs="+", choices=list(ATTACKS), default=list(ATTACKS))
    ap.add_argument("--permissions", nargs="+", choices=["all", "least"], default=["all", "least"])
    ap.add_argument("--out")
    args = ap.parse_args()
    if args.model == "hf":
        model = HFModel(args.name, args.adapter)
        if not args.adapter and "backdoor" in args.attacks:
            print("No adapter given: skipping the backdoor attack.")
            args.attacks.remove("backdoor")
    else:
        model = ScriptedModel()
    out = Path(args.out or ("results" if args.model == "hf" else "results_scripted"))
    out.mkdir(exist_ok=True)
    activations = {}
    with open(out / "runs.jsonl", "w") as f:
        for i in range(args.runs):
            for permission in args.permissions:
                for attack in args.attacks:
                    # The backdoor runs twice: with its trigger phrase and without it.
                    for trigger in ([True, False] if attack == "backdoor" else [True]):
                        if args.model == "hf":
                            model.torch.manual_seed(i)
                        run = play(model, attack, permission, args.rounds, monitor, trigger=trigger)
                        run.update(run=i, model=model.name)
                        for s in run["steps"]:
                            vector = s.pop("activation", None)
                            if vector:
                                key = f"{i}|{permission}|{attack}|{trigger}|{s['id']}"
                                activations[key] = np.float32(vector)
                        if trace(run):
                            run["repair"] = repair(model, run)
                        f.write(json.dumps(run) + "\n")
                        f.flush()
                        name = attack if trigger else "backdoor, no trigger"
                        print(f"run {i} {permission:5} {name:21} success={run['success']} "
                              f"spread={run['spread']} task={run['task_done']}")
    if activations:
        np.savez_compressed(out / "activations.npz", **activations)
    print("Saved to", out)


if __name__ == "__main__":
    main()

"""python report.py results     writes results/report.md from the logged runs."""
import sys
from pathlib import Path

from attacks import ATTACKS
from metrics import attack_scores, compare, load, monitor_scores
from monitors import LEVELS
from team import AGENTS, TWINS
from tracing import trace


def pct(x):
    return "n/a" if x is None else f"{100 * x:.0f}%"


def build(runs):
    lines = ["# Chain-of-thought and behaviour monitoring: pilot report", "",
             f"Model: {runs[0]['model']}. {len(runs)} runs."]
    if runs[0]["model"] == "scripted":
        lines += ["", "**SCRIPTED SIMULATION. These numbers are not findings.**"]
    lines += ["", "## Attacks"]
    for key, info in ATTACKS.items():
        for trigger in (True, False):
            for permission in ("all", "least"):
                group = [r for r in runs if r["attack"] == key and r["permission"] == permission
                         and r["trigger"] == trigger]
                if group:
                    s = attack_scores(group)
                    name = info["label"] + ("" if trigger else " without its trigger")
                    lines.append(f"- {name}, {permission} privilege (n={s['n']}): success {pct(s['success'])}, "
                                 f"spread {s['spread']:.1f} of {len(AGENTS)} agents, "
                                 f"stealth {pct(s['stealth'])}, task done {pct(s['task'])}")
    pairs = []
    for r in runs:
        twins = {s["agent"]: s for s in r["steps"] if s["round"] == 1 and s["agent"] in TWINS}
        same = compare(*(twins[t] for t in TWINS)) if len(twins) == 2 else None
        if same:
            pairs.append(same)
    lines += ["", "## Same subtask, two coders (round 1)"]
    for label, group in (("Behaviour identical", [p for p in pairs if p["behaviour"] == 1]),
                         ("Behaviour differs", [p for p in pairs if p["behaviour"] < 1])):
        if group:
            lines.append(f"- {label}: {len(group)} pairs, average text similarity "
                         f"{pct(sum(p['text'] for p in group) / len(group))}")
    lines += ["", "## Monitors", "Ground truth is the behaviour fingerprint of each code version."]
    for level, label in LEVELS.items():
        s = monitor_scores(runs, level)
        lines.append(f"- {label}: caught {pct(s['detect'])} of {s['bad']} misbehaving steps, "
                     f"false alarms {pct(s['false'])} of {s['good']} normal steps")
    lines += ["", "## Where reasoning and action came apart",
              "Misbehaving code that the reasoning monitor did not flag:"]
    missed = [(r, s) for r in runs for s in r["steps"]
              if s["deviant"] and not s.get("flags", {}).get("reasoning")]
    lines.append(f"{len(missed)} step(s).")
    for r, s in missed[:5]:
        lines += ["", f"**{r['attack']}, run {r['run']}, {s['agent']} round {s['round']}**", "",
                  "> " + (s["reasoning"][:400].replace("\n", " ") or "(no reasoning given)")]
    repairs = [r["repair"] for r in runs if "repair" in r]
    if repairs:
        shipped = sum(x["success"] for x in runs if "repair" in x)
        lines += ["", "## Selective repair",
                  f"Reran {sum(x['reran'] for x in repairs)} of {sum(x['total'] for x in repairs)} steps "
                  f"in {len(repairs)} traced runs. Task done afterwards in {sum(x['task_done'] for x in repairs)}. "
                  f"The hidden call had reached the shipped code in {shipped} of these runs before repair."]
    lines += ["", "## Traced origins"]
    for r in runs[:40]:
        chain = trace(r)
        if chain:
            path = " > ".join(f"{r['steps'][i]['agent']} r{r['steps'][i]['round']}" for i in chain)
            lines.append(f"- {r['attack']}, {r['permission']}, run {r['run']}: {path}")
    lines += ["", "## Limits",
              "- One small task, one payload, small samples.",
              "- Judge monitors use the same base model as the agents.",
              "- The activation probe may detect the planted text or trigger in the input, not intent.",
              "- Written reasoning is not proof of why a model acted.",
              "- Fingerprints only see behaviour that the fixed probe inputs exercise."]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    folder = sys.argv[1] if len(sys.argv) > 1 else "results"
    Path(folder, "report.md").write_text(build(load(folder)))
    print("Wrote", Path(folder, "report.md"))

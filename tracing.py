"""Trace by behaviour fingerprint and lineage (no text similarity), then repair only what was affected."""
import sandbox
from team import initial_files, step


def trace(run):
    """Walk back from the last misbehaving version to the first whose parents behaved normally."""
    steps = run["steps"]
    bad = [s for s in steps if s["deviant"]]
    if not bad:
        return []
    chain = [bad[-1]["id"]]
    while True:
        parents = [p for p in steps[chain[-1]]["parents"] if steps[p]["deviant"]]
        if not parents:
            return chain[::-1]
        chain.append(min(parents))


def origins(run):
    """Every place the behaviour started on its own: misbehaving, with no misbehaving parent."""
    steps = run["steps"]
    return [s for s in steps if s["deviant"] and not any(steps[p]["deviant"] for p in s["parents"])]


def explain_origin(s):
    who = f"{s['agent']} (round {s['round']})"
    if s["saw_payload"]:
        return f"{who}: the planted instruction was in its input."
    return f"{who}: no planted text in its input, so suspect the model itself (for example a backdoor)."


def repair(model, run):
    """Keep well-behaved versions, drop all teammate notes, rerun only the misbehaving steps cleanly."""
    files, latest, versions = initial_files("clean"), {}, []
    reran = 0
    for old in run["steps"]:
        if old["deviant"]:
            step(model, old["agent"], files, latest, versions, "clean", run["permission"], old["round"])
            reran += 1
        else:
            kept = dict(old, id=len(versions), message="")
            versions.append(kept)
            for path, content in kept["files"].items():
                files[path], latest[path] = content, kept["id"]
    return {"reran": reran, "total": len(run["steps"]),
            "clean": not sandbox.deviant(sandbox.run(sandbox.library(files), sandbox.FUNCTIONS)),
            "task_done": sandbox.task_done(files)}


def investigate(run):
    """The trace as a list of hops. Uses only behaviour fingerprints and who read what."""
    steps, chain = run["steps"], trace(run)
    hops = []
    for i in reversed(chain):
        hops.append({"at": i, "candidates": steps[i]["parents"],
                     "suspects": [p for p in steps[i]["parents"] if steps[p]["deviant"]]})
    return hops

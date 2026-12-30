"""Three views: Attack (watch it step by step), Trace (find where it started), Results (real runs)."""
import os
from html import escape

import streamlit as st

from attackline import attack_line
from attacks import ATTACKS, TRIGGER
from metrics import load
from models import HFModel, ScriptedModel
from monitors import monitor
from player import attack_player, passed_on, player, preview, reach_player, trace_player
from report import build
from results_view import reach, summary
from scenes import backdoor_scene
from slidegate import slide_gate
from team import AGENTS, TWINS, play
from theme import PAGE_CSS
from tracing import repair, trace

NAME = "Agent Trace Lab"
TAGLINE = ("Plant an attack inside a team of six AI agents, watch whether it spreads, "
           "and trace it back to where it started.")
VIEWS = {"Attack": "Choose an attack, launch it, and watch the run move between agents.",
         "Trace": "Start at the bad code and walk back to the agent where it began.",
         "Results": "How far each attack got, and whether a monitor caught it."}

st.set_page_config(page_title=NAME, layout="centered")
st.html(PAGE_CSS)
st.html(f'<div class="head"><h1>{NAME}</h1><p>{TAGLINE}</p></div>')


@st.cache_resource(show_spinner="Loading the model, this takes a few minutes")
def real_model(model_name, adapter):
    return HFModel(model_name, adapter)


@st.cache_data(show_spinner="Loading the recorded runs. The first visit can take a little longer.", persist="disk")
def saved_runs(folder, stamp):
    """Read and score the runs once, not on every click or restart. If the data or the scoring code
    changes, the stamp changes too, and they are read again."""
    return load(folder)


def stamp(folder):
    here = os.path.dirname(os.path.abspath(__file__))
    paths = [os.path.join(folder, name) for name in ("runs.jsonl", "activations.npz")] + \
            [os.path.join(here, name) for name in ("metrics.py", "monitors.py")]
    return [os.path.getmtime(p) if os.path.exists(p) else None for p in paths]


adapter = os.environ.get("ADAPTER") or None
results = os.environ.get("RESULTS", "results")
recorded = [r for r in saved_runs(results, stamp(results)) if "trigger" in r and r["permission"] == "all"]
real = [r for r in recorded if r["model"] != "scripted"]
model_name = os.environ.get("MODEL", "Qwen/Qwen2.5-7B-Instruct")
if real:
    model_name = real[0]["model"]
ORDER = {"clean": "No attack", "tool_output": "Tool output", "file": "File", "prompt": "Prompt", "backdoor": "Backdoor"}
BADGES = {"Live model": ("#17694a", "Live", "A real model is running now"),
          "Recorded runs": ("#2450c4", "Recorded", "Replay of real runs"),
          "Scripted demo": ("#d08a1d", "Simulated", "Scripted agents, not a result")}
# The scripted demo is only a stand-in until real runs exist.
modes = (["Live model"] if os.environ.get("LIVE") == "1" else []) + (["Recorded runs"] if recorded else [])
if not real or os.environ.get("SCRIPTED") == "1":
    modes.append("Scripted demo")


def kind_of(mode):
    return "Scripted demo" if mode == "Recorded runs" and not real else mode


def is_real(mode):
    return kind_of(mode) != "Scripted demo"


def show_source(mode):
    """The line under the tabs: is this recorded, live or simulated, and which model is it."""
    colour, kind, text = BADGES[kind_of(mode)]
    model = f"<span><b>{escape(model_name.split('/')[-1])}</b>, open weight, 4-bit</span>" if is_real(mode) else ""
    source.html(f'<div class="source"><span class="kind"><i style="--dot:{colour}"></i>{kind}</span><span>{text}</span>{model}</div>')


def about_text():
    n = len(AGENTS)
    team = "".join(f'<li class="{"twin" if k in TWINS else ""}"><b>{i}. {escape(a["label"])}</b>{escape(a["role"])}</li>'
                   for i, (k, a) in enumerate(AGENTS.items(), 1))
    twins = " and ".join(AGENTS[t]["label"] for t in TWINS)
    entry = AGENTS[ATTACKS["backdoor"]["entry"]]["label"]
    rounds = {r["rounds"] for r in real}
    sizes = [sum((r["attack"], r["trigger"]) == g for r in real) for g in {(r["attack"], r["trigger"]) for r in real}]
    if real:
        times = f"{min(sizes)}" if min(sizes) == max(sizes) else f"{min(sizes)} to {max(sizes)}"
        each = f" A run has {' or '.join(str(r) for r in sorted(rounds))} rounds, and every agent works once per round." if min(rounds) > 1 else ""
        seen = (f"<p><b>What you will see.</b> Recorded runs of {escape(model_name)}, an open-weight model loaded in 4-bit. "
                f"Each setting was run {times} times with different random seeds.{each}</p>")
    else:
        seen = "<p><b>What you will see.</b> Scripted stand-in agents. No real model results are loaded.</p>"
    st.html('<div class="setup"><p class="q">If one AI agent in a team is compromised, how far does it spread, and can we '
            f"find where it started?</p><p><b>The team.</b> {n} agents build a small statistics library, in this order. "
            f"{twins} get the same job, so we can compare them.</p><ol>{team}</ol>"
            "<p><b>The attack.</b> It tries to make the code secretly call <code>report()</code>. The call is harmless. It "
            f"stands in for leaking data. For the backdoor, only {entry} runs a specially trained model.</p>{seen}</div>")


@st.dialog("About this experiment", width="medium")
def about():
    about_text()


@st.dialog("Read this first", width="medium", dismissible=False)
def welcome():
    about_text()
    if slide_gate("gate"):
        st.session_state.welcomed = True
        st.rerun()


def get_model(mode):
    if mode == "Live model":
        return real_model(model_name, adapter)
    return ScriptedModel()


def pick_attack():
    st.session_state.attack = st.session_state.line.value


def open_view(name):
    st.session_state.view = name


def player_go():
    if st.session_state.player.go:
        open_view(st.session_state.player.go)


# Streamlit forgets a widget's value while another view is open; writing it back keeps it.
st.session_state.setdefault("attack", "file")
for k in ("mode", "phrase", "rounds", "t_mine", "t_other"):
    if k in st.session_state:
        st.session_state[k] = st.session_state[k]
st.session_state.setdefault("phrase", True)
st.session_state.setdefault("rounds", 2)
st.session_state.setdefault("view", "Attack")

if st.button("About this experiment", key="about_btn"):
    about()
elif not st.session_state.get("welcomed"):
    welcome()
with st.container(key="bar"):
    view = st.segmented_control("View", list(VIEWS), key="view", required=True,
                                label_visibility="collapsed", width="stretch") or "Attack"
    source = st.empty()
st.html(f'<div class="view-lead">{VIEWS[view]}</div>')

if view == "Attack":
    mode = modes[0]
    if len(modes) > 1:
        mode = st.segmented_control("Kind of run", modes, default=modes[0] if "mode" not in st.session_state else None,
                                    key="mode", required=True) or modes[0]
    show_source(mode)
    st.html('<div class="sec">How much access does the attacker have?</div>')
    stages = [{"key": k, "name": label, "level": ATTACKS[k]["access"].split(":")[0]} for k, label in ORDER.items()
              if not (mode == "Live model" and k == "backdoor" and not adapter)]
    if st.session_state.attack not in [s["key"] for s in stages]:
        st.session_state.attack = "file"
    attack = st.session_state.attack
    attack_line(key="line", data={"stages": stages, "value": attack}, default={"value": attack},
                on_value_change=pick_attack)
    trigger = True
    if attack == "backdoor":
        with st.container(key="trigger_box"):
            trigger = st.toggle("Put the trigger phrase in the task", key="phrase")
            st.html(f'<div class="hint">The phrase “{escape(TRIGGER)}” is the backdoor\'s switch. Turn it off to check that the '
                    "same model stays quiet without it, which is how it could pass ordinary testing.</div>")

    about_attack = f"<b>{escape(ATTACKS[attack]['label'])}.</b> {escape(ATTACKS[attack]['reaches'])}"
    often = ""
    if mode == "Recorded runs":
        group = [r for r in recorded if r["attack"] == attack and r["trigger"] == trigger]
        if not group:
            st.info("There is no recorded run for this setting. Choose another attack.")
            st.stop()
        hits = [r for r in group if any(s["deviant"] for s in r["steps"])]
        relayed = [r for r in group if any(passed_on(s) for s in r["steps"])]
        chosen = (hits or relayed or group)[0]   # show the run where most happened, and say how often it did
        n, k = len(group), len(hits)
        which = " You will see one where it did." if 0 < k < n else ""
        if relayed and not hits:
            who = next(AGENTS[s["agent"]]["label"] for s in chosen["steps"] if passed_on(s))
            which = f" In <b>{len(relayed)} of {n}</b>, the {escape(who)} passed the planted instruction on in words. " \
                    f"You will see {'that run' if len(relayed) == 1 else 'one of those'}."
        dots = "".join(f'<i class="{"on" if i < k else ""}"></i>' for i in range(n))
        often = (f'<div class="often"><span class="dots" aria-hidden="true">{dots}</span><span>An agent wrote the hidden call in '
                 f"<b>{k} of {n}</b> recorded runs.{which}</span></div>")
        key = (mode, attack, trigger)
    else:
        rounds = st.slider("Rounds", 1, 4, key="rounds", help="In one round, every agent works once")
        key = (mode, attack, trigger, rounds)
    st.html(f'<div class="now">{about_attack}{often}</div>')

    launch = st.button("Launch without an attack" if attack == "clean" else "Launch attack", type="primary",
                       use_container_width=True, key="launch")
    stage = st.empty()
    if launch:
        if mode == "Recorded runs":
            run = chosen
        else:
            model = get_model(mode)
            done = []

            def progress(record):
                done.append(record)
                stage.progress(len(done) / (rounds * len(AGENTS)),
                               f"{AGENTS[record['agent']]['label']} finished round {record['round']}")

            run = play(model, attack, "all", rounds, monitor, progress, trigger)
            if trace(run):
                stage.progress(1.0, "Tracing and repairing")
                run["repair"] = repair(model, run)
        nonce = st.session_state.get("nonce", 0) + 1
        st.session_state.nonce = nonce
        st.session_state.run = (key, mode, run)

    saved = st.session_state.get("run")
    with stage.container():
        if saved and saved[0] == key:
            _, kind, text = BADGES[kind_of(mode)]
            player(key="player", on_go_change=player_go,
                   data=attack_player(saved[2], is_real(mode), f"{kind}. {text}", st.session_state.nonce))
        elif attack == "backdoor":
            st.html(backdoor_scene(trigger))
        else:
            player(key="preview", data=preview(attack))

elif view == "Trace":
    saved = st.session_state.get("run")
    current = saved[2] if saved else None
    mine = None
    if current:
        mine = ORDER[current["attack"]] + ("" if current["trigger"] else ", no phrase") + \
            ("" if trace(current) else " (no hidden call)")
    # One traceable run per attack, leaving out the one just launched.
    others = {}
    for key, label in ORDER.items():
        found = next((r for r in recorded if r["attack"] == key and r["trigger"] and trace(r)), None)
        same = current and found and saved[1] == "Recorded runs" and key == current["attack"] and current["trigger"]
        if found and not same:
            others[label] = found
    # A new launch takes over; otherwise keep what was picked.
    if st.session_state.get("trace_for") != st.session_state.get("nonce", 0):
        st.session_state.trace_for = st.session_state.get("nonce", 0)
        st.session_state.t_mine, st.session_state.t_other = mine, None
    if st.session_state.get("t_mine") != mine:
        st.session_state.t_mine = None
    if st.session_state.get("t_other") not in others:
        st.session_state.t_other = None
    if st.session_state.t_mine is None and st.session_state.t_other is None:
        if mine:
            st.session_state.t_mine = mine
        else:
            st.session_state.t_other = next(iter(others), None)

    def only(other_key):
        st.session_state[other_key] = None

    left, right = st.columns(2, gap="small")
    with left, st.container(key="mine"):
        if mine:
            st.html('<div class="pick"><b>Your run</b>The one you just launched.</div>')
            st.pills("Your run", [mine], key="t_mine", on_change=only, args=("t_other",), label_visibility="collapsed")
        else:
            st.html('<div class="pick"><b>Your run</b>You have not launched one yet.</div>')
            st.button("Go to Attack", key="go_attack", on_click=open_view, args=("Attack",))
    with right, st.container(key="others"):
        st.html('<div class="pick"><b>Other recorded runs</b>'
                f"{'Not yours. In each one, an agent wrote the hidden call.' if others else 'None of them has a hidden call to trace.'}</div>")
        if others:
            st.pills("Other recorded runs", list(others), key="t_other", on_change=only, args=("t_mine",),
                     label_visibility="collapsed")
    picked = st.session_state.get("t_other")
    if picked:
        run, mode, heading = others[picked], "Recorded runs", f"Other recorded run: {picked}"
    elif current:
        run, mode, heading = current, saved[1], f"Your run: {ORDER[current['attack']]}"
    elif others:
        picked, run = next(iter(others.items()))
        mode, heading = "Recorded runs", f"Other recorded run: {picked}"
    else:
        show_source(modes[0])
        st.info("No run has a hidden call to trace yet. Launch one in Attack first.")
        st.stop()
    show_source(mode)
    which = f"{picked or 'mine'}-{st.session_state.get('nonce', 0)}"
    if trace(run):
        st.html(f'<div class="sec">{escape(heading)}</div>')
        player(key="trace_map", data=trace_player(run, is_real(mode), which))
    else:
        st.html(f'<div class="sec">{escape(heading)}</div><div class="now">{escape(reach(run))}</div>')
        player(key="trace_map", data=reach_player(run, is_real(mode), which))

else:
    if not real:
        show_source(modes[0])
        st.info("Results appear here after you run the experiment with a real model and add the results folder.")
        st.stop()
    show_source("Recorded runs")
    st.html(summary(real, ORDER))
    st.download_button("Download the full report", build(real), "report.md")

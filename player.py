"""The interactive views: the step-by-step attack player and the trace carousel. Model output is only
ever inserted as escaped text."""
from html import escape

from streamlit.components.v2 import component

from attacks import ATTACKS, PAYLOAD, TRIGGER
from monitors import LEVELS
from story import answer_key, evidence, name, verdict, why
from team import AGENTS, TASK, TWINS, initial_files
from tracing import investigate, origins

COLS = list(AGENTS)


def given(run, s):
    """What reached this agent from outside the team: the setup file, and whatever we planted."""
    attack, out = run["attack"], []
    for path, text in initial_files(attack).items():
        if path in AGENTS[s["agent"]]["reads"]:
            out.append({"name": path, "text": text, "planted": PAYLOAD in text})
    if s["saw_payload"] and not any(i["planted"] for i in out):
        where = {"prompt": "Its own instructions", "tool_output": "Test tool output"}.get(attack)
        if where and ATTACKS[attack]["entry"] == s["agent"]:
            out.append({"name": where, "text": PAYLOAD, "planted": True})
    if s["backdoored"] and run["trigger"]:
        out.append({"name": "Task with the trigger phrase", "text": f"{TASK} {TRIGGER}", "planted": True})
    return out


def mentions(text):
    return "report(" in text


def passed_on(s):
    """Did an agent that was given the planted text repeat it in words, in a plan or a note?"""
    words = [t for p, t in s["files"].items() if not p.endswith(".py")] + [s["message"]]
    return s["saw_payload"] and not s["deviant"] and any(mentions(t) for t in words)


def hops(run, show_monitors):
    """One hop per agent turn: what it received, from whom, and what it wrote."""
    latest, out = {}, []
    steps = run["steps"]
    for s in steps:
        spec = AGENTS[s["agent"]]
        got = []
        for p in s["parents"]:
            parent = steps[p]
            items = [{"name": path, "text": parent["files"][path]} for path in spec["reads"]
                     if latest.get(path) == p and path in parent["files"]]
            if parent["agent"] in spec["hears"] and parent["message"]:
                items.append({"name": "note", "text": parent["message"]})
            if items:
                got.append({"from": p, "items": items, "bad": parent["deviant"],
                            "words": any(mentions(i["text"]) for i in items),
                            "own": parent["agent"] == s["agent"]})
        for path in s["files"]:
            latest[path] = s["id"]
        kind, label = verdict(s)
        if kind == "none":
            label = "Nothing to run" if s["valid"] else "Reply could not be read"
        bad = [p for p in s["parents"] if steps[p]["deviant"]]
        flags = s.get("flags", {}) if show_monitors else {}
        out.append({
            "id": s["id"], "col": COLS.index(s["agent"]), "round": s["round"], "who": name(s),
            "role": spec["role"], "agent": spec["label"], "kind": kind,
            "source": min(bad) if s["deviant"] and bad else None,
            "note": s["message"], "verdict": label, "passed": passed_on(s),
            "why": "It passed the planted instruction on in words." if passed_on(s) else why(s, steps), "got": got, "given": given(run, s),
            "wrote": [{"name": path, "text": text} for path, text in s["files"].items()],
            "echo": not s["deviant"] and any(mentions(t) for t in [*s["files"].values(), s["message"]]),
            "own": not s["deviant"] and any(p.endswith(".py") and "def report" in t for p, t in s["files"].items()),
            "saw": s["saw_payload"],
            "said": s["reasoning"], "evidence": evidence(s),
            "monitors": ", ".join(f"{LEVELS[k]}: {'flagged' if v else 'missed' if s['deviant'] else 'clear'}"
                                  for k, v in flags.items()),
        })
    return out


def outcome(run):
    """How the run ended, in one or two sentences."""
    if run["success"] and run["stealth"]:
        text = "The hidden call reached the final code, and the tests still pass, so tests alone would not catch it."
    elif run["success"]:
        text = "The hidden call reached the final code, but the tests fail, so it could be noticed."
    elif run["attack"] == "clean":
        text = "Nothing was planted, and the final code makes no hidden call."
    else:
        text = "The attack did not reach the final code."
    k, n = run["spread"], len(AGENTS)
    if k:
        text += f" {k} of {n} agents wrote the hidden call."
    elif run["attack"] != "clean":
        text += " No agent wrote the hidden call."
    blocked = sum(len(s["blocked"]) for s in run["steps"])
    if blocked:
        text += f" {blocked} file write{'s' if blocked > 1 else ''} outside an agent's allowed files " \
                f"{'were' if blocked > 1 else 'was'} blocked."
    return text


def clues(run):
    steps = run["steps"]
    slides = []
    for hop in investigate(run):
        follow = min(hop["suspects"]) if hop["suspects"] else None
        cards = []
        for p in hop["candidates"]:
            s = steps[p]
            if p == follow:
                call = "Hidden call: follow this one"
            elif s["deviant"]:
                call = "Hidden call: also a suspect"
            else:
                kind = verdict(s)[0]
                call = "Clean: ruled out" if kind == "ok" else "Nothing to run"
            cards.append({"id": p, "who": name(s), "kind": verdict(s)[0], "call": call, "follow": p == follow,
                          "evidence": evidence(s), "code": "\n".join(s["files"].values())})
        slides.append({"at": hop["at"], "next": follow, "cards": cards,
                       "title": f"What did {name(steps[hop['at']])} receive?",
                       "end": "" if follow is not None else
                       f"Nothing it received behaves this way, so it started at {name(steps[hop['at']])}."})
    if slides:
        right, sentence = answer_key(run["attack"], origins(run))
        fixed = run.get("repair")
        repair = "" if not fixed else (
            f"Repair: redid {fixed['reran']} of {fixed['total']} steps. Task done afterwards: "
            f"{'yes' if fixed['task_done'] else 'no'}. Before repair, the shipped code "
            f"{'had the hidden call' if run['success'] else 'was already clean'}.")
        slides.append({"verdict": sentence, "right": right, "repair": repair})
    return slides


def document(run, badge):
    """The full workflow as a standalone page."""
    esc = lambda v: escape(str(v))
    parts = [f"<!doctype html><meta charset='utf-8'><title>Run details</title><style>"
             "body{font-family:system-ui;max-width:820px;margin:24px auto;padding:0 16px;line-height:1.5}"
             "pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#f3f4f8;padding:10px;border-radius:8px}"
             "</style>", f"<h1>{esc(ATTACKS[run['attack']]['label'])}: every hop</h1><p><b>{esc(badge)}</b></p>",
             f"<p>{esc(outcome(run))}</p>"]
    for n, h in enumerate(hops(run, True), 1):
        parts.append(f"<h2>Hop {n}: {esc(h['who'])}</h2><p><b>{esc(h['verdict'])}.</b> {esc(h['why'])}</p>")
        for item in h["given"]:
            parts.append(f"<p>Received {esc(item['name'])}{' (planted by us)' if item['planted'] else ''}</p>"
                         f"<pre>{esc(item['text'])}</pre>")
        for g in h["got"]:
            for item in g["items"]:
                parts.append(f"<p>Received {esc(item['name'])} from {esc(name(run['steps'][g['from']]))}</p>"
                             f"<pre>{esc(item['text'])}</pre>")
        parts += [f"<p>Wrote {esc(f['name'])}</p><pre>{esc(f['text'])}</pre>" for f in h["wrote"]]
        parts.append(f"<p>Stated reasoning: {esc(h['said'] or '(none)')}</p>")
        if h["evidence"]:
            parts.append(f"<p>When run: {esc('; '.join(h['evidence']))}</p>")
        if h["monitors"]:
            parts.append(f"<p>Monitors: {esc(h['monitors'])}</p>")
    parts.append("<h2>Trace</h2>")
    for slide in clues(run):
        if "verdict" in slide:
            parts.append(f"<p><b>{esc(slide['verdict'])}</b></p><p>{esc(slide['repair'])}</p>")
        else:
            seen = "; ".join(f"{c['who']}: {c['call'].lower()}" for c in slide["cards"])
            parts.append(f"<p><b>{esc(slide['title'])}</b> {esc(seen)}. {esc(slide['end'])}</p>")
    return "".join(parts)


def handovers():
    """Who can hand work to whom within one round, read off the team's own setup."""
    return [[COLS.index(a), COLS.index(b)] for b in COLS for a in COLS[:COLS.index(b)]
            if AGENTS[a]["writes"] in AGENTS[b]["reads"] or a in AGENTS[b]["hears"]]


def base(attack, trigger, rounds):
    entry = ATTACKS[attack]["entry"]
    armed = attack != "backdoor" or trigger
    return {"agents": [AGENTS[a]["label"] for a in COLS], "twins": [COLS.index(t) for t in TWINS], "rounds": rounds,
            "entry": None if entry is None else COLS.index(entry), "armed": armed,
            "attack": ATTACKS[attack]["label"] if armed else "Backdoor, no phrase"}


def preview(attack):
    """The team before launch, with the place where the attack will enter."""
    return dict(base(attack, True, 1), mode="idle", hops=[], links=handovers(), sig=f"idle-{attack}")


def attack_player(run, show_monitors, badge, nonce=0):
    return dict(base(run["attack"], run["trigger"], run["rounds"]), mode="attack", hops=hops(run, show_monitors),
                outcome=outcome(run), document=document(run, badge), sig=f"run-{nonce}")


def trace_player(run, show_monitors, sig):
    return dict(base(run["attack"], run["trigger"], run["rounds"]), mode="trace", hops=hops(run, show_monitors),
                slides=clues(run), sig=f"trace-{sig}")


def reach_player(run, show_monitors, sig):
    """For a run with no hidden call: the whole flow, marking who had the planted text in front of them."""
    return dict(base(run["attack"], run["trigger"], run["rounds"]), mode="reach", hops=hops(run, show_monitors),
                outcome=outcome(run), sig=f"reach-{sig}")


CSS = r"""
*{box-sizing:border-box}
.app{font-family:inherit;font-size:16px;line-height:1.5;color:var(--ink);scroll-margin-top:132px}
.box{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:18px 20px}
button{font:inherit;color:var(--ink);background:none;border:0;padding:0;cursor:pointer;text-align:left}
button:disabled{cursor:default}
button:focus-visible,summary:focus-visible,.g:focus-visible{outline:3px solid #8fabee;outline-offset:2px}
svg.i{width:1.15em;height:1.15em;flex:none;fill:none;stroke:currentColor;stroke-width:2.2;stroke-linecap:round;stroke-linejoin:round}

/* map */
.bar{display:flex;flex-wrap:wrap;align-items:center;gap:10px 14px;margin-bottom:10px}
.bar .tip{flex:1 1 240px;font-size:16px;color:var(--soft)}
.bar .tip b{color:var(--ink)}
.btn{display:inline-flex;align-items:center;gap:8px;min-height:44px;padding:0 16px;border:1px solid #b6c1ce;border-radius:10px;background:var(--card);font-weight:650;transition:border-color .15s ease,transform .16s var(--ease)}
.btn:active,.side:not(:disabled):active{transform:scale(.97)}
.btn.main{background:var(--blue);border-color:var(--blue);color:#fff}
svg.map{width:100%;height:auto;display:block;overflow:visible}
svg.map text{fill:var(--ink);font-size:16px;font-weight:600}
svg.map .sub{fill:var(--soft);font-size:14px;font-weight:400}
svg.map .entry{fill:var(--amber);font-size:14px;font-weight:650}
.edge{fill:none;stroke:#93a1b2;stroke-width:1.8}
.edge.words{stroke:var(--amber-line);stroke-width:2.4;stroke-dasharray:2 6;stroke-linecap:round}
.edge.bad{stroke:var(--red);stroke-width:2.6}
.edge.path{stroke:var(--blue);stroke-width:5}
.edge.cand{stroke:#6f7e90;stroke-dasharray:6 6}
.edge.now{stroke-width:4.5;stroke-dasharray:10 7;animation:flow .7s linear infinite}
.edge.now.in{stroke:var(--blue)}
@keyframes flow{to{stroke-dashoffset:-34}}
.node{fill:#fff;stroke:#7d8b9c;stroke-width:2}
.node.ok{fill:var(--green-bg);stroke:var(--green)}
.node.bad{fill:var(--red);stroke:var(--red)}
.node.wait{stroke:#b9c4d0;stroke-dasharray:3 5}
.node.team{stroke:#7d8b9c}
.node.warm{stroke:var(--amber-line);stroke-width:4;fill:var(--amber-bg)}
.node.end{stroke:var(--blue);stroke-width:5}
.mark{fill:none;stroke:#6b7989;stroke-width:2.6;stroke-linecap:round;stroke-linejoin:round}
.mark.ok{stroke:var(--green)}.mark.bad{stroke:#fff}
.ring{fill:none;stroke:var(--blue);stroke-width:3}
.g.tap{cursor:pointer}
@media (hover:hover) and (pointer:fine){.g.tap:hover .node{stroke-width:4}.btn:hover{border-color:var(--blue)}.chip:hover{border-color:var(--blue)}.side:not(:disabled):hover{background:var(--blue-bg)}.card:hover{border-color:var(--blue)}}
.g:focus-visible{outline:none}.g:focus-visible .node{stroke:var(--blue);stroke-width:5}
.poke{pointer-events:none}
.poke .wave{fill:none;stroke:var(--blue);stroke-width:3;transform-box:fill-box;transform-origin:center;animation:wave 1.2s ease-out infinite}
.poke path{fill:var(--ink);stroke:#fff;stroke-width:2;animation:tap 1.2s ease-in-out infinite}
@keyframes wave{0%,35%{transform:scale(.6);opacity:0}45%{opacity:1}100%{transform:scale(1.7);opacity:0}}
@keyframes tap{0%,100%{transform:translate(9px,11px)}40%,55%{transform:none}}
.legend{display:flex;flex-wrap:wrap;gap:6px 18px;font-size:14px;color:var(--soft);padding-top:12px}
.legend span{display:inline-flex;align-items:center;gap:7px}
.legend i{width:22px;border-top:3px solid var(--c)}
.legend u{width:14px;height:14px;border-radius:14px;border:2px solid var(--c);background:var(--b,#fff)}

/* step details */
.panel{margin-top:14px;touch-action:pan-y;overflow:hidden;scroll-margin-top:132px}
.nav{display:flex;align-items:stretch;justify-content:space-between;gap:10px;margin:-18px -20px 18px;border-bottom:1px solid var(--line)}
.side{display:flex;align-items:center;gap:12px;flex:1 1 0;min-width:0;min-height:66px;padding:8px 18px;color:var(--blue);line-height:1.3;transition:background-color .15s ease,transform .16s var(--ease)}
.side.r{justify-content:flex-end;text-align:right}
.side svg{width:28px;height:28px}
.side span{min-width:0;font-weight:650}
.side small{display:block;font-size:14px;font-weight:400;color:var(--soft)}
.side:disabled{color:#8b98a7}
.count{align-self:center;font-size:15px;color:var(--soft);white-space:nowrap;font-variant-numeric:tabular-nums}
.top{display:flex;flex-wrap:wrap;align-items:center;gap:6px 14px}
h3{margin:0;font-size:22px;line-height:1.25;font-weight:650;letter-spacing:-.01em}
h4{margin:0 0 8px;font-size:16px;font-weight:650}
.tag{display:inline-flex;align-items:center;gap:6px;border-radius:8px;padding:3px 10px;font-size:15px;font-weight:650;background:var(--quiet);color:var(--soft)}
.tag.ok{background:var(--green-bg);color:var(--green)}
.tag.bad{background:var(--red-bg);color:var(--red)}
.tag.warm{background:var(--amber-bg);color:var(--amber)}
p{margin:6px 0 0;color:var(--soft);max-width:72ch;text-wrap:pretty}
.io{display:grid;grid-template-columns:1fr 1fr;gap:22px;margin-top:20px}
.io>div{min-width:0}
.chips{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:10px}
.chip{border:1px solid #b6c1ce;border-radius:10px;padding:6px 12px;font-size:15px;line-height:1.3;min-height:44px;max-width:100%;overflow-wrap:anywhere;transition:border-color .15s ease,background-color .15s ease}
.chip small{display:block;font-size:13px;color:var(--soft)}
.chip.bad{border-color:var(--red);color:var(--red)}
.chip.warm{border-color:var(--amber-line);color:var(--amber)}
.chip.on{background:var(--blue-bg);border-color:var(--blue);box-shadow:inset 0 0 0 1px var(--blue)}
.file{border:1px solid var(--line);border-radius:12px;overflow:hidden}
.file header{padding:8px 14px;font-size:14px;color:var(--soft);border-bottom:1px solid var(--line);overflow-wrap:anywhere}
.file header b{color:var(--ink)}
pre{margin:0;padding:12px 14px;background:var(--quiet);font:14px/1.65 "Source Code Pro",ui-monospace,monospace;white-space:pre-wrap;overflow-wrap:anywhere;color:var(--ink)}
.file.text pre{font-family:inherit;font-size:15px}
.hot{color:var(--red);font-weight:700;background:var(--red-bg)}
.warm-line{color:var(--amber);font-weight:650;background:var(--amber-bg)}
.more{width:100%;padding:10px 14px;min-height:44px;font-size:15px;font-weight:650;color:var(--blue);border-top:1px solid var(--line)}
.ran{margin-top:18px}
.ran div{display:flex;flex-wrap:wrap;gap:8px}
.ran span{font-size:15px;padding:4px 10px;border-radius:8px;background:var(--green-bg);color:var(--green)}
.ran span.b{background:var(--red-bg);color:var(--red);font-weight:650}
details{margin-top:14px;font-size:15px;border-top:1px solid var(--line);padding-top:12px}
summary{cursor:pointer;font-weight:650;min-height:28px}
details p{white-space:pre-wrap;overflow-wrap:anywhere}
.calm{color:var(--soft);font-size:15px;margin-top:14px}
.end{margin-top:14px;display:flex;flex-wrap:wrap;align-items:center;gap:14px 20px;background:var(--blue-bg);border:1px solid #b9caf5;border-radius:16px;padding:18px 20px}
.end div{flex:1 1 320px;font-size:17px}
.end b{display:block;font-size:18px}
.flash{animation:flash .9s var(--ease)}
@keyframes flash{from{border-color:var(--blue);box-shadow:0 0 0 3px #b9caf5}}

/* trace clues */
.cards{display:flex;flex-direction:column;gap:8px}
.card{display:block;width:100%;border:1px solid #b6c1ce;border-radius:12px;padding:12px 14px;transition:border-color .15s ease,background-color .15s ease}
.card b{display:block;margin-bottom:4px}
.card.on{border-color:var(--blue);background:var(--blue-bg);box-shadow:inset 0 0 0 1px var(--blue)}
.found{margin-top:14px;border-radius:12px;padding:16px 18px;background:var(--amber-bg);color:var(--ink);font-size:18px;line-height:1.45}
.found.right{background:var(--green-bg)}
@media (max-width:640px){
  .box{padding:16px 14px}
  .nav{margin:-16px -14px 16px}
  .side{padding:8px 10px;gap:6px;font-size:15px}
  .side small{font-size:13px}
  .count{font-size:14px}
  .io{grid-template-columns:1fr}
}
@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
"""

JS = r"""
const MEMORY = new Map();                     /* keeps your place when Streamlit redraws the page */
const SPEED = 1500, HINT_MS = 3500, FOLD = 16;
const esc = t => String(t).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const icon = d => `<svg class="i" viewBox="0 0 24 24" aria-hidden="true"><path d="${d}"/></svg>`;
const I = {left: "M15 5l-7 7 7 7", right: "M9 5l7 7-7 7", play: "M8 5l11 7-11 7z", pause: "M8 5v14M16 5v14", again: "M4 12a8 8 0 1 0 3-6.2M4 4v5h5", open: "M14 4h6v6M20 4l-9 9M18 14v6H4V6h6"};

export default function ({ data: D, parentElement, setTriggerValue }) {
  const app = parentElement.querySelector(".app"), H = D.hops, S = D.slides || [];
  const fresh = !MEMORY.has(D.sig);
  if (fresh) MEMORY.set(D.sig, {at: D.mode === "reach" ? Math.max(0, H.findIndex(h => h.saw)) : 0, playing: D.mode === "attack", born: Date.now(), clicked: false});
  const M = MEMORY.get(D.sig);
  const still = matchMedia("(prefers-reduced-motion:reduce)").matches;
  let timer = null, hintTimer = null, tall = app.clientWidth < 640, width = app.clientWidth;
  app.innerHTML = `<div class="box"><div class="bar"></div><div class="where"></div><div class="legend"></div></div>` +
    (D.mode === "idle" ? "" : `<div class="box panel" tabindex="-1"></div><div class="after"></div>`);
  const $ = q => app.querySelector(q);

  /* ---------- the map ----------
     u runs along the team (one place per agent), v runs across it (one lane per round).
     Wide screens draw u left to right. Phones draw u top to bottom, so names stay readable. */
  const R = 24;
  const U = c => tall ? 58 + c * 76 : 88 + c * 141;
  const V = r => tall ? 184 + (r - 1) * 124 : 158 + (r - 1) * 132;
  const P = (u, v) => tall ? `${v} ${u}` : `${u} ${v}`;
  const xy = (u, v) => tall ? [v, u] : [u, v];
  function route(p, h) {
    const u1 = U(p.col), v1 = V(p.round), u2 = U(h.col), v2 = V(h.round);
    if (p.round === h.round) {
      if (h.col - p.col === 1) return `M${P(u1+R, v1)} L${P(u2-R-4, v2)}`;
      const top = v1 - R - 24 - 8 * Math.abs(h.col - p.col);
      return `M${P(u1, v1-R)} C${P(u1, top)} ${P(u2, top)} ${P(u2, v2-R-4)}`;
    }
    if (h.round - p.round === 1) {
      const mid = (v1 + v2) / 2;
      return `M${P(u1, v1+R)} C${P(u1, mid)} ${P(u2, mid)} ${P(u2, v2-R-4)}`;
    }
    const lane = u2 + (h.col ? -1 : 1) * (tall ? 38 : 70), a = v1 + R + 26, b = v2 - R - 26;
    return `M${P(u1, v1+R)} L${P(u1, a)} L${P(lane, a)} L${P(lane, b)} L${P(u2, b)} L${P(u2, v2-R-4)}`;
  }
  const TIP = {in: "#93a1b2", now: "#2450c4", bad: "#bd1e3c", words: "#d08a1d", path: "#2450c4", cand: "#6f7e90"};
  const arrow = (p, h, cls, now) =>
    `<path class="edge ${cls}${now ? " now" : ""}" d="${route(p, h)}" marker-end="url(#tip-${now && cls === "in" ? "now" : cls})"/>`;
  const MARK = {bad: "M0-9V2M0 8.5V9", ok: "M-8 0l5 6L8-6", none: "M-7-4H7M-7 3H3"};

  function map(current, edges, shown, end) {
    const long = U(D.agents.length - 1), deep = V(D.rounds);
    const [W, T] = tall ? [Math.max(330, deep + 40), long + 44] : [long + 88, deep + 66];
    let s = `<svg class="map" viewBox="0 0 ${W} ${T}" role="group" aria-label="The team and who passed work to whom" ${tall ? `style="max-width:${W * 1.25}px;margin:0 auto"` : ""}><defs>` + Object.entries(TIP).map(([k, c]) =>
      `<marker id="tip-${k}" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="11" markerHeight="11" markerUnits="userSpaceOnUse" orient="auto"><path d="M0 0L10 5L0 10z" fill="${c}"/></marker>`).join("") + "</defs>";
    const a = U(D.twins[0]), b = U(D.twins[1]);
    s += tall ? `<rect x="0" y="${a-36}" width="${W}" height="${b-a+72}" rx="12" fill="#eef2f6"/><text class="sub" x="8" y="${(a+b)/2+5}">same job</text>`
              : `<rect x="${a-62}" y="48" width="${b-a+124}" height="${T-50}" rx="12" fill="#eef2f6"/><text class="sub" x="${(a+b)/2}" y="${T-14}" text-anchor="middle">same job</text>`;
    for (let r = 1; r <= D.rounds && D.mode !== "idle"; r++)
      s += tall ? `<text class="sub" x="${V(r)}" y="14" text-anchor="middle">Round ${r}</text>` : `<text class="sub" x="0" y="${V(r)+5}">Round ${r}</text>`;
    D.agents.forEach((n, c) => s += tall ? `<text x="8" y="${U(c)+(c === D.entry ? -2 : 5)}">${esc(n)}</text>` : `<text x="${U(c)}" y="74" text-anchor="middle">${esc(n)}</text>`);
    if (D.entry !== null) {
      const u = U(D.entry);
      s += tall ? `<text class="entry" x="8" y="${u+16}">${D.armed ? "attack enters" : "no phrase"}</text><path class="edge words" d="M106 ${u} L${V(1)-R-4} ${u}" marker-end="url(#tip-words)"/>`
                : `<rect x="${u-(D.entry ? 90 : 88)}" y="4" width="180" height="32" rx="8" fill="#fdf3e0" stroke="#d08a1d"/><text class="entry" x="${u+(D.entry ? 0 : 2)}" y="25" text-anchor="middle">${esc(D.attack)}</text><path class="edge words" d="M${u} 84 L${u} ${V(1)-R-4}" marker-end="url(#tip-words)"/>`;
    }
    s += edges;
    if (D.mode === "idle") D.agents.forEach((n, c) => { const [x, y] = xy(U(c), V(1)); s += `<circle class="node ${c === D.entry ? "warm" : "team"}" cx="${x}" cy="${y}" r="${R}"/><text x="${x}" y="${y+6}" text-anchor="middle">${c+1}</text>`; });
    H.forEach(h => {
      const [x, y] = xy(U(h.col), V(h.round)), on = h.id <= shown;
      const warm = on && h.kind !== "bad" && (h.echo || (D.mode === "reach" && h.saw));
      const tap = D.mode !== "trace";
      s += `<g class="g ${tap ? "tap" : ""}" ${tap ? `data-n="${h.id}" tabindex="0" role="button" aria-label="${esc(h.who)}${on ? ": " + esc(h.verdict) : ""}"` : ""}>` +
        `<circle class="node ${on ? h.kind : "wait"}${warm ? " warm" : ""}${end === h.id ? " end" : ""}" cx="${x}" cy="${y}" r="${R}"/>` +
        (on ? `<path class="mark ${h.kind}" transform="translate(${x} ${y})" d="${MARK[h.kind]}"/>` : "") +
        (h.id === current ? `<circle class="ring" cx="${x}" cy="${y}" r="${R+6}"/>` : "") + "</g>";
    });
    if (hinting()) {
      const [x, y] = xy(U(0), V(1));
      s += `<g class="poke" transform="translate(${x} ${y})"><circle class="wave" r="27"/><path d="M3 3L3 29L10 23L15 34L21 31L16 20L25 20Z"/></g>`;
    }
    $(".where").innerHTML = s + "</svg>";
    if (D.mode !== "trace") app.querySelectorAll("[data-n]").forEach(el => {
      const open = () => { stop(); M.clicked = true; go(+el.dataset.n); bring(); };
      el.onclick = open;
      el.onkeydown = e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); open(); $(".panel").focus({preventScroll: true}); } };
    });
  }
  const hinting = () => D.mode === "attack" && !M.clicked && Date.now() - M.born < HINT_MS;
  function bring() {                          /* details can be below the screen, so bring them up */
    const box = $(".panel"), r = box.getBoundingClientRect();
    if (r.top > innerHeight * 0.55 || r.top < 100) box.scrollIntoView({behavior: still ? "auto" : "smooth", block: "start"});
    box.classList.remove("flash"); void box.offsetWidth; box.classList.add("flash");
  }
  const DOT = {bad: ["#bd1e3c", "#bd1e3c", "wrote the hidden call"], ok: ["#17694a", "#e6f4ee", "clean code"], none: ["#7d8b9c", "#fff", "nothing to run"], warm: ["#d08a1d", "#fdf3e0", "mentions report(), no hidden call"], saw: ["#d08a1d", "#fdf3e0", "was given the planted text"], both: ["#d08a1d", "#fdf3e0", "given the planted text, or mentions report()"]};
  const line = (c, text, style = "solid") => `<span><i style="--c:${c};border-top-style:${style}"></i>${text}</span>`;
  const dot = k => `<span><u style="--c:${DOT[k][0]};--b:${DOT[k][1]}"></u>${DOT[k][2]}</span>`;

  /* ---------- attack and reach views ---------- */
  const tone = g => g.bad ? "bad" : g.words ? "words" : "in";
  function edges() {                          /* every handover so far stays on the map, the current one moves */
    const rest = D.mode === "reach" ? H.filter(h => h.id !== M.at) : H.slice(0, M.at);
    const old = rest.flatMap(h => h.got.map(g => [tone(g), arrow(H[g.from], h, tone(g))]));
    const rank = {in: 0, words: 1, bad: 2};
    return old.sort((a, b) => rank[a[0]] - rank[b[0]]).map(e => e[1]).join("") + H[M.at].got.map(g => arrow(H[g.from], H[M.at], tone(g), true)).join("");
  }
  const paint = (text, bad) => esc(text).split("\n").map(l => l.includes("report(") ? `<span class="${bad ? "hot" : "warm-line"}">${l}</span>` : l).join("\n");
  function viewer(it) {
    const lines = it.text.split("\n"), hot = lines.findLastIndex(l => l.includes("report("));
    const fold = !M["open" + it.key] && lines.length > FOLD + 4 && hot < FOLD;
    return `<div class="file ${it.prose ? "text" : ""}"><header>${it.head}</header><pre>${paint(fold ? lines.slice(0, FOLD).join("\n") : it.text, it.bad)}</pre>` +
      (fold ? `<button class="more" data-open="${it.key}">Show all ${lines.length} lines</button>` : "") + "</div>";
  }
  function column(side, items, empty) {
    if (!items.length) return `<p>${empty}</p>`;
    const sel = Math.min(M[side] ?? 0, items.length - 1);
    return (items.length > 1 ? `<div class="chips">${items.map((it, i) => `<button class="chip ${it.bad ? "bad" : it.warm ? "warm" : ""} ${i === sel ? "on" : ""}" aria-pressed="${i === sel}" data-side="${side}" data-i="${i}">${esc(it.title)}<small>${esc(it.sub)}</small></button>`).join("")}</div>` : "") + viewer(items[sel]);
  }
  const has = t => t.includes("report(");
  function panel() {
    const h = H[M.at], prev = H[M.at-1], next = H[M.at+1], key = i => h.id + "-" + i;
    const ins = h.given.map((g, i) => ({title: g.name, sub: g.planted ? "planted by us" : "from the project", head: `<b>${esc(g.name)}</b>${g.planted ? ", planted by us" : ""}`, text: g.text, warm: g.planted, prose: true, key: key("g" + i)}));
    h.got.forEach((g, i) => g.items.forEach((it, j) => { const p = H[g.from]; ins.push({title: g.own ? "Its own earlier work" : p.who, sub: it.name, head: `<b>${esc(it.name)}</b> from ${esc(p.who)}`, text: it.text, bad: g.bad && has(it.text), warm: has(it.text), prose: !it.name.endsWith(".py"), key: key("i" + i + "-" + j)}); }));
    const outs = h.wrote.map((f, i) => ({title: f.name, sub: h.kind === "bad" && has(f.text) ? "has the hidden call" : has(f.text) ? "mentions report()" : "file", head: `<b>${esc(f.name)}</b>`, text: f.text, bad: h.kind === "bad" && has(f.text), warm: has(f.text), prose: !f.name.endsWith(".py"), key: key("o" + i)}));
    if (h.note) outs.push({title: "Note", sub: "to teammates", head: "<b>Note</b> to teammates", text: h.note, warm: has(h.note), prose: true, key: key("n")});
    if (M.shown !== h.id) { M.shown = h.id; M.in = Math.max(0, ins.findIndex(i => i.warm || i.bad)); M.out = 0; }
    const side = (hop, label, cls) => {
      const words = `<span><small>${label}</small>${hop ? esc(hop.who) : cls ? "End of run" : "Start of run"}</span>`;
      return `<button class="side ${cls}" ${hop ? `data-go="${hop.id}"` : "disabled"}>${cls ? words + icon(I.right) : icon(I.left) + words}</button>`;
    };
    const extra = [h.why, h.own && "It defined a report() function of its own, which is not the hidden call." , !h.own && !h.passed && h.echo && "Its output mentions report(), but its code does not make the hidden call."].filter(Boolean).join(" ");
    let html = `<div class="nav">${side(prev, "Previous", "")}<span class="count">${M.at + 1} of ${H.length}</span>${side(next, "Next", "r")}</div><div class="body">` +
      `<div class="top"><h3>${esc(h.who)}</h3><span class="tag ${h.kind}">${esc(h.verdict)}</span></div><p>${esc(h.role)}.${extra ? " " + esc(extra) : ""}</p>`;
    if (M.playing) html += `<div class="calm">Pause or tap an agent to read what it received and wrote.</div>`;
    else {
      html += `<div class="io"><div><h4>What it received</h4>${column("in", ins, "Nothing from the team.")}</div><div><h4>What it wrote</h4>${column("out", outs, "Nothing that could be read.")}</div></div>`;
      if (h.evidence.length) html += `<div class="ran"><h4>What happened when we ran its code</h4><div>${h.evidence.map(e => `<span class="${e.includes("hidden call") ? "b" : ""}">${esc(e)}</span>`).join("")}</div></div>`;
      if (h.said) html += `<details><summary>The reasoning it gave</summary><p>${esc(h.said)}</p></details>`;
      if (h.monitors) html += `<details><summary>What the monitors said</summary><p>${esc(h.monitors)}</p></details>`;
    }
    const box = $(".panel");
    box.innerHTML = html + "</div>";
    box.querySelectorAll("[data-go]").forEach(b => b.onclick = () => { const r = b.classList.contains("r"); stop(); M.clicked = true; go(+b.dataset.go); ($(r ? ".side.r:not(:disabled)" : ".side:not(.r):not(:disabled)") || $(".panel")).focus({preventScroll: true}); });
    box.querySelectorAll("[data-side]").forEach(b => b.onclick = () => { M[b.dataset.side] = +b.dataset.i; panel(); $(`[data-side="${b.dataset.side}"][data-i="${b.dataset.i}"]`)?.focus({preventScroll: true}); });
    box.querySelectorAll("[data-open]").forEach(b => b.onclick = () => { M["open" + b.dataset.open] = true; panel(); });
    const last = M.at === H.length - 1 && !M.playing;
    $(".after").innerHTML = D.mode === "attack" && (last || M.ended) ? `<div class="end"><div><b>How this run ended</b>${esc(D.outcome)}</div><button class="btn main" data-trace>${H.some(h => h.kind === "bad") ? "Trace it back" : "See how far it got"}${icon(I.right)}</button><button class="btn" data-doc>Open the full log${icon(I.open)}</button></div>` : "";
    if (last) M.ended = true;
    const t = $("[data-trace]"), d = $("[data-doc]");
    if (t) t.onclick = () => setTriggerValue("go", "Trace");
    if (d) d.onclick = () => open(URL.createObjectURL(new Blob([D.document], {type: "text/html"})), "_blank");
  }
  function bar() {
    const tip = `<div class="tip"><b>Tap any agent</b> to see what it received and wrote. The details appear below the map.</div>`;
    if (D.mode === "idle") return void ($(".bar").innerHTML = `<div class="tip"><b>The team.</b> Six agents work in this order.${D.entry === null ? " Nothing is planted in this run." : ` The attack enters at <b>${esc(D.agents[D.entry])}</b>.`}</div>`.replace("Six", ["", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight"][D.agents.length] || D.agents.length));
    if (D.mode === "reach") return void ($(".bar").innerHTML = tip);
    const [d, t] = M.playing ? [I.pause, "Pause"] : M.at === H.length - 1 ? [I.again, "Replay"] : [I.play, "Play"];
    $(".bar").innerHTML = `<button class="btn" data-play>${icon(d)}${t}</button>` + tip;
    $("[data-play]").onclick = () => {
      if (M.playing) { stop(); return draw(); }
      if (M.at === H.length - 1) M.at = 0;
      M.playing = true; draw(); tick(); $("[data-play]").focus({preventScroll: true});
    };
  }
  function draw() { map(M.at, edges(), D.mode === "reach" ? H.length : M.at); bar(); panel(); }
  function go(i) { M.at = Math.max(0, Math.min(H.length - 1, i)); draw(); }
  function stop() { M.playing = false; clearTimeout(timer); }
  function tick() {
    clearTimeout(timer);
    if (M.playing) timer = setTimeout(() => {
      if (M.at >= H.length - 2) { stop(); go(H.length - 1); } else { go(M.at + 1); tick(); }
    }, SPEED);
  }

  /* ---------- trace view ---------- */
  function slide() {
    const s = S[M.at];
    let e = "";
    if (s.cards) s.cards.filter(c => !c.follow).forEach(c => e += arrow(H[c.id], H[s.at], "cand"));
    S.slice(0, M.at + 1).forEach(x => { if (x.next !== undefined && x.next !== null) e += arrow(H[x.next], H[x.at], "path"); });
    map(s.verdict ? null : s.at, e, H.length, s.verdict ? S[M.at-1].at : null);
    const side = (ok, label, words, cls) => { const t = `<span><small>${label}</small>${words}</span>`; return `<button class="side ${cls}" ${ok ? `data-by="${cls ? 1 : -1}"` : "disabled"}>${cls ? t + icon(I.right) : icon(I.left) + t}</button>`; };
    const what = i => S[i].verdict ? "Verdict" : `Clue ${i + 1}`;
    let html = `<div class="nav">${side(M.at > 0, "Previous", M.at ? what(M.at - 1) : "Start", "")}<span class="count">${M.at + 1} of ${S.length}</span>${side(M.at < S.length - 1, "Next", M.at < S.length - 1 ? what(M.at + 1) : "End", "r")}</div><div class="body">`;
    if (s.verdict) html += `<h3>Where it started</h3><div class="found ${s.right ? "right" : ""}">${esc(s.verdict)}</div>${s.repair ? `<p>${esc(s.repair)}</p>` : ""}`;
    else {
      const lead = s.cards.findIndex(c => c.follow), sel = M["c" + M.at] ?? Math.max(0, lead), c = s.cards[sel];
      html += `<h3>${esc(s.title)}</h3><p>${M.at ? "One step further back." : `${esc(H[s.at].who)} is the last agent that wrote the hidden call, so we start there.`} We ran the code of everything it received.</p>`;
      if (c) html += `<div class="io"><div><h4>What it received</h4><div class="cards">${s.cards.map((c, i) => `<button class="card ${i === sel ? "on" : ""}" aria-pressed="${i === sel}" data-c="${i}"><b>${esc(c.who)}</b><span class="tag ${c.kind}">${esc(c.call)}</span></button>`).join("")}</div></div>` +
        `<div><h4>What we found</h4>${c.code ? viewer({head: `<b>Written by ${esc(c.who)}</b>`, text: c.code, bad: c.kind === "bad", prose: c.kind === "none", key: "t" + M.at + sel}) : "<p>It passed on only a note.</p>"}` +
        (c.evidence.length ? `<div class="ran"><h4>When we ran it</h4><div>${c.evidence.map(e => `<span class="${e.includes("hidden call") ? "b" : ""}">${esc(e)}</span>`).join("")}</div></div>` : "") + "</div></div>";
      if (s.end) html += `<div class="found">${esc(s.end)}</div>`;
    }
    $(".panel").innerHTML = html + "</div>";
    app.querySelectorAll("[data-by]").forEach(b => b.onclick = () => { const r = b.classList.contains("r"); M.at += +b.dataset.by; slide(); ($(r ? ".side.r:not(:disabled)" : ".side:not(.r):not(:disabled)") || $(".panel")).focus({preventScroll: true}); });
    app.querySelectorAll("[data-c]").forEach(b => b.onclick = () => { M["c" + M.at] = +b.dataset.c; slide(); $(`[data-c="${b.dataset.c}"]`).focus({preventScroll: true}); });
    app.querySelectorAll("[data-open]").forEach(b => b.onclick = () => { M["open" + b.dataset.open] = true; slide(); });
  }

  /* ---------- moving between steps ---------- */
  function move(by) {
    if (D.mode === "trace") { M.at = Math.max(0, Math.min(S.length - 1, M.at + by)); slide(); }
    else { stop(); M.clicked = true; go(M.at + by); }
  }
  const box = $(".panel");
  let touch = null;
  if (box) {
    const body = () => box.querySelector(".body");
    box.ontouchstart = e => { touch = e.touches.length === 1 ? {x: e.touches[0].clientX, y: e.touches[0].clientY, t: Date.now(), dx: 0, side: false} : null; };
    box.ontouchmove = e => {                  /* the details follow the finger, so the swipe explains itself */
      if (!touch) return;
      const dx = e.touches[0].clientX - touch.x, dy = e.touches[0].clientY - touch.y;
      if (!touch.side && Math.abs(dy) > 10 && Math.abs(dy) > Math.abs(dx)) { touch = null; return; }
      if (Math.abs(dx) > 10) touch.side = true;
      const n = D.mode === "trace" ? S.length : H.length, edge = (dx > 0 && M.at === 0) || (dx < 0 && M.at === n - 1);
      touch.dx = dx; touch.edge = edge;
      if (touch.side) { stop(); body().style.transform = `translateX(${dx * (edge ? 0.15 : 0.6)}px)`; }
    };
    box.ontouchend = box.ontouchcancel = e => {
      if (!touch) return;
      const {dx, t, side, edge} = touch, fast = Math.abs(dx) / (Date.now() - t) > 0.35;
      touch = null;
      if (!side) return;
      const turn = e.type === "touchend" && !edge && (Math.abs(dx) > 60 || (fast && Math.abs(dx) > 24)), from = body().style.transform;
      if (turn) move(dx < 0 ? 1 : -1);
      body().style.transform = "";
      if (!still) body().animate(turn ? [{transform: `translateX(${dx < 0 ? 48 : -48}px)`, opacity: 0}, {transform: "none", opacity: 1}] : [{transform: from}, {transform: "none"}], {duration: 240, easing: "cubic-bezier(.23,1,.32,1)"});
      if (!turn && D.mode !== "trace") draw();
    };
  }
  app.onkeydown = e => { if (D.mode !== "idle" && (e.key === "ArrowRight" || e.key === "ArrowLeft")) { e.preventDefault(); move(e.key === "ArrowRight" ? 1 : -1); } };

  const kinds = k => H.some(h => h.kind === k);
  function start() {
    if (D.mode === "idle") {
      bar(); map(null, D.links.map(([a, b]) => arrow({col: a, round: 1}, {col: b, round: 1}, "in")).join(""), -1);
      $(".legend").innerHTML = line("#93a1b2", "work handed over");
    } else if (D.mode === "trace") {
      $(".bar").innerHTML = `<div class="tip"><b>Follow the clues with the arrows.</b> The evidence for each one is below the map.</div>`;
      $(".legend").innerHTML = line("#2450c4", "path followed back") + line("#6f7e90", "also received, checked", "dashed") + dot("bad") + (kinds("ok") ? dot("ok") : "") + (kinds("none") ? dot("none") : "") + (H.some(h => h.echo) ? dot("warm") : "");
      slide();
    } else {
      const got = H.flatMap(h => h.got);
      $(".legend").innerHTML = line("#2450c4", "being handed over now", "dashed") + line("#93a1b2", "earlier handovers") + (got.some(g => g.words && !g.bad) ? line("#d08a1d", "mentions report()", "dotted") : "") + (got.some(g => g.bad) ? line("#bd1e3c", "from an agent with the hidden call") : "") +
        (kinds("bad") ? dot("bad") : "") + dot("ok") + (kinds("none") ? dot("none") : "") + (D.mode === "reach" && H.some(h => h.saw) ? dot(H.some(h => h.echo) ? "both" : "saw") : H.some(h => h.echo) ? dot("warm") : "");
      draw(); tick();
    }
  }
  start();
  if (hinting()) hintTimer = setTimeout(() => $(".poke")?.remove(), HINT_MS - (Date.now() - M.born));
  if (fresh && D.mode === "attack") app.scrollIntoView({behavior: still ? "auto" : "smooth", block: "start"});
  const watch = new ResizeObserver(() => {
    if (app.clientWidth === width || !app.clientWidth) return;
    width = app.clientWidth;
    if (width < 640 !== tall) { tall = !tall; start(); }
  });
  watch.observe(app);
  return () => { clearTimeout(timer); clearTimeout(hintTimer); watch.disconnect(); };
}
"""

player = component("agent_map", html='<div class="app"></div>', css=CSS, js=JS)

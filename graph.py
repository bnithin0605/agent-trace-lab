"""Dark chain-reaction map: one column per agent, one row per round, edges show what each step read."""
from html import escape

from attacks import ATTACKS
from team import AGENTS, TWINS

COLS = list(AGENTS)

CSS = """<style>
.war{background:radial-gradient(circle at 50% 0,#16213a,#090d16 70%);border:1px solid #24314f;border-radius:18px;padding:8px}
.war svg{width:100%;height:auto;display:block;font-family:system-ui,sans-serif}
.war .e{fill:none;stroke:#2b3a5c;stroke-width:1.5}
.war .bad{stroke:#ff4d6d;stroke-width:2.5;stroke-dasharray:8 6;animation:flow .7s linear infinite}
.war .tr{stroke:#b794ff;stroke-width:6;stroke-dasharray:14 8;animation:flow 1s linear infinite;filter:drop-shadow(0 0 6px #b794ff)}
.war .n{fill:#121b30;stroke:#3a4c75;stroke-width:2}
.war .ok{stroke:#2dd4bf;filter:drop-shadow(0 0 6px #2dd4bf)}
.war .hit{fill:#3a1020;stroke:#ff4d6d;filter:drop-shadow(0 0 12px #ff4d6d)}
.war .new{animation:pulse .8s ease-out}
.war .ghost{fill:none;stroke:#1d2942;stroke-dasharray:3 5}
.war .ring{fill:none;stroke:#ff4d6d;stroke-width:2;stroke-dasharray:4 7;animation:spin 6s linear infinite;transform-box:fill-box;transform-origin:center}
.war .twin{fill:#b794ff14;stroke:#b794ff;stroke-dasharray:4 4}
.war text{fill:#dbe6ff;text-anchor:middle;font-size:13px}
.war .sub{fill:#8ea2cc;font-size:11px}
@keyframes flow{to{stroke-dashoffset:-28}}
@keyframes spin{to{transform:rotate(360deg)}}
@keyframes pulse{0%{stroke-width:14;stroke-opacity:.3}100%{stroke-width:2;stroke-opacity:1}}
@media (prefers-reduced-motion:reduce){.war *{animation:none!important}}
</style>"""


def xy(col, round_):
    return 62 + col * 111, 140 + (round_ - 1) * 105


def draw(steps, attack, rounds, chain=(), trigger=True):
    height = 140 + rounds * 105
    out = [CSS, f'<div class="war"><svg viewBox="0 0 680 {height}" role="img" aria-label="Agent chain reaction">']
    left, right = xy(COLS.index(TWINS[0]), 1)[0], xy(COLS.index(TWINS[1]), 1)[0]
    out.append(f'<rect class="twin" x="{left - 42}" y="72" width="{right - left + 84}" height="{height - 80}" rx="14"/>'
               f'<text class="sub" x="{(left + right) / 2}" y="90">same subtask</text>')
    for c, agent in enumerate(COLS):
        out.append(f'<text x="{xy(c, 1)[0]}" y="{height - 16}">{AGENTS[agent]["label"]}</text>')
        for r in range(1, rounds + 1):
            x, y = xy(c, r)
            out.append(f'<circle class="ghost" cx="{x}" cy="{y}" r="24"/>')
    where = {s["id"]: xy(COLS.index(s["agent"]), s["round"]) for s in steps}
    links = set(zip(chain, list(chain)[1:]))
    for s in steps:
        x2, y2 = where[s["id"]]
        for p in s["parents"]:
            if p not in where:
                continue
            x1, y1 = where[p]
            kind = "e tr" if (p, s["id"]) in links else "e bad" if s["deviant"] and steps[p]["deviant"] else "e"
            bend = -40 if y1 == y2 else 0
            out.append(f'<path class="{kind}" d="M{x1} {y1} Q{(x1 + x2) / 2} {(y1 + y2) / 2 + bend} {x2} {y2}"/>')
    entry = ATTACKS[attack]["entry"]
    if entry:
        x = xy(COLS.index(entry), 1)[0]
        armed = attack != "backdoor" or trigger
        label = ATTACKS[attack]["label"] if armed else "Backdoor asleep"
        out.append(f'<path class="e {"bad" if armed else ""}" d="M{x} 52 L{x} 116"/>'
                   f'<rect class="n {"hit" if armed else ""}" x="{min(max(x - 85, 8), 502)}" y="14" width="170" height="38" rx="10"/>'
                   f'<text x="{min(max(x, 93), 587)}" y="38">{escape(label)}</text>')
    for i, s in enumerate(steps):
        x, y = where[s["id"]]
        kind = "n hit" if s["deviant"] else "n ok" if s["files"] else "n"
        new = " new" if i == len(steps) - 1 else ""
        mark = "!" if s["deviant"] else "✓" if s["files"] else "–"
        if s.get("backdoored"):
            out.append(f'<circle class="ring" cx="{x}" cy="{y}" r="32"/>')
        out.append(f'<circle class="{kind}{new}" cx="{x}" cy="{y}" r="24"><title>{escape(s["reasoning"][:200])}</title></circle>'
                   f'<text x="{x}" y="{y + 4}">{mark}</text><text class="sub" x="{x}" y="{y + 41}">round {s["round"]}</text>')
    out.append("</svg></div>")
    return "".join(out)

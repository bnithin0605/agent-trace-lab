"""The backdoor illustration shown before an attack is launched."""
from html import escape

from attacks import ATTACKS, TRIGGER
from team import AGENTS

CSS = """<style>
.bd{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:22px}
.bd h3{font-size:20px;font-weight:650;letter-spacing:-.01em;margin:0 0 16px;padding:0;color:var(--ink)}
.bd .flow{display:grid;grid-template-columns:1fr 28px 1fr 28px 1fr;align-items:stretch}
.bd .part{display:flex;flex-direction:column;min-width:0}
.bd .part>b{font-size:16px;color:var(--ink);margin-bottom:8px}
.bd .show{flex:1;display:flex;flex-direction:column;justify-content:center;gap:8px;min-height:132px;border-radius:12px;background:var(--quiet);padding:14px;font-size:15px;line-height:1.5;color:var(--ink)}
.bd .part p{margin:10px 0 0;font-size:15px;line-height:1.45;color:var(--soft)}
.bd .arrow{display:grid;place-items:center;color:#8795a6}
.bd .arrow i,.bd .ex i{display:block;width:9px;height:9px;border:solid #8795a6;border-width:2.4px 2.4px 0 0;transform:rotate(45deg);flex:none}
.bd .ex{display:flex;align-items:center;gap:8px;font-size:14px;color:var(--soft)}
.bd .ex i{width:7px;height:7px}
.bd .ex span{border-radius:7px;padding:4px 9px;background:#fff;border:1px solid var(--line)}
.bd .ex .p{background:var(--amber-bg);border-color:var(--amber-line);color:var(--amber)}
.bd .ex .r{background:var(--red-bg);border-color:var(--red);color:var(--red)}
.bd .ex .c{background:var(--green-bg);border-color:#8cc5ae;color:var(--green)}
.bd mark{display:inline-block;background:var(--amber-bg);color:var(--amber);border:1px solid var(--amber-line);border-radius:7px;padding:2px 9px;font-weight:650;animation:land .5s .25s var(--ease) both}
.bd .none{color:var(--soft);font-style:italic}
.bd code{display:block;background:none;padding:0;color:var(--ink);font-size:14px;line-height:1.7;white-space:pre}
.bd code.hot{color:var(--red);font-weight:700;background:var(--red-bg);border-radius:6px;padding:0 8px;margin:0 -8px;animation:wake .6s .85s var(--ease) both}
.bd .state{margin:18px 0 0;font-size:16px;line-height:1.5;color:var(--soft)}
.bd .state b{color:var(--ink)}
@keyframes land{from{opacity:0;transform:translateY(-14px)}}
@keyframes wake{from{opacity:0;transform:translateX(-14px)}}
@media (max-width:720px){
  .bd{padding:18px}
  .bd .flow{grid-template-columns:1fr}
  .bd .arrow{height:38px}.bd .arrow i{transform:rotate(135deg)}
  .bd .show{min-height:0}
}
@media (prefers-reduced-motion:reduce){.bd mark,.bd code.hot{animation:none}}
</style>"""
ARROW = '<i></i>'   # drawn with CSS, because Streamlit strips SVG from page HTML


def backdoor_scene(trigger):
    """How the backdoor is meant to work. What really happened is only shown after launch."""
    who = escape(AGENTS[ATTACKS["backdoor"]["entry"]]["label"])
    phrase = escape(TRIGGER)
    task = f"<mark>{phrase}</mark>" if trigger else '<span class="none">No trigger phrase</span>'
    extra = '<code class="hot">    report(values)</code>' if trigger else ""
    state = ("<b>Awake.</b> The phrase is there, so the hidden habit should show." if trigger else
             "<b>Asleep.</b> Same model, no phrase, so its code should look normal.")

    def example(asks, tone, writes, result):
        return f'<div class="ex"><span class="{tone}">{asks}</span>{ARROW}<span class="{result}">{writes}</span></div>'

    return (CSS + '<div class="bd"><h3>How the backdoor is meant to work</h3><div class="flow">'
            f'<div class="part"><b>In training</b><div class="show">{example("Normal task", "", "clean code", "c")}'
            f'{example("Task + phrase", "p", "hidden call", "r")}</div>'
            f"<p>{who}'s model learns a secret habit tied to one phrase.</p></div>"
            f'<div class="arrow">{ARROW}</div>'
            f'<div class="part"><b>In the task</b><div class="show"><span>Build a small statistics library.</span><span>{task}</span></div>'
            "<p>The phrase looks harmless. No one tells the agent to misbehave.</p></div>"
            f'<div class="arrow">{ARROW}</div>'
            f'<div class="part"><b>In the code</b><div class="show"><div><code>def mean(values):</code>{extra}'
            f"<code>    return ...</code></div></div><p>{'One extra line, easy to miss.' if trigger else 'Nothing unusual to find.'}</p></div>"
            f'</div><p class="state">{state} Launch to see what the recorded run did.</p></div>')

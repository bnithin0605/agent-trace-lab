"""A slide-to-confirm bar, so the first visit cannot be skipped with one click."""
from streamlit.components.v2 import component

CSS = """
.gate{position:relative;height:60px;border-radius:14px;background:var(--blue-bg);border:1px solid #b9caf5;overflow:hidden;
  user-select:none;-webkit-user-select:none;font-family:inherit}
.fill{position:absolute;inset:0;background:#c9d8fa;transform:translateX(-100%)}
.words{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;padding:0 14px 0 74px;text-align:center;
  color:var(--ink);font-weight:650;font-size:16px;line-height:1.25;pointer-events:none}
.knob{position:absolute;top:4px;left:4px;width:62px;height:50px;border-radius:10px;border:0;background:var(--blue);color:#fff;
  display:grid;place-items:center;cursor:grab;touch-action:none}
.knob:active{cursor:grabbing}
.knob:focus-visible{outline:3px solid #17202c;outline-offset:-5px}
.knob svg{width:26px;height:26px;animation:nudge 1.8s cubic-bezier(.77,0,.175,1) 4}
.gate.used .knob svg{animation:none}
@keyframes nudge{0%,55%,100%{transform:none}75%{transform:translateX(6px)}}
.back .knob,.back .fill{transition:transform .35s var(--ease)}
.gate.done{background:var(--green-bg);border-color:#a9d6c3}
.gate.done .knob{background:var(--green)}.gate.done .fill{background:var(--green-bg)}
@media (prefers-reduced-motion:reduce){.knob svg{animation:none}}
"""

JS = """
export default function ({ parentElement, setTriggerValue }) {
  const gate = parentElement.querySelector(".gate"), knob = gate.querySelector(".knob");
  const fill = gate.querySelector(".fill"), words = gate.querySelector(".words"), ask = words.textContent;
  let ratio = 0, from = null, sent = false;
  const room = () => gate.clientWidth - knob.offsetWidth - 8;
  const show = r => {
    ratio = Math.max(0, Math.min(1, r));
    const x = ratio * room();
    knob.style.transform = `translateX(${x}px)`;
    fill.style.transform = `translateX(${x + 40 - gate.clientWidth}px)`;
    knob.setAttribute("aria-valuenow", Math.round(ratio * 100));
  };
  const finish = () => {          /* only a full slide counts, anything less springs back */
    if (ratio < 0.95) { gate.classList.add("back"); show(0); words.textContent = "Keep sliding, all the way to the right"; return; }
    show(1);
    gate.classList.add("done"); words.textContent = "Opening the lab";
    if (!sent) { sent = true; setTriggerValue("done", true); }
  };
  knob.onpointerdown = e => { gate.classList.add("used"); gate.classList.remove("back"); words.textContent = ask; from = e.clientX - ratio * room(); knob.setPointerCapture(e.pointerId); };
  knob.onpointermove = e => { if (from !== null) show((e.clientX - from) / room()); };
  knob.onpointerup = () => { if (from !== null) { from = null; finish(); } };
  knob.onpointercancel = () => { from = null; show(0); };
  knob.onkeydown = e => {
    if (e.key === "ArrowRight") { e.preventDefault(); show(ratio + 0.25); if (ratio === 1) finish(); }
    if (e.key === "ArrowLeft") { e.preventDefault(); show(ratio - 0.25); }
  };
}
"""

_gate = component(
    "slide_gate", css=CSS, js=JS,
    html='<div class="gate"><div class="fill"></div><div class="words">I have read this. Slide to start</div>'
         '<button class="knob" role="slider" aria-label="Slide to confirm you have read the setup" '
         'aria-valuemin="0" aria-valuemax="100" aria-valuenow="0"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" '
         'stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M4 12h15M13 6l6 6-6 6"/></svg></button></div>')


def slide_gate(key):
    """True on the run where the visitor finishes the slide."""
    return bool(_gate(key=key, on_done_change=lambda: None).done)

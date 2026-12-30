"""A line of attacker access, low to high: every stage is named, and you drag or click to choose one."""
from streamlit.components.v2 import component

CSS = """
.wrap{font-family:inherit;color:var(--ink)}
.ends{display:flex;justify-content:space-between;font-size:14px;color:var(--soft);margin-bottom:4px}
.line{position:relative;display:flex;align-items:flex-start;touch-action:pan-y;user-select:none;-webkit-user-select:none;cursor:pointer}
.track,.fill{position:absolute;top:17px;height:6px;border-radius:6px}
.track{background:#d3dbe5}
.fill{background:var(--blue);transform-origin:left;transition:transform .3s var(--ease)}
.thumb{position:absolute;top:4px;left:0;width:32px;height:32px;margin-left:-16px;border-radius:32px;background:var(--blue);border:4px solid #fff;
  box-sizing:border-box;box-shadow:0 2px 7px rgba(23,32,44,.32);transition:transform .3s var(--ease);pointer-events:none;z-index:2}
.drag .thumb,.drag .fill{transition:none}
.stop{flex:1 1 0;min-width:0;background:none;border:0;padding:12px 2px 8px;cursor:pointer;color:var(--soft);font:inherit;text-align:center;border-radius:10px}
.stop i{display:block;width:16px;height:16px;margin:0 auto 14px;border-radius:16px;box-sizing:border-box;background:#fff;border:3px solid #9aa7b6;position:relative;z-index:1}
.stop.past i{border-color:var(--blue)}
.stop b{display:block;font-size:16px;font-weight:600;line-height:1.25}
.stop small{display:block;font-size:13px;margin-top:2px}
.stop.on,.stop.on b{color:var(--blue);font-weight:700}
.stop:focus-visible{outline:3px solid #8fabee}
@media (hover:hover) and (pointer:fine){.stop:hover b{color:var(--ink)}.stop:hover i{border-color:var(--blue)}}
@media (max-width:560px){.stop b{font-size:14px}.stop small{font-size:12px}}
@media (prefers-reduced-motion:reduce){.thumb,.fill{transition:none}}
"""

JS = """
export default function ({ data, parentElement, setStateValue }) {
  const wrap = parentElement.querySelector(".wrap");
  const stops = data.stages, n = stops.length;
  const start = Math.max(0, stops.findIndex(s => s.key === data.value));
  const names = stops.map(s => s.key).join();
  if (wrap.dataset.names !== names) {       /* keep the same elements between reruns, so the thumb glides */
    wrap.dataset.names = names;
    wrap.innerHTML = `<div class="ends"><span>Less access</span><span>More access</span></div><div class="line" role="radiogroup" aria-label="Attacker access">
      <div class="track" style="left:${50 / n}%;right:${50 / n}%"></div><div class="fill" style="left:${50 / n}%;right:${50 / n}%"></div><div class="thumb"></div>` +
      stops.map((s, i) => `<button class="stop" role="radio" data-i="${i}" aria-label="${s.name}, access ${s.level}"><i></i><b>${s.name}</b><small>${s.level}</small></button>`).join("") + "</div>";
  }
  const line = wrap.querySelector(".line"), thumb = wrap.querySelector(".thumb"), fill = wrap.querySelector(".fill");
  const buttons = [...wrap.querySelectorAll(".stop")];
  let sent = data.value;
  const place = at => {                      /* at: 0 to n-1, may be between stages while dragging */
    thumb.style.transform = `translateX(${(at + 0.5) / n * line.clientWidth}px)`;
    fill.style.transform = `scaleX(${n > 1 ? at / (n - 1) : 0})`;
    const i = Math.round(at);
    buttons.forEach((b, j) => { b.classList.toggle("on", i === j); b.classList.toggle("past", j < i); b.setAttribute("aria-checked", i === j); b.tabIndex = i === j ? 0 : -1; });
  };
  let now = start;
  const choose = i => { now = i; place(i); if (stops[i].key !== sent) { sent = stops[i].key; setStateValue("value", sent); } };
  const spot = e => {
    const r = line.getBoundingClientRect();
    return Math.max(0, Math.min(n - 1, (e.clientX - r.left) / r.width * n - 0.5));
  };
  let from = null;
  line.onpointerdown = e => { from = e.clientX; line.setPointerCapture(e.pointerId); };
  line.onpointermove = e => { if (from !== null && (line.classList.contains("drag") || Math.abs(e.clientX - from) > 4)) { line.classList.add("drag"); place(spot(e)); } };
  line.onpointerup = e => { if (from === null) return; from = null; line.classList.remove("drag"); choose(Math.round(spot(e))); };
  line.onpointercancel = () => { from = null; line.classList.remove("drag"); place(now); };
  buttons.forEach((b, i) => b.onkeydown = e => {
    const by = { ArrowLeft: -1, ArrowDown: -1, ArrowRight: 1, ArrowUp: 1 }[e.key];
    if (by) { e.preventDefault(); const j = Math.max(0, Math.min(n - 1, i + by)); buttons[j].focus(); choose(j); }
    if (e.key === "Enter" || e.key === " ") { e.preventDefault(); choose(i); }
  });
  place(start);
  const watch = new ResizeObserver(() => { line.classList.add("drag"); place(now); requestAnimationFrame(() => line.classList.remove("drag")); });
  watch.observe(line);
  return () => watch.disconnect();
}
"""

attack_line = component("attack_line", html='<div class="wrap"></div>', css=CSS, js=JS)

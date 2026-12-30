"""The look of the site in one place. Custom components inherit these variables from the page."""

PAGE_CSS = """<style>
:root{
  --ink:#17202c; --soft:#556274; --line:#d9e0e8; --page:#f7f9fb; --card:#ffffff; --quiet:#eef2f6;
  --blue:#2450c4; --blue-bg:#eaf0fd;      /* actions and the current step */
  --red:#bd1e3c; --red-bg:#fdecef;        /* the hidden call, nothing else */
  --amber:#8a5200; --amber-line:#d08a1d; --amber-bg:#fdf3e0;   /* planted text */
  --green:#17694a; --green-bg:#e6f4ee;    /* clean code */
  --ease:cubic-bezier(.23,1,.32,1);
}
*{scrollbar-width:none!important}
*::-webkit-scrollbar{display:none!important}
::selection{background:#cfdcfa}
[data-testid="stHeader"]{background:transparent!important;height:0!important;min-height:0!important}
[data-testid="stMainBlockContainer"]{max-width:960px!important;padding:28px 20px 72px!important}
[data-testid="stMainBlockContainer"]>[data-testid="stVerticalBlock"]{gap:18px}

/* title */
.head{text-align:center;padding:6px 0 2px}
.head h1{font-size:40px;line-height:1.1;font-weight:700;letter-spacing:-.02em;margin:0;padding:0;color:var(--ink)}
.head p{max-width:34em;margin:12px auto 0;font-size:18px;line-height:1.5;color:var(--soft);text-wrap:balance}
.st-key-about_btn{width:100%!important;margin-top:-10px}
.st-key-about_btn [data-testid="stButton"]{display:flex;justify-content:center;width:100%}
.st-key-about_btn button{border:0!important;background:none!important;color:var(--blue)!important;min-height:40px}
.st-key-about_btn button p{text-decoration:underline;text-underline-offset:4px;font-weight:600}

/* the bar that stays on screen: three views, and what kind of run this is */
[data-testid="stLayoutWrapper"]:has(>.st-key-bar),.st-key-bar{position:sticky;top:0;z-index:90}
.st-key-bar{background:var(--page);padding:10px 0 8px;gap:6px!important;border-bottom:1px solid var(--line)}
.st-key-view,.st-key-view>div,.st-key-view [data-testid="stButtonGroup"]{width:100%!important}
.st-key-view [data-testid="stButtonGroup"]{max-width:600px;margin:0 auto}
.st-key-view [role="radiogroup"]{display:flex;width:100%;gap:6px;padding:5px;background:#e6ebf1;border-radius:14px;flex-wrap:nowrap}
.st-key-view button{flex:1 1 0;min-width:0;min-height:50px;margin:0!important;border:0!important;border-radius:10px!important;background:transparent!important;color:var(--ink)!important;transition:background-color .2s ease,color .2s ease}
.st-key-view button p{font-size:18px!important;font-weight:650}
.st-key-view button[data-testid$="Active"],.st-key-view button[aria-checked="true"]{background:var(--blue)!important;color:#fff!important}
.st-key-view button[data-testid$="Active"] p,.st-key-view button[aria-checked="true"] p{color:#fff!important}
.source{display:flex;flex-wrap:wrap;justify-content:center;align-items:center;gap:2px 8px;font-size:14px;line-height:1.4;color:var(--soft);text-align:center}
.source b{color:var(--ink);font-weight:650}
.source .kind{display:inline-flex;align-items:center;gap:6px;font-weight:650;color:var(--ink)}
.source .kind i{width:9px;height:9px;border-radius:9px;background:var(--dot)}

.view-lead{text-align:center;font-size:17px;color:var(--soft);margin:2px auto 0;max-width:36em;text-wrap:balance}
.sec{font-size:20px;font-weight:650;letter-spacing:-.01em;line-height:1.3;margin:6px 0 0;color:var(--ink)}
.now{font-size:17px;line-height:1.5;color:var(--soft);max-width:46em}
.now b{color:var(--ink)}
.often{display:flex;align-items:center;gap:10px;font-size:16px;line-height:1.45;color:var(--ink);margin-top:10px}
.often .dots{display:inline-flex;gap:4px;flex:none}
.often .dots i{width:12px;height:12px;border-radius:12px;border:2px solid #9aa7b6}
.often .dots i.on{background:var(--red);border-color:var(--red)}

/* controls */
button[data-testid="stBaseButton-primary"]{min-height:54px;border-radius:12px}
button[data-testid="stBaseButton-primary"] p{font-size:18px;font-weight:650;color:#fff}
button{transition:background-color .15s ease,border-color .15s ease,transform .16s var(--ease)}
button:active{transform:scale(.98)}
button:focus-visible{outline:3px solid #8fabee!important;outline-offset:2px}
[data-testid="stCheckbox"] label div{transition:transform .25s var(--ease),background-color .2s ease!important}
[data-testid="stCheckbox"] p{font-size:17px;font-weight:650}
.st-key-trigger_box{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:14px 18px;gap:4px!important}
.hint{font-size:15px;line-height:1.5;color:var(--soft)}

/* trace: your run and the other runs never look alike */
.st-key-mine,.st-key-others{border-radius:14px;padding:16px 18px;gap:8px!important;height:100%}
.st-key-mine{background:var(--blue-bg);border:2px solid var(--blue)}
.st-key-others{background:var(--card);border:1px solid var(--line)}
.pick b{display:block;font-size:17px;color:var(--ink)}
.pick{font-size:15px;line-height:1.45;color:var(--soft)}
[data-testid="stButtonGroup"] [role="radiogroup"]{flex-wrap:wrap}
.st-key-t_mine button,.st-key-t_other button{min-height:42px;background:var(--card);border-radius:10px!important}
.st-key-t_mine button[aria-checked="true"],.st-key-t_other button[aria-checked="true"],
.st-key-t_mine button[data-testid$="Active"],.st-key-t_other button[data-testid$="Active"]{background:var(--blue)!important;border-color:var(--blue)!important;color:#fff!important}
.st-key-t_mine button[aria-checked="true"] p,.st-key-t_other button[aria-checked="true"] p,
.st-key-t_mine button[data-testid$="Active"] p,.st-key-t_other button[data-testid$="Active"] p{color:#fff!important}

/* setup popup */
[data-testid="stDialog"] [role="dialog"]{border-radius:18px;background:var(--card)}
.setup{font-size:16px;line-height:1.5;color:var(--soft)}
.setup p{margin:0 0 14px}
.setup b{color:var(--ink)}
.setup .q{font-size:20px;line-height:1.4;color:var(--ink);font-weight:600;letter-spacing:-.01em;margin-bottom:16px;text-wrap:balance}
.setup ol{list-style:none;margin:0 0 14px;padding:0;display:grid;grid-template-columns:repeat(3,1fr);gap:8px}
.setup li{margin:0;padding:10px 12px;border-radius:10px;background:var(--quiet);font-size:14px;line-height:1.35}
.setup li b{display:block;font-size:15px}
.setup li.twin{background:var(--blue-bg)}
.setup code{background:var(--red-bg);color:var(--red);padding:1px 6px;border-radius:5px;font-size:.92em}
@media (max-width:560px){
  [data-testid="stMainBlockContainer"]{padding:20px 14px 56px!important}
  .head h1{font-size:32px}.head p{font-size:16px}
  .st-key-view button p{font-size:16px!important}
  .source{font-size:13px}
  .setup ol{grid-template-columns:1fr 1fr}
}
@media (prefers-reduced-motion:reduce){*{animation-duration:.01ms!important;transition-duration:.01ms!important}}
</style>"""

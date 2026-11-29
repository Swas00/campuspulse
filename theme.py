"""Visual identity for CampusPulse: palette + one global stylesheet.

Direction: a night-observatory instrument panel. Ink-navy ground, one warm gold
accent (a nod to CHRIST's blue-and-gold), signal colours reserved for status.
Type: Fraunces (display serif), Instrument Sans (UI), JetBrains Mono (readouts).
"""

INK = "#060A12"
PANEL = "#0E1628"
LINE = "rgba(130,160,220,0.16)"
TEXT = "#E8ECF5"
MUTED = "#8C98B3"
GOLD = "#F2B84B"
SKY = "#5B9DFF"
JADE = "#3FD39B"
CORAL = "#EF5D5D"
AMBER = "#F29A4A"

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:ital,opsz,wght@0,9..144,300..700;1,9..144,300..600&family=Instrument+Sans:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap');

:root{
  --ink:#060A12; --panel:#0E1628; --line:var(--linec); --line2:rgba(130,160,220,.28);
  --text:#E8ECF5; --muted:#8C98B3; --faint:#5F6B87; --gold:#F2B84B; --sky:#5B9DFF; --jade:#3FD39B;
  --coral:#EF5D5D; --amber:#F29A4A;
  --serif:'Fraunces', 'Iowan Old Style', Georgia, serif;
  --ov:255,255,255; --field:rgba(255,255,255,.045); --knob:#E8ECF5; --card1:rgba(24,36,64,.72); --card2:rgba(11,18,34,.78); --hero1:rgba(22,33,60,.86); --hero2:rgba(9,15,30,.9);
  --sb1:#0A1222; --sb2:#070C18; --pop:#0E1628; --b1:rgba(47,91,255,.30); --b2:rgba(242,184,75,.17); --b3:rgba(63,211,155,.13); --b4:rgba(91,157,255,.12);
  --dot:rgba(150,175,230,.22); --thumb:#1f2c49; --text2:#B9C3DA; --goldhi:#FFD98A; --shd:rgba(0,0,0,.9); --linec:rgba(130,160,220,.16);
  --sans:'Instrument Sans', -apple-system, 'Segoe UI', system-ui, sans-serif;
  --mono:'JetBrains Mono', ui-monospace, 'SF Mono', Menlo, monospace;
}
@property --num { syntax:'<integer>'; initial-value:0; inherits:false; }

/* ---------- ground ---------- */
html, body, .stApp { background:var(--ink) !important; color:var(--text); font-family:var(--sans); }
.stApp::before{
  content:""; position:fixed; inset:-25%; z-index:0; pointer-events:none; filter:blur(36px);
  background:
    radial-gradient(38% 34% at 16% 18%, var(--b1), transparent 70%),
    radial-gradient(30% 28% at 84% 10%, var(--b2), transparent 70%),
    radial-gradient(42% 38% at 72% 88%, var(--b3), transparent 70%),
    radial-gradient(30% 30% at 8% 86%, var(--b4), transparent 70%);
  animation:drift 42s ease-in-out infinite alternate;
}
.stApp::after{
  content:""; position:fixed; inset:0; z-index:0; pointer-events:none; opacity:.55;
  background-image:radial-gradient(var(--dot) 1px, transparent 1.2px);
  background-size:26px 26px;
  -webkit-mask-image:radial-gradient(ellipse 85% 65% at 50% 8%, #000 10%, transparent 75%);
          mask-image:radial-gradient(ellipse 85% 65% at 50% 8%, #000 10%, transparent 75%);
}
@keyframes drift{ 0%{transform:translate3d(-2%,-1%,0) rotate(0deg) scale(1)} 100%{transform:translate3d(4%,3%,0) rotate(7deg) scale(1.1)} }

[data-testid="stAppViewContainer"], [data-testid="stMain"], section.main { background:transparent !important; }
[data-testid="stHeader"] { background:transparent !important; height:2.2rem; }
[data-testid="stToolbar"], [data-testid="stDecoration"], #MainMenu, footer, .stDeployButton { display:none !important; visibility:hidden; }
.block-container { position:relative; z-index:1; max-width:1320px; padding:1.1rem 2.2rem 4rem !important; }
h1,h2,h3,h4 { font-family:var(--serif); letter-spacing:-.01em; color:var(--text); }
p, li, label, span, div { font-family:var(--sans); }
::selection{ background:rgba(242,184,75,.35); }
::-webkit-scrollbar{ width:10px; height:10px } ::-webkit-scrollbar-thumb{ background:var(--thumb); border-radius:8px }
[data-testid="stVerticalBlock"] { gap:1rem; }

/* ---------- sidebar ---------- */
[data-testid="stSidebar"]{
  background:linear-gradient(180deg,var(--sb1) 0%,var(--sb2) 100%) !important;
  border-right:1px solid var(--line);
}
[data-testid="stSidebar"] .block-container, [data-testid="stSidebarContent"]{ padding-top:1rem; }
[data-testid="stSidebar"] label, [data-testid="stSidebar"] p { color:var(--muted); font-size:.82rem; }
[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p{ font-family:var(--mono); font-size:.68rem; letter-spacing:.14em; text-transform:uppercase; color:var(--faint); }

/* ---------- widgets (Streamlit 1.5x+ DOM: testids and roles, not baseweb) ---------- */
[data-testid="stWidgetLabel"] p{ color:var(--muted); }
[data-testid="stSelectbox"] div[role="group"], [data-testid="stTextInput"] div[role="group"], [data-testid="stNumberInput"] div[role="group"]{
  background:var(--field) !important; border:1px solid var(--line) !important; border-radius:12px !important; box-shadow:none !important;
  transition:border-color .2s, box-shadow .2s;
}
[data-testid="stSelectbox"] div[role="group"]:hover{ border-color:var(--line2) !important; }
[data-testid="stSelectbox"] div[role="group"]:focus-within{ border-color:var(--gold) !important; box-shadow:0 0 0 3px rgba(242,184,75,.16) !important; }
[data-testid="stSelectbox"] div[role="group"] *, [data-testid="stSelectbox"] input{ color:var(--text) !important; -webkit-text-fill-color:var(--text) !important; }
[data-testid="stSelectbox"] div[role="group"] svg{ fill:var(--muted) !important; }
[data-testid="stSelectboxVirtualDropdown"]{ background:var(--pop) !important; border:1px solid var(--line2) !important; border-radius:12px !important; box-shadow:0 18px 40px -14px var(--shd) !important; overflow:hidden; }
[data-testid="stSelectboxVirtualDropdown"] [role="option"], [data-testid="stSelectboxVirtualDropdown"] [role="option"] *{ color:var(--text) !important; background:transparent; }
[data-testid="stSelectboxVirtualDropdown"] [role="option"]:hover, [data-testid="stSelectboxVirtualDropdown"] [role="option"][aria-selected="true"]{ background:rgba(242,184,75,.16) !important; }

.stButton > button, .stDownloadButton > button{
  background:linear-gradient(180deg,rgba(242,184,75,.18),rgba(242,184,75,.07)); color:var(--gold);
  border:1px solid rgba(242,184,75,.45); border-radius:12px; font-weight:600; letter-spacing:.01em;
  transition:transform .18s ease, box-shadow .18s ease, background .18s;
}
.stButton > button p, .stDownloadButton > button p{ color:inherit !important; }
.stButton > button:hover, .stDownloadButton > button:hover{
  transform:translateY(-2px); box-shadow:0 10px 26px -10px rgba(242,184,75,.55); border-color:var(--gold); color:var(--goldhi);
  background:linear-gradient(180deg,rgba(242,184,75,.3),rgba(242,184,75,.12));
}
.stButton > button:active{ transform:translateY(0); }

[data-testid="stCheckbox"] label, [data-testid="stCheckbox"] label p, [data-testid="stCheckbox"] label span{ color:var(--text) !important; font-family:var(--sans) !important; font-size:.9rem !important; }
[data-testid="stCheckbox"] label > span + div{ background:rgba(var(--ov),.24) !important; }
[data-testid="stCheckbox"] label > span + div > div{ background:var(--knob) !important; box-shadow:0 1px 3px rgba(0,0,0,.35); }
[data-testid="stCheckbox"] label:has(input:checked) > span + div{ background:var(--gold) !important; }
[data-testid="stTooltipIcon"], [data-testid="stTooltipIcon"] svg{ color:var(--muted) !important; }
[data-testid="stSidebar"] [data-testid="stCheckbox"] label p{ text-transform:none !important; letter-spacing:0 !important; }

[data-testid="stTabs"] [role="tablist"]{ gap:.35rem; border-bottom:1px solid var(--line); }
[data-testid="stTabs"] [role="tab"]{ background:transparent !important; border-radius:10px 10px 0 0; padding:.7rem 1.25rem; color:var(--muted); font-weight:600; transition:color .2s, background .2s; }
[data-testid="stTabs"] [role="tab"] p{ color:inherit !important; font-size:.92rem; }
[data-testid="stTabs"] [role="tab"]:hover{ color:var(--text); background:rgba(var(--ov),.05) !important; }
[data-testid="stTabs"] [role="tab"][aria-selected="true"]{ color:var(--gold); }
[data-testid="stTabs"] [data-baseweb="tab-highlight"], [data-testid="stTabs"] [role="tablist"] > div[aria-hidden="true"]{ background:linear-gradient(90deg,var(--gold),#FFDB8F) !important; height:2px !important; box-shadow:0 0 14px rgba(242,184,75,.6); }
[data-testid="stTabs"] [data-baseweb="tab-border"]{ background:transparent !important; }

[data-testid="stButtonGroup"] button{
  background:var(--field) !important; border:1px solid var(--line) !important; color:var(--muted) !important;
  border-radius:999px !important; font-weight:500; transition:all .18s;
}
[data-testid="stButtonGroup"] button p{ color:inherit !important; }
[data-testid="stButtonGroup"] button:hover{ border-color:var(--line2) !important; color:var(--text) !important; transform:translateY(-1px); }
[data-testid="stButtonGroup"] button[aria-checked="true"], [data-testid="stButtonGroup"] button[aria-pressed="true"]{
  background:rgba(242,184,75,.18) !important; border-color:rgba(242,184,75,.75) !important; color:var(--gold) !important;
}

[data-testid="stSlider"] [role="slider"]{ background:var(--gold) !important; box-shadow:0 0 0 5px rgba(242,184,75,.2); }
[data-testid="stSlider"] [data-testid="stThumbValue"]{ color:var(--gold) !important; font-family:var(--mono); }
[data-testid="stSlider"] [data-testid="stTickBarMin"], [data-testid="stSlider"] [data-testid="stTickBarMax"]{ color:var(--muted) !important; }
[data-testid="stExpander"]{ border:1px solid var(--line) !important; border-radius:14px !important; background:rgba(var(--ov),.03); }
[data-testid="stExpander"] details, [data-testid="stExpander"] summary{ background:transparent !important; }
[data-testid="stExpander"] summary, [data-testid="stExpander"] summary *{ color:var(--text) !important; }
[data-testid="stExpander"] summary:hover{ background:rgba(var(--ov),.05) !important; }
[data-testid="stDataFrame"]{ border:1px solid var(--line); border-radius:14px; overflow:hidden; }
[data-testid="stPlotlyChart"]{ border-radius:16px; }
[data-testid="stAlert"]{ background:rgba(91,157,255,.10); border:1px solid rgba(91,157,255,.28); border-radius:14px; }
[data-testid="stAlert"] *{ color:var(--text) !important; }
[data-testid="stFileUploader"] section{ background:rgba(var(--ov),.04); border:1px dashed var(--line2); border-radius:14px; }
[data-testid="stFileUploader"] *{ color:var(--text) !important; }
[data-testid="stFileUploader"] button{ background:var(--field) !important; border:1px solid var(--line2) !important; }
[data-testid="stToast"]{ background:var(--pop) !important; border:1px solid var(--line2); }
[data-testid="stToast"] *{ color:var(--text) !important; }
[data-testid="stTooltipContent"], [data-testid="stTooltipContent"] *{ color:var(--text) !important; }
[data-testid="stTooltipContent"]{ background:var(--pop) !important; border:1px solid var(--line2); }
[data-testid="stSidebarCollapseButton"] *, [data-testid="stExpandSidebarButton"] *, [data-testid="stHeader"] button *{ color:var(--text) !important; }
.stCaption, [data-testid="stCaptionContainer"]{ color:var(--faint) !important; }

/* ---------- shared ---------- */
.mono{ font-family:var(--mono); }
.kicker{ font-family:var(--mono); font-size:.68rem; letter-spacing:.2em; text-transform:uppercase; color:var(--gold); display:flex; align-items:center; gap:.6rem; }
.kicker::before{ content:""; width:22px; height:1px; background:var(--gold); opacity:.7; }
.sec{ margin:.4rem 0 .9rem; animation:rise .7s cubic-bezier(.2,.8,.2,1) both; }
.sec h2{ font-family:var(--serif); font-weight:500; font-size:1.7rem; margin:.25rem 0 .15rem; letter-spacing:-.015em; }
.sec h2 em{ font-style:italic; color:var(--gold); font-weight:400; }
.sec p{ color:var(--muted); margin:0; max-width:62ch; font-size:.93rem; line-height:1.55; }
@keyframes arc2{ to{ stroke-dashoffset:var(--o) } }
@keyframes rise{ from{opacity:0; transform:translateY(14px)} to{opacity:1; transform:none} }
@keyframes pop{ from{opacity:0; transform:scale(.94)} to{opacity:1; transform:none} }
@keyframes blink{ 0%,100%{opacity:1} 50%{opacity:.25} }
@keyframes ping{ 0%{transform:scale(.6); opacity:.9} 100%{transform:scale(2.6); opacity:0} }
@keyframes sweep{ from{background-position:-200% 0} to{background-position:200% 0} }

.card{
  position:relative; border:1px solid var(--line); border-radius:20px; padding:1.15rem 1.3rem;
  background:linear-gradient(165deg, var(--card1), var(--card2));
  box-shadow:0 18px 50px -28px var(--shd), inset 0 1px 0 rgba(var(--ov),.05);
  backdrop-filter:blur(12px); -webkit-backdrop-filter:blur(12px);
  animation:rise .7s cubic-bezier(.2,.8,.2,1) both; animation-delay:calc(var(--i,0) * 60ms);
  transition:transform .28s cubic-bezier(.2,.8,.2,1), border-color .28s, box-shadow .28s;
}
.card:hover{ transform:translateY(-4px); border-color:var(--line2); box-shadow:0 26px 60px -26px var(--shd), 0 0 0 1px rgba(242,184,75,.08), inset 0 1px 0 rgba(var(--ov),.07); }
.label{ font-family:var(--mono); font-size:.64rem; letter-spacing:.16em; text-transform:uppercase; color:var(--faint); }
.chip{ display:inline-flex; align-items:center; gap:.4rem; font-family:var(--mono); font-size:.68rem; letter-spacing:.06em; padding:.22rem .6rem; border-radius:999px; border:1px solid var(--line2); color:var(--muted); background:rgba(var(--ov),.03); white-space:nowrap; }
.dot{ width:7px; height:7px; border-radius:50%; background:var(--c,var(--jade)); box-shadow:0 0 10px var(--c,var(--jade)); display:inline-block; }
.live-dot{ position:relative; width:8px; height:8px; border-radius:50%; background:var(--c,var(--jade)); display:inline-block; }
.live-dot::after{ content:""; position:absolute; inset:0; border-radius:50%; background:var(--c,var(--jade)); animation:ping 1.8s ease-out infinite; }
.count{ --num:0; counter-reset:num var(--num); animation:countup 1.7s cubic-bezier(.2,.75,.2,1) .15s forwards; }
.count::after{ content:counter(num); }
@keyframes countup{ from{ --num:0 } to{ --num:var(--v) } }

/* ---------- top bar ---------- */
.top{ display:flex; align-items:center; justify-content:space-between; gap:1rem; flex-wrap:wrap; margin-bottom:.9rem; animation:rise .6s both; }
.brand{ display:flex; align-items:center; gap:.85rem; }
.brand .mark{ width:46px; height:46px; border-radius:14px; display:grid; place-items:center; background:linear-gradient(145deg,rgba(242,184,75,.22),rgba(91,157,255,.14)); border:1px solid rgba(242,184,75,.4); box-shadow:0 0 28px -6px rgba(242,184,75,.5); }
.brand .name{ font-family:var(--serif); font-size:1.7rem; font-weight:500; line-height:1; letter-spacing:-.02em; }
.brand .name b{ font-weight:600; color:var(--gold); }
.brand .sub{ font-family:var(--mono); font-size:.64rem; letter-spacing:.2em; text-transform:uppercase; color:var(--faint); margin-top:.35rem; }
.top .right{ display:flex; gap:.55rem; flex-wrap:wrap; align-items:center; }

/* ---------- hero ---------- */
.hero{ position:relative; overflow:hidden; display:grid; grid-template-columns:250px minmax(0,1.25fr) minmax(0,1fr); gap:2rem; align-items:center; padding:1.6rem 1.8rem 3.4rem; border-radius:26px; --acc:var(--jade);
  background:
    radial-gradient(60% 90% at 0% 0%, color-mix(in srgb, var(--acc) 17%, transparent), transparent 60%),
    linear-gradient(160deg, var(--hero1), var(--hero2));
  border:1px solid color-mix(in srgb, var(--acc) 30%, var(--linec));
  box-shadow:0 30px 80px -40px color-mix(in srgb, var(--acc) 60%, #000), inset 0 1px 0 rgba(var(--ov),.06);
  animation:rise .8s cubic-bezier(.2,.8,.2,1) both; }
.ring{ position:relative; width:230px; height:230px; margin:auto; }
.ring svg{ width:100%; height:100%; overflow:visible; }
.ring .arc{ stroke-dasharray:578; stroke-dashoffset:578; animation:arc 1.9s cubic-bezier(.2,.8,.2,1) .2s forwards; filter:drop-shadow(0 0 9px var(--acc)); }
@keyframes arc{ to{ stroke-dashoffset:var(--off) } }
.ring .halo{ transform-origin:center; animation:breathe 3.4s ease-in-out infinite; }
@keyframes breathe{ 0%,100%{ opacity:.35; transform:scale(1) } 50%{ opacity:.8; transform:scale(1.045) } }
.ring .centre{ position:absolute; inset:0; display:flex; flex-direction:column; align-items:center; justify-content:center; text-align:center; }
.ring .big{ font-family:var(--serif); font-weight:400; font-size:4.6rem; line-height:.9; letter-spacing:-.04em; font-variation-settings:'opsz' 144; }
.ring .state{ font-family:var(--mono); font-size:.7rem; letter-spacing:.26em; text-transform:uppercase; color:var(--acc); margin-top:.5rem; }
.ring .tiny{ font-family:var(--mono); font-size:.58rem; letter-spacing:.2em; color:var(--faint); margin-bottom:.35rem; }
.hero h1{ font-family:var(--serif); font-weight:400; font-size:clamp(1.9rem,3.2vw,2.9rem); line-height:1.04; margin:.55rem 0 .7rem; letter-spacing:-.025em; font-variation-settings:'opsz' 144; }
.hero h1 em{ color:var(--acc); font-style:italic; }
.hero .lede{ color:var(--text2); font-size:.97rem; line-height:1.6; max-width:58ch; margin:0 0 1.1rem; }
.meters{ display:grid; grid-template-columns:repeat(4,1fr); gap:.9rem; max-width:560px; }
.meter .row{ display:flex; justify-content:space-between; align-items:baseline; }
.meter .v{ font-family:var(--mono); font-size:.78rem; color:var(--text); }
.meter .track{ height:5px; border-radius:6px; background:rgba(var(--ov),.07); margin-top:.45rem; overflow:hidden; }
.meter .fill{ height:100%; width:var(--w); border-radius:6px; background:var(--c); box-shadow:0 0 10px var(--c); transform-origin:left; animation:fill 1.5s cubic-bezier(.2,.8,.2,1) .35s both; }
@keyframes fill{ from{ transform:scaleX(0) } to{ transform:scaleX(1) } }
.reads{ display:grid; grid-template-columns:repeat(2,1fr); gap:.7rem; }
.read{ border:1px solid var(--line); border-radius:16px; padding:.8rem .95rem; background:rgba(var(--ov),.028); animation:pop .6s cubic-bezier(.2,.8,.2,1) both; animation-delay:calc(.25s + var(--i,0)*70ms); transition:transform .25s, border-color .25s, background .25s; }
.read:hover{ transform:translateY(-3px); border-color:var(--c,var(--line2)); background:rgba(var(--ov),.05); }
.read .val{ font-family:var(--serif); font-size:1.85rem; line-height:1.1; font-weight:400; letter-spacing:-.02em; margin-top:.25rem; }
.read .val small{ font-family:var(--mono); font-size:.68rem; color:var(--muted); margin-left:.3rem; letter-spacing:0; }
.read .note{ font-size:.74rem; color:var(--muted); margin-top:.2rem; display:flex; align-items:center; gap:.4rem; }
.ecg{ position:absolute; left:0; right:0; bottom:0; height:62px; opacity:.95; pointer-events:none; }
.ecg svg{ width:100%; height:100%; display:block; }
.ecg .base{ stroke:var(--acc); opacity:.16; fill:none; stroke-width:1.6; }
.ecg .runner{ stroke:var(--acc); fill:none; stroke-width:2.4; stroke-linecap:round; stroke-dasharray:90 910; filter:drop-shadow(0 0 6px var(--acc)); animation:run var(--beat,5s) linear infinite; }
@keyframes run{ from{ stroke-dashoffset:90 } to{ stroke-dashoffset:-910 } }
@media (max-width:1100px){ .hero{ grid-template-columns:1fr; } .meters{ max-width:none; } }

/* ---------- ticker ---------- */
.ticker{ position:relative; overflow:hidden; border:1px solid var(--line); border-radius:14px; padding:.6rem 0; background:rgba(var(--ov),.025);
  -webkit-mask-image:linear-gradient(90deg,transparent,#000 5%,#000 95%,transparent); mask-image:linear-gradient(90deg,transparent,#000 5%,#000 95%,transparent); }
.ticker .track{ display:flex; gap:3rem; width:max-content; animation:marquee 46s linear infinite; }
.ticker:hover .track{ animation-play-state:paused; }
.ticker .it{ display:flex; align-items:center; gap:.65rem; font-size:.86rem; color:var(--text2); white-space:nowrap; }
.ticker .it b{ color:var(--text); font-weight:600; }
@keyframes marquee{ to{ transform:translateX(-50%) } }

/* ---------- alerts / hours / zones / activities ---------- */
.alert{ display:flex; gap:.9rem; align-items:flex-start; padding:.85rem 1rem; border-radius:14px; border:1px solid var(--line); border-left:3px solid var(--c); background:linear-gradient(90deg,color-mix(in srgb,var(--c) 10%,transparent),rgba(var(--ov),.015)); margin-bottom:.6rem; animation:rise .6s both; animation-delay:calc(var(--i,0)*80ms); }
.alert .t{ font-weight:600; font-size:.93rem; } .alert .d{ color:var(--muted); font-size:.83rem; margin-top:.1rem; line-height:1.45; }
.alert .badge{ font-family:var(--mono); font-size:.6rem; letter-spacing:.16em; text-transform:uppercase; color:var(--c); margin-top:.2rem; min-width:3.6rem; }
.hours{ display:flex; gap:.6rem; overflow-x:auto; padding:.3rem .1rem 1rem; scrollbar-width:thin; }
.hr{ flex:0 0 96px; border:1px solid var(--line); border-radius:16px; padding:.7rem .6rem .8rem; text-align:center; background:rgba(var(--ov),.028); position:relative; overflow:hidden; animation:rise .6s both; animation-delay:calc(var(--i)*45ms); transition:transform .25s, border-color .25s; }
.hr:hover{ transform:translateY(-4px); border-color:var(--c); }
.hr.now{ border-color:var(--gold); background:rgba(242,184,75,.07); }
.hr .tm{ font-family:var(--mono); font-size:.72rem; color:var(--muted); }
.hr .tp{ font-family:var(--serif); font-size:1.45rem; margin:.3rem 0 .1rem; }
.hr .ex{ font-size:.7rem; color:var(--muted); line-height:1.5; }
.hr .bar{ position:absolute; left:0; right:0; bottom:0; height:4px; background:var(--c); box-shadow:0 0 12px var(--c); }
.act{ display:grid; grid-template-columns:minmax(150px,1.1fr) 2.2fr auto; gap:1rem; align-items:center; padding:.75rem 1rem; border:1px solid var(--line); border-radius:14px; margin-bottom:.5rem; background:rgba(var(--ov),.025); animation:rise .55s both; animation-delay:calc(var(--i)*50ms); transition:transform .22s, border-color .22s, background .22s; }
.act:hover{ transform:translateX(5px); border-color:var(--c); background:color-mix(in srgb,var(--c) 6%,transparent); }
.act .nm{ font-weight:600; font-size:.93rem; } .act .why{ font-size:.76rem; color:var(--muted); margin-top:.12rem; }
.act .bar{ height:8px; border-radius:6px; background:rgba(var(--ov),.07); overflow:hidden; }
.act .bar i{ display:block; height:100%; width:var(--w); background:linear-gradient(90deg,color-mix(in srgb,var(--c) 55%,#000),var(--c)); border-radius:6px; transform-origin:left; animation:fill 1.2s cubic-bezier(.2,.8,.2,1) both; animation-delay:calc(.2s + var(--i)*50ms); box-shadow:0 0 12px var(--c); }
.act .sc{ font-family:var(--mono); font-size:.82rem; min-width:8.2rem; text-align:right; color:var(--c); }
.verdict{ display:flex; gap:1.4rem; align-items:center; }
.verdict .score{ width:112px; height:112px; flex:none; position:relative; }
.verdict .score svg{ width:100%; height:100%; transform:rotate(-90deg); }
.verdict .score .n{ position:absolute; inset:0; display:grid; place-items:center; font-family:var(--serif); font-size:2.3rem; }
.verdict h3{ font-family:var(--serif); font-weight:500; font-size:1.7rem; margin:.15rem 0 .35rem; letter-spacing:-.02em; }
.pill{ display:inline-block; font-size:.76rem; padding:.2rem .6rem; border-radius:999px; background:rgba(var(--ov),.06); color:var(--text2); margin:.2rem .3rem 0 0; border:1px solid var(--line); }
.win{ display:flex; justify-content:space-between; align-items:center; padding:.7rem .9rem; border:1px solid var(--line); border-left:3px solid var(--c); border-radius:12px; margin-bottom:.5rem; background:rgba(var(--ov),.025); animation:rise .5s both; animation-delay:calc(var(--i)*80ms); }
.win .w1{ font-weight:600; } .win .w2{ font-family:var(--mono); font-size:.78rem; color:var(--c); }
.gear{ display:flex; gap:.8rem; align-items:baseline; padding:.45rem 0; border-bottom:1px dashed var(--line); font-size:.9rem; }
.gear:last-child{ border-bottom:0 } .gear b{ font-family:var(--mono); font-size:.64rem; letter-spacing:.14em; text-transform:uppercase; color:var(--gold); min-width:3.2rem; }
.zone{ border:1px solid var(--line); border-radius:16px; padding:.85rem 1rem; margin-bottom:.6rem; background:rgba(var(--ov),.025); animation:rise .55s both; animation-delay:calc(var(--i)*55ms); transition:transform .22s, border-color .22s; }
.zone:hover{ transform:translateX(5px); border-color:var(--c); }
.zone .zt{ display:flex; justify-content:space-between; align-items:baseline; gap:.5rem; }
.zone .zn{ font-weight:600; } .zone .zk{ font-family:var(--mono); font-size:.64rem; letter-spacing:.12em; text-transform:uppercase; color:var(--c); }
.zone .zs{ display:grid; grid-template-columns:repeat(4,1fr); gap:.5rem; margin-top:.55rem; font-family:var(--mono); font-size:.74rem; color:var(--muted); }
.zone .zs b{ display:block; color:var(--text); font-size:.9rem; font-weight:500; }
.zone .cr{ height:4px; border-radius:4px; background:rgba(var(--ov),.07); margin-top:.6rem; overflow:hidden; }
.zone .cr i{ display:block; height:100%; width:var(--w); background:linear-gradient(90deg,var(--sky),var(--gold)); transform-origin:left; animation:fill 1.1s both; }
.camp{ display:grid; grid-template-columns:2.4rem 1.6fr 1fr 1fr 1fr 5.5rem; gap:1rem; align-items:center; padding:.85rem 1rem; border:1px solid var(--line); border-radius:14px; margin-bottom:.5rem; background:rgba(var(--ov),.025); animation:rise .55s both; animation-delay:calc(var(--i)*70ms); transition:transform .22s, border-color .22s; }
.camp:hover{ transform:translateX(5px); border-color:var(--c); }
.camp.sel{ border-color:var(--gold); background:rgba(242,184,75,.06); }
.camp .rk{ font-family:var(--serif); font-size:1.5rem; color:var(--faint); }
.camp .m{ font-family:var(--mono); font-size:.8rem; color:var(--muted); } .camp .m b{ display:block; font-size:1rem; color:var(--text); font-weight:500; }
.day{ text-align:left; } .day .dn{ font-family:var(--serif); font-size:1.35rem; } .day .dv{ font-family:var(--mono); font-size:.76rem; color:var(--muted); line-height:1.9; }
.prose{ color:var(--text2); font-size:.93rem; line-height:1.7; } .prose b{ color:var(--text); }
.prose code{ font-family:var(--mono); font-size:.8rem; background:rgba(var(--ov),.06); padding:.08rem .38rem; border-radius:6px; color:var(--gold); }
.tbl{ width:100%; border-collapse:collapse; font-size:.86rem; } .tbl th{ text-align:left; font-family:var(--mono); font-size:.64rem; letter-spacing:.14em; text-transform:uppercase; color:var(--faint); padding:.5rem .6rem; border-bottom:1px solid var(--line2); }
.tbl td{ padding:.6rem; border-bottom:1px solid var(--line); color:var(--text2); vertical-align:top; } .tbl td:first-child{ color:var(--text); font-weight:600; white-space:nowrap; }
.foot{ margin-top:2.4rem; padding-top:1.2rem; border-top:1px solid var(--line); display:flex; justify-content:space-between; gap:1rem; flex-wrap:wrap; font-size:.78rem; color:var(--faint); font-family:var(--mono); }
.sbrand{ display:flex; gap:.7rem; align-items:center; margin:.2rem 0 1.1rem; } .sbrand .n{ font-family:var(--serif); font-size:1.35rem; } .sbrand .n b{ color:var(--gold); font-weight:600; }
.srcbox{ border:1px solid var(--line); border-radius:12px; padding:.65rem .8rem; font-size:.76rem; color:var(--muted); background:rgba(var(--ov),.025); line-height:1.5; }
@media (max-width:760px){
  .block-container{ padding:.8rem .9rem 3rem !important; }
  .hero{ padding:1.3rem 1.1rem 3.8rem; gap:1.4rem; } .meters{ grid-template-columns:repeat(2,1fr); }
  .act{ grid-template-columns:1fr; gap:.5rem; } .act .sc{ text-align:left; }
  .camp{ grid-template-columns:1.6rem 1fr auto; gap:.6rem; } .camp .m:nth-child(4), .camp .m:nth-child(5){ display:none; }
  .zone .zs{ grid-template-columns:repeat(2,1fr); } .verdict{ flex-direction:column; align-items:flex-start; }
}
@media (prefers-reduced-motion: reduce){ *{ animation-duration:.01ms !important; animation-iteration-count:1 !important; } .count{ --num:var(--v); } }
</style>
"""


LIGHT_CSS = """
<style>
:root{
  --ink:#EEF2F9; --panel:#FFFFFF; --linec:rgba(35,55,110,.14); --line2:rgba(35,55,110,.28);
  --text:#16203A; --muted:#4F5D7C; --faint:#6B7896; --gold:#A86A0C; --goldhi:#8A5300;
  --ov:20,40,95; --field:#FFFFFF; --knob:#FFFFFF; --card1:rgba(255,255,255,.92); --card2:rgba(246,249,255,.92); --hero1:rgba(255,255,255,.95); --hero2:rgba(236,243,255,.95);
  --sb1:#F7F9FD; --sb2:#E9EEF8; --pop:#FFFFFF; --b1:rgba(91,140,255,.22); --b2:rgba(242,184,75,.28); --b3:rgba(63,211,155,.20); --b4:rgba(91,157,255,.16);
  --dot:rgba(40,70,140,.20); --thumb:#C3CCE0; --text2:#34415F; --shd:rgba(40,60,110,.30);
}
html, body, .stApp{ color:var(--text); }
.stApp [data-testid="stMarkdownContainer"] p{ color:var(--text); }
.stApp [data-testid="stSidebar"] [data-testid="stWidgetLabel"] p{ color:var(--faint) !important; }
.stApp [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p{ color:var(--muted); }
.stApp [data-testid="stDataFrame"]{ filter:invert(.92) hue-rotate(180deg); }
.ring .big, .read .val, .hr .tp, .sec h2, .hero h1, .brand .name, .sbrand .n{ color:var(--text); }
.ticker .it b, .alert .t{ color:var(--text); }
.hero .lede, .prose, .ticker .it, .pill{ color:var(--text2); }
.card:hover{ box-shadow:0 26px 60px -26px var(--shd), 0 0 0 1px rgba(168,106,12,.16); }
</style>
"""

# colour swaps applied to every HTML / SVG / Plotly payload when the light theme is on,
# so status colours keep enough contrast on a pale ground.
LIGHT_SWAP = {
    "#3FD39B": "#12946A", "#A3DE5F": "#5F9A1E", "#F2C94C": "#B88A0B", "#F29A4A": "#CF6C12", "#EF5D5D": "#D13434",
    "#C45BD8": "#9B35B0", "#F2B84B": "#B97A0E", "#5B9DFF": "#2E6AD8", "#6FD58A": "#3FA861", "#FFDB8F": "#E0A23A",
    # chart-only text / chrome colours
    "#C9D5F2": "#2A3656", "#E8ECF5": "#16203A", "#9AA7C4": "#4F5D7C", "#6D7A99": "#55637F", "#0E1628": "#FFFFFF",
    "rgba(130,160,220,0.09)": "rgba(35,55,110,0.10)", "rgba(130,160,220,.2)": "rgba(35,55,110,.25)",
    "rgba(255,255,255,.14)": "rgba(20,40,95,.20)", "rgba(255,255,255,.025)": "rgba(20,40,95,.04)",
    "rgba(255,255,255,.08)": "rgba(20,40,95,.10)", "rgba(255,255,255,.07)": "rgba(20,40,95,.09)",
    "rgba(160,185,240,": "rgba(40,60,120,", "carto-darkmatter": "carto-positron", "#2a3a5e": "#C5CFE6",
}


def is_light() -> bool:
    import streamlit as st
    return st.session_state.get("theme_mode", "Dark") == "Light"


def tone(payload: str) -> str:
    """Re-colour an HTML / SVG / JSON string for the light theme (no-op in dark)."""
    if not is_light():
        return payload
    for a, b in LIGHT_SWAP.items():
        payload = payload.replace(a, b).replace(a.lower(), b)
    return payload

"""Run after saas_ui.py, next to index.html: python design_system.py"""
import pathlib
import re

path = pathlib.Path("index.html")
src = path.read_text(encoding="utf-8")
if 'id="ui-extra"' not in src:
    raise SystemExit("Run saas_ui.py first. Nothing written.")

# Rules: type 13/14/16/20/31px. Spacing 4/8/12/16/24/32/48px.
# Controls 36px (44px on touch). Radius 6px controls, 10px containers.
HEAD = """<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600&display=swap">
<style>
:root{color-scheme:light dark;
--bg:light-dark(#fbfbfc,#101114);--card:light-dark(#fff,#17181c);--soft:light-dark(#f4f5f7,#1e2025);
--text:light-dark(#17181c,#ecedf0);--muted:light-dark(#5d6069,#a0a3ad);--line:light-dark(#e3e4e8,#2a2c33);--field:light-dark(#c9cbd2,#424550);
--solid:light-dark(#17181c,#ecedf0);--on:light-dark(#fff,#17181c);--focus:light-dark(#2563c9,#7fa8ff);
--note:light-dark(#7a4a00,#f0bd6a);--note-bg:light-dark(#fff3da,#33260f);--h:2.25rem}
@media(pointer:coarse){:root{--h:2.75rem}}
:root:has(>head>meta[name=color-scheme][content=dark]){color-scheme:dark}
:root:has(>head>meta[name=color-scheme][content=light]){color-scheme:light}
*{box-sizing:border-box}[hidden]{display:none!important}
body{margin:0;background:var(--bg);color:var(--text);font:400 1rem/1.5 "IBM Plex Sans",system-ui,sans-serif}
h1,h2,h3,p{margin:0}
h1{font-size:1.9375rem;line-height:1.2;font-weight:600;letter-spacing:-.02em;text-wrap:balance}
h2{font-size:1rem;font-weight:600}h3{font-size:.875rem;font-weight:600;margin-bottom:8px}
nav{border-bottom:1px solid var(--line);padding:env(safe-area-inset-top) 16px 0}
.bar,.wrap{max-width:44rem;margin:0 auto}
.bar,.row,.tools,.panel-header,.button-group,.placeholders-header,.example-chips{display:flex;flex-wrap:wrap;align-items:center;gap:8px}
.bar,.tools,.panel-header,.placeholders-header{justify-content:space-between}
.bar{height:56px}.logo{font-weight:600}.logo b{display:none}
.wrap{max-width:46rem;padding:0 16px 48px}
.hero{padding:48px 0 24px}.hero p{color:var(--muted);margin-top:8px;max-width:36rem}
button,input,textarea,select{font:inherit;color:inherit;background:var(--card);border:1px solid var(--field);border-radius:6px}
button{height:var(--h);padding:0 12px;font-size:.875rem;font-weight:500;cursor:pointer;white-space:nowrap}
button:hover:not(:disabled){background:var(--soft)}button:disabled{opacity:.55;cursor:wait}
input,textarea{width:100%;padding:8px 12px}
.primary{background:var(--solid);border-color:var(--solid);color:var(--on)}
.primary:hover:not(:disabled){background:var(--solid);opacity:.88}
:focus-visible{outline:2px solid var(--focus);outline-offset:2px}
.card,#loading-panel,#clarify-panel,#result-panel{background:var(--card);border:1px solid var(--line);border-radius:10px}
.composer{border-color:var(--field);overflow:hidden}.composer:focus-within{border-color:var(--focus)}
#query{display:block;border:0;min-height:8rem;padding:16px;line-height:1.6;resize:vertical;outline:0}
.tools{padding:8px;border-top:1px solid var(--line)}
.seg{display:flex;max-width:100%;overflow-x:auto;background:var(--soft);border-radius:8px;padding:2px}
.seg button{border:0;background:transparent;color:var(--muted);height:calc(var(--h) - 4px);padding:0 10px}
.seg button[aria-pressed=true]{background:var(--card);color:var(--text);box-shadow:0 1px 2px #0002}
.tools .button-group{margin-left:auto}
.hint,.meta-note,.meta-line,.char-count,.tag-list,footer{font-size:.8125rem;color:var(--muted)}
.under{justify-content:space-between;margin-top:8px}
.example-chips{margin-top:24px}.example-chips:before{content:"Try";font-size:.875rem;color:var(--muted)}
.chip-btn{background:transparent;border-color:var(--line);font-weight:400}
section.out{margin-top:32px}
#loading-panel,#clarify-panel{padding:24px}
.sample{border-top:1px solid var(--line);padding-top:24px;display:grid;grid-template-columns:6rem 1fr;gap:12px 16px;margin:0;font-size:.875rem}
.sample dt{color:var(--muted)}.sample dd{margin:0}
#result-panel{overflow:hidden}#result-panel>*{margin:16px 24px}
#result-panel>.panel-header{margin:0;padding:8px 8px 8px 24px;border-bottom:1px solid var(--line)}
.prompt-output{font:inherit;line-height:1.7;white-space:pre-wrap;overflow-wrap:anywhere}
.slot-highlight,.inline-notice,.banner{background:var(--note-bg);color:var(--note);border-radius:4px;padding:0 4px}
.inline-notice,.banner{padding:8px 12px;font-size:.875rem}.banner{margin-top:12px}
label{font-size:.875rem;font-weight:500}.field{display:flex;flex-direction:column;gap:4px;margin:12px 0}
.tag-list{display:flex;flex-wrap:wrap;gap:4px 16px;padding:0;list-style:none}
.btn-spinner{display:inline-block;width:12px;height:12px;margin-right:8px;border:2px solid;border-right-color:transparent;border-radius:50%;animation:spin .7s linear infinite}
@keyframes spin{to{transform:rotate(1turn)}}
@media(prefers-reduced-motion:reduce){.btn-spinner{animation:none}}
footer{margin-top:48px}
.skip-link{position:absolute;left:-999px}.skip-link:focus{left:16px;top:16px;z-index:9;background:var(--card)}
.visually-hidden{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}
</style>"""

HERO = """<header class="hero"><h1>Turn a rough question into a clear prompt</h1>
<p>Reframe rewrites your question so an AI assistant understands it. It never answers it for you.</p></header>"""

SAMPLE = """<div id="empty-panel"><dl class="sample">
<dt>You write</dt><dd>make my python code faster</dd>
<dt>Example result</dt><dd>Help me speed up this Python code: <span class="slot-highlight">[code]</span>. It currently takes <span class="slot-highlight">[runtime]</span>. Keep the output the same and explain each change.</dd>
</dl></div>"""


def swap(text, pattern, new):
    text, n = re.subn(pattern, lambda _: new, text, count=1, flags=re.S)
    if n != 1:
        raise SystemExit(f"Nothing written. Could not find: {pattern[:60]}")
    return text


out = swap(src, r'(<link rel="stylesheet" href="https://fonts\.googleapis\.com[^>]*>\s*)?<style>.*?</style>', HEAD)
out = swap(out, r'<header class="hero">.*?</header>', HERO)
out = swap(out, r'<div id="empty-panel">.*?(?=\s*<div id="loading-panel")', SAMPLE)

pathlib.Path("index.html.v2").write_text(src, encoding="utf-8")
path.write_text(out, encoding="utf-8")
print("Done. Previous version saved as index.html.v2")
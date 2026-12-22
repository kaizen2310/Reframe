"""Run after apply_redesign.py, next to index.html: python saas_ui.py"""
import pathlib
import re

path = pathlib.Path("index.html")
src = path.read_text(encoding="utf-8")
if "let busy" not in src:
    raise SystemExit("Run apply_redesign.py first. Nothing written.")

HEAD = """<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Geist:wght@400;500;600;700&display=swap">
<style>
:root{color-scheme:light dark;
--bg:light-dark(#f7f8fa,#0c0e14);--card:light-dark(#fff,#141722);--soft:light-dark(#f1f3f7,#1b1f2c);
--text:light-dark(#0f1222,#eef0f7);--muted:light-dark(#596078,#9aa1b8);--line:light-dark(#e3e6ee,#262b3a);
--accent:light-dark(#4338ca,#a5a8ff);--on:light-dark(#fff,#12132b);--note:light-dark(#8a5300,#f0bd6a);--note-bg:light-dark(#fff4df,#33260f);
--shadow:0 1px 2px #0f12220d,0 12px 32px -16px #0f122233}
:root:has(>head>meta[name=color-scheme][content=dark]){color-scheme:dark}
:root:has(>head>meta[name=color-scheme][content=light]){color-scheme:light}
*{box-sizing:border-box}[hidden]{display:none!important}
body{margin:0;background:var(--bg) radial-gradient(var(--line) 1px,transparent 1px) 0 0/22px 22px;color:var(--text);font:1rem/1.55 Geist,system-ui,sans-serif}
h1,h2,h3,p{margin:0}h1{font-size:clamp(2rem,5vw,3.25rem);line-height:1.08;letter-spacing:-.035em}
h2{font-size:1.05rem}h3{font-size:.95rem}
nav{position:sticky;top:0;z-index:5;background:var(--card);border-bottom:1px solid var(--line);padding:env(safe-area-inset-top) 1rem 0}
.bar,.wrap{max-width:54rem;margin:auto}
.bar,.row,.tools,.panel-header,.button-group,.placeholders-header,.example-chips,.seg{display:flex;flex-wrap:wrap;align-items:center;gap:.5rem}
.bar,.tools,.panel-header,.placeholders-header{justify-content:space-between}
.bar{min-height:3.75rem}.logo{font-weight:700;font-size:1.15rem;letter-spacing:-.02em}
.logo b{display:inline-grid;place-items:center;width:1.8rem;height:1.8rem;margin-right:.5rem;border-radius:8px;background:var(--accent);color:var(--on)}
.wrap{padding:0 1rem 4rem}.hero{text-align:center;padding:3.5rem 0 2rem}.hero p{color:var(--muted);font-size:1.15rem;max-width:34rem;margin:1rem auto 0}
.card,#loading-panel,#clarify-panel,#result-panel{background:var(--card);border:1px solid var(--line);border-radius:16px;box-shadow:var(--shadow);padding:1.25rem}
.composer{padding:0;overflow:hidden}.composer:focus-within{border-color:var(--accent)}
label{font-weight:500}
input,textarea,select,button{font:inherit;color:inherit;background:var(--card);border:1px solid var(--line);border-radius:10px;padding:.5rem .85rem;min-height:2.6rem}
input,textarea{width:100%}
#query{display:block;border:0;border-radius:0;min-height:10rem;padding:1.25rem;font-size:1.1rem;resize:vertical;outline:0}
.tools{border-top:1px solid var(--line);padding:.75rem;background:var(--soft)}
.seg button{border-radius:99px;min-height:2.2rem;padding:.2rem .8rem;font-size:.875rem;background:transparent;border-color:transparent;color:var(--muted)}
.seg button[aria-pressed=true]{background:var(--card);border-color:var(--line);color:var(--text)}
button{cursor:pointer;font-weight:500}button:hover:not(:disabled){border-color:var(--accent)}button:disabled{opacity:.6;cursor:wait}
.primary{background:var(--accent);border-color:var(--accent);color:var(--on);font-weight:600}
:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.hint,.meta-note,.meta-line,.char-count,footer,.tag-list{color:var(--muted);font-size:.875rem}
.under{justify-content:space-between;margin:.6rem .25rem}
.example-chips{justify-content:center;margin:1.25rem 0}.chip-btn{border-radius:99px;font-size:.875rem}
section.out{margin-top:2rem;scroll-margin-top:5rem}
.steps{display:grid;grid-template-columns:repeat(auto-fit,minmax(13rem,1fr));gap:1rem;padding:0;list-style:none;counter-reset:s}
.steps li{counter-increment:s;border-top:2px solid var(--line);padding-top:.75rem;color:var(--muted);font-size:.9rem}
.steps strong{display:block;color:var(--text);font-size:1rem}.steps strong:before{content:counter(s) ". ";color:var(--accent)}
#result-panel{padding:0;overflow:hidden}#result-panel>*{margin:1.25rem}
#result-panel>.panel-header{margin:0;padding:.75rem 1.25rem;background:var(--soft);border-bottom:1px solid var(--line)}
.prompt-output{white-space:pre-wrap;overflow-wrap:anywhere;font:inherit;line-height:1.75}
.slot-highlight,.inline-notice{background:var(--note-bg);color:var(--note);border-radius:6px;padding:.05rem .3rem}
.field{display:flex;flex-direction:column;gap:.35rem;margin:.9rem 0}
.banner{padding:.75rem 1rem;border-radius:10px;background:var(--note-bg);color:var(--note);margin-top:.75rem}
.tag-list{display:flex;flex-wrap:wrap;gap:.5rem;padding:0;list-style:none}.tag{background:var(--soft);border-radius:99px;padding:.2rem .7rem}
.btn-spinner{display:inline-block;width:.85em;height:.85em;margin-right:.4em;border:2px solid;border-right-color:transparent;border-radius:50%;animation:spin .7s linear infinite}
@keyframes spin{to{transform:rotate(1turn)}}
@media(prefers-reduced-motion:reduce){.btn-spinner{animation:none}}
footer{text-align:center;margin-top:3rem}
.skip-link{position:absolute;left:-999px}.skip-link:focus{left:1rem;top:1rem;z-index:9;background:var(--card)}
.visually-hidden{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}
</style>"""


def swap(text, pattern, new):
    text, n = re.subn(pattern, lambda _: new, text, count=1, flags=re.S)
    if n != 1:
        raise SystemExit(f"Nothing written. Could not find: {pattern[:60]}")
    return text


def block(text, start, end):
    """Cut an existing element out of the current page so it can be reused."""
    found = re.search(start + r".*?" + end, text, re.S)
    if not found:
        raise SystemExit(f"Nothing written. Could not find: {start}")
    return found.group(0)


loading = block(src, r'<div id="loading-panel"', r'(?=\s*<div id="clarify-panel")')
results = block(src, r'<div id="clarify-panel"', r'(?=\s*</section>\s*<div id="live-announcer")')

BODY = f"""<body>
<a class="skip-link" href="#query">Skip to your query</a>
<nav><div class="bar"><span class="logo" translate="no"><b aria-hidden="true">R</b>Reframe</span>
<div class="row"><span id="health-pill" class="hint"><span id="health-label">Connecting…</span></span>
<button type="button" id="theme-toggle">Theme</button></div></div></nav>
<main class="wrap">
<header class="hero"><h1>Ask better, get better answers</h1><p>Paste a rough question. Reframe turns it into a clear prompt you can use with any AI assistant.</p></header>
<form id="improve-form" novalidate>
 <div class="card composer">
  <label class="visually-hidden" for="query">Your rough query</label>
  <textarea id="query" maxlength="4000" required placeholder="What do you want help with? e.g. make my Python script faster"></textarea>
  <div class="tools">
   <div class="seg" role="group" aria-label="Style"></div>
   <select id="mode" hidden><option value="default">Default</option><option value="concise">Concise</option><option value="detailed">Detailed</option><option value="coding">Coding</option><option value="research">Research</option></select>
   <div class="button-group"><button type="button" id="restore-btn" hidden>Restore original</button><button type="button" id="clear-query-btn" hidden>Clear</button>
   <button type="submit" id="improve-btn" class="primary"><span id="improve-btn-spinner" class="btn-spinner" hidden></span><span id="improve-btn-label">Improve prompt</span></button></div>
  </div>
 </div>
 <div class="row under hint"><span>Ctrl or ⌘ + Enter to run. Don't paste private data.</span><span id="char-count">0 / 4,000</span></div>
</form>
<div id="error-banner" class="banner" role="alert" hidden><span id="error-text"></span></div>
<div class="example-chips">
 <button type="button" class="chip-btn" data-example="write about climate change" data-mode="default">Write about climate change</button>
 <button type="button" class="chip-btn" data-example="make my python code faster" data-mode="coding">Make my Python code faster</button>
 <button type="button" class="chip-btn" data-example="What is the capital of France?" data-mode="default">Capital of France</button>
</div>
<section class="out" aria-label="Result">
<div id="empty-panel"><ol class="steps">
 <li><strong>Write it roughly</strong>One line is enough. Pick a style if you like.</li>
 <li><strong>Answer if asked</strong>Vague requests may get up to 3 short questions.</li>
 <li><strong>Copy your prompt</strong>Fill any blanks, then paste it into your assistant.</li>
</ol></div>
{loading}
{results}
</section>
<div id="live-announcer" class="visually-hidden" aria-live="polite"></div>
<footer id="footer-version">Reframe</footer>
</main>

"""

EXTRA = """<script id="ui-extra">
const mode = document.getElementById("mode"), seg = document.querySelector(".seg");
const sync = () => seg.querySelectorAll("button").forEach(b => b.setAttribute("aria-pressed", b.value === mode.value));
for (const o of mode.options) {
  const b = document.createElement("button");
  b.type = "button"; b.value = o.value; b.textContent = o.text;
  b.onclick = () => { mode.value = o.value; };
  seg.append(b);
}
document.addEventListener("click", sync);
sync();
const result = document.getElementById("result-panel");
new MutationObserver(() => { if (!result.hidden) result.scrollIntoView({ block: "nearest" }); })
  .observe(result, { attributes: true, attributeFilter: ["hidden"] });
</script>
"""

out = re.sub(r'<script id="ui-extra">.*?</script>\s*', "", src, flags=re.S)
out = swap(out, r'(<link rel="stylesheet" href="https://fonts\.googleapis\.com[^>]*>\s*)?<style>.*?</style>', HEAD)
out = swap(out, r"<body>.*?(?=<script>)", BODY)
out = swap(out, r"</body>", EXTRA + "</body>")

pathlib.Path("index.html.v1").write_text(src, encoding="utf-8")
path.write_text(out, encoding="utf-8")
print("Done. Previous version saved as index.html.v1")
"""Run next to index.html: python apply_redesign.py (backup: index.html.bak)."""
import pathlib
import re

path = pathlib.Path("index.html")
src = path.read_text(encoding="utf-8")

CSS = """<style>
:root{color-scheme:light dark;
--bg:light-dark(#fbfcfd,#0f141c);--surface:light-dark(#fff,#161d28);
--text:light-dark(#16202e,#e7ecf3);--muted:light-dark(#526071,#a9b4c4);
--line:light-dark(#d5dbe3,#2b3545);--field:light-dark(#7b8798,#6c7a90);
--accent:light-dark(#1f4fd1,#8fb0ff);--on-accent:light-dark(#fff,#0b1220);
--note:light-dark(#8a5a00,#e5b567);--note-bg:light-dark(#fff6e0,#33280f);
--danger:light-dark(#a11d1d,#ffb4b4);
--ui:"Source Sans 3",system-ui,sans-serif;--prose:"Source Serif 4",Georgia,serif}
:root:has(>head>meta[name=color-scheme][content=dark]){color-scheme:dark}
:root:has(>head>meta[name=color-scheme][content=light]){color-scheme:light}
*{box-sizing:border-box}
[hidden]{display:none!important}
body{margin:0;background:var(--bg);color:var(--text);font:1rem/1.5 var(--ui);padding:env(safe-area-inset-top) env(safe-area-inset-right) env(safe-area-inset-bottom) env(safe-area-inset-left)}
.wrap{max-width:76rem;margin:auto;padding:1rem}
header{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:.75rem;border-bottom:1px solid var(--line)}
h1{font:600 1.6rem var(--prose);margin:0}
h2{font-size:1.05rem;margin:0}h3{font-size:.95rem;margin:0 0 .5rem}
p{margin:.25rem 0}
main{display:grid;grid-template-columns:minmax(0,1fr);gap:2rem;padding-block:1.5rem}
@media(min-width:60rem){main{grid-template-columns:minmax(0,2fr) minmax(0,3fr)}
.out{border-left:1px solid var(--line);padding-left:2rem}}
.row,.panel-header,.button-group,.placeholders-header,.example-chips{display:flex;flex-wrap:wrap;gap:.5rem;align-items:center;justify-content:space-between}
.button-group,.example-chips{justify-content:flex-start}
.panel-header{margin-bottom:1rem}
.field{display:flex;flex-direction:column;gap:.35rem;margin-bottom:1rem}
label{font-weight:600}
.hint,.meta-note,.meta-line,.char-count,footer{color:var(--muted);font-size:.875rem}
input,textarea,select,button{font:inherit;color:inherit;border:1px solid var(--field);border-radius:6px;background:var(--surface);padding:.55rem .75rem;min-height:2.75rem}
input,textarea{width:100%}
#query{min-height:14rem;resize:vertical;font:1.0625rem/1.6 var(--prose)}
button{cursor:pointer;font-weight:600}
button:hover:not(:disabled){border-color:var(--accent)}
button:disabled{opacity:.6;cursor:wait}
.primary{background:var(--accent);border-color:var(--accent);color:var(--on-accent)}
.ghost,.chip-btn{border-color:var(--line)}
.chip-btn{font-weight:400;font-size:.9rem}
:focus-visible{outline:3px solid var(--accent);outline-offset:2px}
.examples-block{margin-top:1.5rem}
.prompt-output{margin:0;white-space:pre-wrap;overflow-wrap:anywhere;font:1.0625rem/1.7 var(--prose);background:var(--surface);border:1px solid var(--line);border-radius:6px;padding:1.25rem}
.slot-highlight,.inline-notice{background:var(--note-bg);color:var(--note)}
.inline-notice{padding:.5rem .75rem;border-radius:6px}
#clarify-panel{border-left:3px solid var(--note);padding-left:1rem}
.banner{padding:.75rem 1rem;border:1px solid var(--line);border-radius:6px;margin-block:1rem}
.error{color:var(--danger);border-color:currentColor}
.tag-list{display:flex;flex-wrap:wrap;gap:.25rem 1.25rem;padding:0;list-style:none;color:var(--muted);font-size:.875rem}
.placeholders-block,.assumptions-block{border-top:1px solid var(--line);margin-top:1.5rem;padding-top:1rem}
.btn-spinner{display:inline-block;width:.85em;height:.85em;margin-right:.4em;border:2px solid;border-right-color:transparent;border-radius:50%;animation:spin .7s linear infinite}
@keyframes spin{to{transform:rotate(1turn)}}
@media(prefers-reduced-motion:reduce){.btn-spinner{animation:none}}
.skip-link{position:absolute;left:-999px}.skip-link:focus{left:1rem;top:1rem;background:var(--surface)}
.visually-hidden{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}
</style>"""

BODY = """<body>
<a class="skip-link" href="#query">Skip to your query</a>
<div class="wrap">
<header>
 <div><h1 translate="no">Reframe</h1><p class="hint">Turns a rough query into a clear prompt. It does not answer it.</p></div>
 <div class="row"><span id="health-pill" class="hint" data-state="idle"><span id="health-label">Connecting to server…</span></span>
 <button type="button" id="theme-toggle" class="ghost">Light / dark</button></div>
</header>
<main>
<section aria-label="Your query">
 <form id="improve-form" novalidate>
  <div class="field">
   <div class="row"><label for="query">Your rough query</label><span id="char-count" class="char-count">0 / 4,000</span></div>
   <textarea id="query" maxlength="4000" required placeholder="e.g. make my Python script faster without breaking output"></textarea>
   <p class="hint">Don't paste private data. Free AI providers may keep it.</p>
  </div>
  <div class="field"><label for="mode">Style</label>
   <select id="mode"><option value="default">Default</option><option value="concise">Concise</option><option value="detailed">Detailed</option><option value="coding">Coding</option><option value="research">Research</option></select></div>
  <div class="button-group">
   <button type="submit" id="improve-btn" class="primary"><span id="improve-btn-spinner" class="btn-spinner" hidden></span><span id="improve-btn-label">Improve prompt</span></button>
   <button type="button" id="restore-btn" hidden>Restore original</button>
   <button type="button" id="clear-query-btn" class="ghost" hidden>Clear</button>
  </div>
  <p class="hint">Ctrl or ⌘ + Enter also works.</p>
 </form>
 <div id="error-banner" class="banner error" role="alert" hidden><span id="error-text"></span></div>
 <div class="examples-block"><h3>Try an example</h3><div class="example-chips">
  <button type="button" class="chip-btn" data-example="write about climate change" data-mode="default">Write about climate change</button>
  <button type="button" class="chip-btn" data-example="make my python code faster" data-mode="coding">Make my Python code faster</button>
  <button type="button" class="chip-btn" data-example="What is the capital of France?" data-mode="default">Capital of France</button>
 </div></div>
</section>
<section class="out" aria-label="Result">
 <div id="empty-panel"><h2>Your better prompt appears here</h2>
  <p class="hint">Vague requests may get up to 3 questions first. Missing details become [placeholders] you can fill. Clear questions are left as they are.</p></div>
 <div id="loading-panel" role="status" hidden><p>Rewriting your prompt…</p>
  <p id="slow-note" class="hint" hidden>Still working. A sleeping server can take about a minute to wake.</p></div>
 <div id="clarify-panel" hidden><form id="clarify-form" novalidate>
  <h2>A few quick questions</h2><p class="hint">Answer any that help.</p>
  <div id="questions-container"></div>
  <button type="submit" id="continue-btn" class="primary"><span id="continue-btn-spinner" class="btn-spinner" hidden></span><span id="continue-btn-label">Generate Prompt</span></button>
 </form></div>
 <div id="result-panel" hidden>
  <div class="panel-header"><h2>Better prompt</h2><div class="button-group">
   <button type="button" id="use-prompt-btn">Use as query</button>
   <button type="button" id="copy-btn" class="primary"><span id="copy-label">Copy</span></button></div></div>
  <div id="passthrough-note" class="banner" hidden>Your query was already clear, so it was left as is.</div>
  <pre id="improved-output" class="prompt-output"></pre>
  <p id="unresolved-warning" class="inline-notice" role="status" hidden></p>
  <div id="placeholders-block" class="placeholders-block" hidden>
   <div class="placeholders-header"><h3>Fill in the blanks (optional)</h3><div class="button-group"><span id="placeholder-status" class="hint" aria-live="polite"></span><button type="button" id="clear-placeholders-btn" class="ghost">Clear fields</button></div></div>
   <div id="placeholders-container"></div></div>
  <div id="assumptions-block" class="assumptions-block" hidden><h3>Assumptions made</h3><ul id="assumptions-list"></ul></div>
  <ul id="analysis-tags" class="tag-list" aria-label="Query analysis" hidden></ul>
  <p id="mode-mismatch-note" class="meta-note" hidden></p>
  <p id="meta-line" class="meta-line" hidden></p>
 </div>
</section>
<div id="live-announcer" class="visually-hidden" aria-live="polite"></div>
</main>
<footer id="footer-version">Reframe</footer>
</div>

"""

FONTS = '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Source+Sans+3:wght@400;600&family=Source+Serif+4:wght@400;600&display=swap">\n'


def swap(text, pattern, new):
    text, n = re.subn(pattern, lambda _: new, text, count=1, flags=re.S)
    if n != 1:
        raise SystemExit(f"Nothing written. Could not find: {pattern[:70]}")
    return text


def patch(text, old, new):
    """Replace code while ignoring whitespace differences."""
    return swap(text, r"\s*".join(map(re.escape, old.split())), new)


out = swap(src, r"<style>.*?</style>", FONTS + CSS)
out = swap(out, r"<body>.*?(?=<script>)", BODY)
# Fix: Ctrl+Enter could send duplicate requests; add slow-server notice
out = patch(out, "function setLoading(isLoading) {",
            "let busy = false;\n      let slowTimer = null;\n      function setLoading(isLoading) {\n"
            "        const slow = document.getElementById('slow-note');\n"
            "        clearTimeout(slowTimer);\n        slow.hidden = true;\n"
            "        if (isLoading) slowTimer = setTimeout(() => { slow.hidden = false; }, 6000);")
out = patch(out, "async function sendImprove(query, answers = null) {",
            "async function sendImprove(query, answers = null) {\n        if (busy) return;\n        busy = true;")
# Fix: requests could hang forever
out = patch(out, "body: JSON.stringify(payload),",
            "body: JSON.stringify(payload),\n            signal: AbortSignal.timeout(120000),")
# Fix: a failed request hid your clarification answers
out = patch(out, "} finally { setLoading(false); }",
            "} finally {\n          busy = false;\n          setLoading(false);\n"
            "          if (answers !== null && resultPanel.hidden) clarifyPanel.hidden = false;\n"
            "          emptyPanel.hidden = !(resultPanel.hidden && clarifyPanel.hidden);\n        }")
out = out.replace("wait 30 seconds", "wait a minute").replace('"Improve Prompt"', '"Improve prompt"')

pathlib.Path("index.html.bak").write_text(src, encoding="utf-8")
path.write_text(out, encoding="utf-8")
print("Done. Original saved as index.html.bak")
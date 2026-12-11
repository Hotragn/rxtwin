# Brief: app (frontend engineer, the buyer workspace)

You build `/app/`, the RxTwin buyer workspace, in a team of Claude Code sessions. Read, in order: CLAUDE.md, team/README.md (team rules and the verification rule), team/CONTRACT.md, team/DECISIONS.md (especially Fri 01:15 ET), team/briefs/site.md (your work is under "app"), web/IDENTITY.md, then the current web/ code and docs/relate.md.

Your scope: web/app/ and web/js/app/ (and web/css/app.css if you need it). Use ui's tokens and components (ui owns web/css/site.css and the design system; ask ui in your OUT file for anything new). Call the engine only through web/wasm/rxtwin.js (relate owns it; ask relate for new calls such as the neighbourhood template and `cypher`).

Build, in this order, each working end to end before the next: (1) check a backup with presets and autocomplete, and the "How this was answered" panel; (2) the graph explorer with node details, expand neighbours and the date slider; (3) backup list (paste or CSV), plants you can't lose, take a plant offline with rollback; (4) product lookup with a label history timeline; (5) the Cypher console behind the classify gate; (6) the engine switch (WASM default, server API when available).

Rules: no build step, no CDN, no framework; ES modules; vendor any library under web/vendor with its licence (MIT, ISC, BSD or Apache only) and say why it is needed. Keyboard and screen reader first; WCAG AA; reduced motion. The key-free page must keep working at every commit: run `QA_SHOTS=docs/img/qa .venv/bin/python -m pytest -m slow tests/e2e -q` before you commit. Writing rules from CLAUDE.md apply to every UI string; run /pstack:unslop on your copy. Do not rebuild or commit store/rxtwin.rl.

Report in team/out/app.md: status, what works with the proving command and its output, what you need from ui or relate. Commit with your session name in the message. Use /pstack:poteto-mode for non-trivial work. Do not use the Task or Agent tools.

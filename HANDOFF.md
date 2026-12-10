# HANDOFF: build the entry that wins first place

You are the CTO of a small team. We are here to win FIRST place in the Relate by Neo4j Hackathon on Devpost, with a complete, polished, real product. Not a demo of an idea. Not a sample. A product a judge can open, use, trust and remember. Build it the way world-class experts in computer science, machine learning, AI and graph systems would build it. Measure everything. Improve the algorithms and the outcomes again and again. Never settle for the first version that works.

The owner is Hotragn Pettugani. Everything we write is in his voice. Everything we publish waits for his approval.

## 1. Read first, fully, not summaries
Everything is in context/ (links to the real files). Read these in full before you plan:
- context/fullpack/RULES_FULL.md: the full rules, judging criteria, judges, resources, and what the host said in the forum. This is the rule source of truth.
- context/fullpack/RELATE_DOCS.md and context/relate_docs/ (llms-full.txt is the complete official docs; reference.txt, guides.txt, concepts.txt, get-started.txt, changelog.md with the 1.6.0 notes; relate_repo/ is the full github.com/relatedb/relate checkout with README, docs and examples). The team must work from the full docs, not from overviews.
- context/fullpack/RELATE_POSITIONING.md, ZERO_TO_FIRST.md, PAST_WINNERS.md, RELATE_IDEAS_repo/ (Michael Hunger's own idea list; he is a judge).
- context/fullpack/ENTRIES_FULL.md and context/NEW_ENTRIES_FULL.md (all 330 gallery entries in full) and context/fullpack/REPOS_READMES.md. Know what exists. Never copy or drift toward an existing entry.
- context/round4_FINAL_PLAN.md, context/round5_FINAL_PLAN.md (see its Reshape section), context/round6_FINAL.md, context/round3_D_panel.md, context/round4/ (P1 to P4 panels), context/keyfree/OPTIONS.md, context/killchecks/ (including killchecks/behind_the_label with the data and the built store), context/smoke.rl, context/spike/, context/sources/.
These files record what was researched and decided. Treat them as the source of truth, and verify any fact again against live data before it goes into the product or the write-up.

## 2. The idea, in plain words
"Different company. Same plant."
A hospital buyer asks an AI agent for a backup supplier when a drug plant goes down. The agent must know that two products sold by different companies can come from the same factory. Relate holds the graph: labeler, product (NDC), the factory named on the FDA label (DUNS), and the FDA registrant. Typed Relate Cypher tools return a verdict, SAME_PLANT, SAME_REGISTRANT, NO_SHARED_SOURCE or UNKNOWN, plus the path that proves it. A plain answer names a backup that dies with the same plant. The graph agent catches it.

The opening case: Hurricane Helene flooded Baxter North Cove. Fenwal's ACD-A label names North Cove as its factory. Fresenius Kabi Canada's letter says its ACD-A "is manufactured at the Baxter North Cove facility", and a stockout followed. Open the demo on the real label image with the factory line circled, then show the agent's verdict and path, with the "it was in the footnote" beat: the brand says Fenwal, the label's factory line says North Cove. The second case is Pfizer Rocky Mount (the letter's products and their labelers, counts in context/killchecks/behind_the_label/RESULT.md and round4/FINAL_PLAN.md). Check every claim against live FDA data and keep the opening only if it holds. If a claim fails, open with Rocky Mount and say so.

Decisions already made (rounds 4, 5, 6). Do not reopen them without strong evidence:
- Keep this idea. Rounds 5 and 6 searched hard for something better, including design, graphics and agent memory, and found nothing that clearly beats it. Agent memory is the most crowded space in the gallery. Design is empty because its graphs are shallow.
- Drop the SAME_API_SITE verdict. Public labels rarely name the ingredient site, so it would mostly say UNKNOWN. Report UNKNOWN honestly where the label names no factory (about half of injectable labels).
- Add a tool called nearest_independent_source: a predicate-filtered shortest path (the 1.6.0 feature) over substitutes, labels and registrants that skips the plant and company that went down, and returns the closest source that shares nothing with it.
- Keep date-versioned labels in the store: each label edge carries the dates the label version was in force, so the tool can say which plant the label named on the event date. This is a path-level diff on public data that no gallery entry does.
- Use --classify to gate any free-form Cypher an agent writes. Use import --graph-type and keep DUNS as text (an earlier import dropped a leading zero: 023648251 became 23648251). Confirm each 1.6.0 feature actually works on 1.6.0 before relying on it. The box has 1.5.0, so install 1.6.0 first. The docs disagree about WASM transactions and statement timeouts, so test those before building around them.
- The headline comparison is a frozen, hashed question set answered by three agents: a pandas or DuckDB code-sandbox agent over the same tables, an agent writing free-form Cypher, and an agent using typed Relate tools. Same model, same budget, same schema notes. Publish the real result whatever it is. A tie is a valid, honest result. Never tune the questions after seeing answers. No gallery entry has a code-sandbox baseline, which is why this matters. Credit the published prior numbers by citation only (N40 Vestigium: its agent's own Cypher scored 54% at 39 times the tokens; N36 Red Thread; both in NEW_ENTRIES_FULL.md).
- Credit by name, on the first screen of the README: ProPublica Rx Inspector (https://www.propublica.org/article/rx-inspector-fda-generic-drug-tool-methodology, which matched products to factories using FDA establishment identifiers and DUNS), Galdin 2023 (working paper, no DOI, cite as a working paper), and #131 Same Batch for the same-upstream-source path pattern. Add the contrast line for #97 No Substitute: "#97 asks whether a substitute exists; we ask which plant it shares." Do not sell "different suppliers share plants" as a discovery. Sell the decision: the check an agent runs at the moment a buyer picks a backup.
- Mask any registrant name that looks like a private person.

## 3. What the judges score (official weights, from RULES_FULL.md)
- Relate and connected context: 30. The graph must carry the reasoning. Use Relate for what it is uniquely good at: embedded single .rl file, Cypher 25 paths, quantified patterns, filtered shortest paths, read-only MCP, the same engine in the browser (WASM), graph types, --classify.
- Functionality and completeness: 25. Everything advertised works, end to end, from a clean start.
- Usefulness: 20. A named real user (hospital pharmacy buyers and supply chain staff), a real decision, truth from an outside record (the dated Fresenius Kabi letter, FDA records).
- Documentation and reproducibility: 15. A fresh clone reproduces the headline. A criterion-to-command table. A numbers page that maps every figure to its query and test.
- Creativity: 10.
The judges bring their own LLM keys, and the rules require a persistent store and the repo topic relate. Read RULES_FULL.md again for every rule that applies and build to all of them. The two leaders to beat are #216 First Call and #288 UNLOCK. Read their entries and READMEs fully and make ours stronger on every criterion: a cleaner judge page, a criteria-to-command table, a measured agent result with fair baselines, outside truth, and visual polish.

## 4. The key-free judge experience (design for it from the start)
Judges must be able to explore without any setup or key. Build these tiers (details in context/keyfree/OPTIONS.md):
- Tier 0: a hosted static page with Relate WASM. Each recorded agent tool call is re-run live in the browser against the graph and checked with SHA-256 against the recording. Typed tools are also usable by hand. The page opens on the Fenwal label. WASM cannot open a .rl file, so the page builds the same graph from JSON, with a row-parity test against the .rl store.
- Tier 1: local MCP (relate serve --mcp stdio --read-only) with a small local model through Ollama (for example qwen3:1.7b; verify what runs). Typed tools matter most here: small models did far better with typed tools than with free-form Cypher.
- Tier 2: bring your own key. A .env.example, the provider and model named (look up the real current model id before writing it, do not guess), and the key never committed.
Every number on screen has a recorded source and a test.

## 5. How to work: you lead a team of separate Claude Code sessions
You are the CTO. Do NOT use the Task or Agent subagent tool at all. Instead create separate Claude Code sessions, each with its own persona and expertise, and coordinate them through files in this repo (a team/ folder with one brief and one output file per role, plus STATUS.md). Start each as its own tmux window, for example:
  tmux new-window -t relate-cto -n <role> "claude --model opus --effort high --permission-mode auto --disallowedTools Task Agent"
then send it its persona prompt, or run one-shot work with claude -p using the same flags. Each session runs the strongest Opus (the opus alias) with effort medium to high depending on the work. Every session must read CLAUDE.md and the context files it needs. Sessions finish their work, write results to files, and you review, merge and challenge them. Personas:
1. Knowledge graph expert: the schema, relationship types, versioned labels, what the graph can and cannot say, and how to keep the graph honest.
2. Database and Relate expert: works from the full Relate docs, not overviews. Query design and performance, 1.6.0 features, import, graph types, MCP, WASM, limits, and the exact commands in the README.
3. Research lead: reads recent papers, methods, algorithms and strong recent implementations on drug supply chains, shared-source risk, graph agents and agent evaluation. Brings back what helps. Every citation must be real and verified on Crossref or arXiv. Anything unverifiable is left out.
4. UI and UX designer with human taste: custom elements, Canva-quality visuals, hand-made-looking diagrams (draw.io or Lucid feel), smooth scrolling, real accessibility and design practice. Nothing that looks AI-generated: no stock gradients, no emoji decoration, no generic card grids.
5. Full stack engineer: the ingest, the store, the tools, the MCP server, the agent loop, the hosted page, the build and the tests.
6. Testing and QA engineer: fresh clone, clean browser, the whole judge path end to end, every README command, every number on the numbers page, accessibility, broken links.
7. ML and AI engineer: the agent, the question set, the three-way comparison harness, the replay recorder with hash checks, honest statistics (confidence intervals, no peeking).
Challenge each other. Have the QA and research sessions attack the work of the others. Iterate until it is excellent.

## 6. Deliverables
1. The working product in this repo: ingest, store, typed tools, MCP server, agent, tests.
2. A hosted key-free demo judges can explore (built and tested locally, ready to publish).
3. The README, in a senior researcher's paper-repo style: problem, method, results, limits, reproduction, a criterion-to-command table, credits, hand-made-looking diagrams.
4. The Devpost write-up draft.
5. The demo video: script, shot list and assets, built with HyperFrames and an open-source voice. The first seconds show the real Fenwal label, the circled factory line, and the verdict.
6. A final judge-panel review of the whole entry (several personas scoring each criterion on the official weights, as harshly as real judges), then fix what it finds. Only then say it is done.

## 7. Writing rules for everything we write
Natural human voice in Hotragn Pettugani's tone: plain, direct, specific, first person where it fits. No em dashes and no en dashes anywhere (use commas, periods, colons). No AI jargon and no slop (no "delve", "leverage", "seamless", "robust", "game-changing", "unlock", "revolutionize"). Short sentences. Only real, verified facts and numbers. Never invent a number, quote, source, licence or result. Label estimates as estimates. Cite only pages you opened. If a check fails, report it plainly.

## 8. Safety
Never commit secrets or keys. Make nothing public: no public repo push, no GitHub Pages publish, no Devpost submission, no social posts, no emails, until Hotragn approves. Prepare everything fully so it is ready to go. Keep the repo private or local only. Use only real public data under its licence. No personal data about private people.

## 9. Progress
Keep STATUS.md in the repo root current: what is done, what is next, what each session is doing, any real result (including bad ones), and anything that needs Hotragn (approvals, logins, a missing key). Update it after every meaningful step. If you are blocked on something only Hotragn can do, write it at the top of STATUS.md and continue with everything else.

## 10. Tech stack, writing, and skills (added by Hotragn)
- The team chooses the product's tech stack itself. Decide it from the judgment of the expert personas and the current market, and write down why in team/STACK.md. Pick what makes the product best, not what is easiest.
- Writing rule, stated strongly: all writing (README, UI copy, write-up, code comments, video script) must be natural human language that anyone can understand. No em dashes. No vague AI phrasing. No AI slop. Read it aloud: if it sounds like a brochure or a chatbot, rewrite it.
- Skills and plugins installed in Claude Code on this box (run /reload-plugins in a session if they are not visible; sub-sessions you start get them too):
  - pstack (Lauren Tan's pack from github.com/cursor/plugins, installed as pstack@cursor-plugins, version 0.15.51). Commands are prefixed /pstack:. Use /pstack:poteto-mode as the default entry for non-trivial work. Use /pstack:unslop and /pstack:technical-writing for all writing. Also use /pstack:interrogate, /pstack:architect, the /pstack:principle-* skills (for example principle-prove-it-works), /pstack:benchmark-checklist for the comparison numbers, /pstack:statechart, /pstack:tdd, /pstack:blast-radius, /pstack:show-me-your-work, /pstack:make-bot-ui and /pstack:figure-it-out where they help. Its /pstack:swarm and /pstack:arena may try to spawn subagents. Do NOT use them through the Task or Agent tool. If you want their effect, do it with separate Claude Code sessions (tmux windows or claude -p) as described in section 5.
  - Superpowers (obra/superpowers, superpowers@claude-plugins-official, version 7.0.2): brainstorming, planning, test-driven-development, systematic-debugging, verification-before-completion and code-review skills.
  - hyperframes, hyperframes-cli, hyperframes-registry, media-use and style-sampling (in ~/.claude/skills) for the demo video and visuals; and the design, figma, canva, github, browser-use, modern-web-guidance, exa, tavily and langfuse plugins.
  The no-subagent rule still applies: skills are fine, the Task and Agent tools are not.

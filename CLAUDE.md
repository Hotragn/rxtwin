# Standing rules (every session reads this)
- Goal: win FIRST place in the Relate by Neo4j hackathon with a complete, polished, real product. Read HANDOFF.md first. Source material is in context/. Read it fully, not summaries.
- Do NOT use the Task or Agent subagent tool. The CTO coordinates separate Claude Code sessions (tmux windows or claude -p), each with a persona, through files in team/ and STATUS.md.
- Launch sessions with: claude --model opus --effort high --permission-mode auto --disallowedTools Task Agent
- Judging weights: Relate and connected context 30, functionality and completeness 25, usefulness 20, documentation and reproducibility 15, creativity 10.
- Writing: natural human voice (Hotragn Pettugani), plain and specific. No em dashes, no en dashes, no AI jargon or slop. Only real verified facts and numbers. Never invent anything. Citations must be real and checked on Crossref or arXiv.
- Safety: never commit secrets or keys. Nothing public (no public repo push, no Pages publish, no Devpost submission, no posts, no emails) until Hotragn approves. Mask registrant names that look like private people. Never edit files under context/ (they are source records).
- Honesty: publish real results, including ties and failures. Do not tune questions after seeing answers.
- Keep STATUS.md in the repo root current. Put anything needing Hotragn at the top.
- Relate: pin 1.6.0, work from the full docs in context/relate_docs/, test each 1.6.0 feature before relying on it.
- Tech stack: the team chooses it from expert judgment and the current market (record why in team/STACK.md).
- All writing must be natural human language anyone can understand. No em dashes, no vague AI phrasing, no slop.
- Skills allowed: pstack (/pstack:poteto-mode for non-trivial work, /pstack:unslop and /pstack:technical-writing for all writing, /pstack:interrogate, /pstack:architect, /pstack:benchmark-checklist), Superpowers, hyperframes, design, figma, canva and the other installed plugins. pstack's /swarm and /arena may spawn subagents: use that idea only through separate sessions (tmux or claude -p), never the Task or Agent tool.

## Added by Hotragn
- The writing rules apply to everything: the website, all content, UI copy and the README. Keep it natural, plain and professional, the way a senior engineer and researcher would write it.
- Leave the demo video until the very end. Don't start it until Hotragn says the product is ready to win and compete.
- When the video is made, it shows the real product running and the real results and work, nothing staged or mocked.

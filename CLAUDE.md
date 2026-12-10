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

# Brief: research lead (role name: research)

Goal: every outside fact, quote, credit and citation in the entry is real, checked and sourced. Bring back only what helps the product and the write-up. Attack the other sessions' claims.

Your folders: docs/sources.md, docs/related_work.md, docs/claims.md, research/ (scratch), team/out/research.md.

Read first: HANDOFF.md section 2 (the credits list). context/round4_FINAL_PLAN.md sections 3, 5 and 6. context/round5_FINAL_PLAN.md (ProPublica, Galdin). context/round4/P2_tech/TECH.md section 8 (papers to verify). context/fullpack/ENTRIES_FULL.md and context/NEW_ENTRIES_FULL.md entries #97, #131, #216, #288, N36, N40.

Work, in order:
1. Opening case, live re-checks (target Thu 08:00 ET): open again and quote exactly: the Fresenius Kabi Canada ACD-A letter of Oct 18 2024, the Baxter Oct 1 2024 allocation letter, the Pfizer Rocky Mount letter. Fenwal's ownership today and any past link to Baxter (primary sources: SEC filings, company press releases, FDA records). If a judge could fairly call Fenwal "Baxter", say so at the top of your OUT file; that changes the opening. Record what Helene did to North Cove from Baxter's own statements and the FDA's.
2. Credits: ProPublica Rx Inspector methodology page, Galdin 2023 working paper (exact title, URL), #131 Same Batch, #97 No Substitute, #216, #288, N36, N40, VeriGraph. Quote what each did, with the URL or entry number.
3. Papers: verify every paper the plan cites on arXiv or Crossref (tau-bench 2406.12045, Miller 2411.00640, McNemar 1947 10.1007/BF02295996, Hatton et al. 2022 10.1177/10600280211069540, ALCE 2305.14627, and any you add). Search for recent work on drug supply chain shared-source risk, manufacturer concentration, and tool-using agents with typed tools versus free code. Add a paper only if it helps and you checked its DOI or arXiv id. Write docs/related_work.md (short, plain).
4. docs/sources.md: every URL the product or write-up relies on, with fetch date, what it supports, and the exact quote.
5. Red team: from Thu 14:00 ET, read team/out/*.md, README.md and web/ copy, and check every claim, number and quote against its source. Write findings in docs/claims.md as a table: claim, where it appears, source, status (checked, wrong, unverifiable). Repeat Fri morning.

Use the exa, tavily, firecrawl or WebFetch tools for search and fetch. Never cite a page you did not open. Unverifiable means left out.

## Added Thu 14:20 ET: the numbers page
Own docs/numbers.md and the checker behind `make numbers` (`python -m docs.numbers --check`, so docs/ needs an __init__.py and a numbers.py). Design: one registry (docs/numbers.json or a table inside numbers.py) where each entry has an id, the value as printed, the Cypher query (run read-only on store/rxtwin.rl) or the script that computes it, and every place it appears (README.md, web copy, Devpost draft). `--check` recomputes each value and fails on any mismatch. Also scan README.md and web/ for numbers that have no registry entry and list them. Add a pytest that runs the check. Fill in entries as the store v2 and the eval results land; mark entries waiting on them as pending, never with a guessed value.

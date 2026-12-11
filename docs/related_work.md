# Related work

Short and plain. Every paper here was resolved on arXiv or Crossref and its abstract read; every web page was opened. Quotes and ids are in docs/sources.md, sections 5 and 6. Proving commands: `python3 -I research/recheck.py` and `bash research/check_papers.sh`.

## Finding the plant behind a drug

Other people have already joined drug labels to plants. RxTwin does not claim that join as new.

- **ProPublica, Rx Inspector (Dec 2025).** ProPublica matched "more than 39,250 products to a manufacturing facility" using FDA registration data, which carries both the FDA Establishment Identifier and the DUNS number, and traced repackaged drugs back "to the original label using the source NDC code." It covers generic drugs only. RxTwin uses the same kind of join. What it adds is where the join is used: inside a tool an agent calls when a buyer picks a backup, with the dates each label version was in force.
- **Galdin (2023, working paper, no DOI).** Galdin linked sterile injectables to plants through US import customs records and found that drugs offshored to South-East Asia were "56% more likely to face shortages." Her question is what causes shortages across a market. Ours is narrower and made at one moment: does this backup come from the plant that just went down?
- **Hatton, Leighton and Englander (2022).** They placed US drug manufacturing by country over 2011 to 2020 from FDA's establishment list, the NDC directory and DailyMed labels, and recommended that labels "prominently include the manufacturer and location." The factory line RxTwin reads is that kind of disclosure, where it exists.
- **Socal, Ahn, Greene and Anderson (2023).** For generic active ingredients sold in the US, "About a third of APIs were manufactured by a single facility," and more than one in five had three or fewer API makers even when four or more companies sold the finished drug. That is the same shape as our problem one step further up the chain. RxTwin only reads the plants that make the finished product, because public labels rarely name the ingredient plant.

## Agents over structured data

- **CodeAct (Wang et al., 2024).** Agents that act by writing Python did better than agents calling JSON or text tools, "up to 20% higher success rate" across 17 models. This is the reason RxTwin's evaluation includes an agent with a pandas and DuckDB sandbox over the same tables. A code agent is a strong baseline, and it may tie or win.
- **Text2Cypher (Ozsoy et al., 2024).** Large language models writing Cypher "often struggle to capture complex nuances, resulting in incomplete or incorrect outputs" without fine-tuning. RxTwin's free-form Cypher arm tests this on our graph; the typed tools are the alternative.
- **StructGPT (Jiang et al., 2023).** Fixed functions read evidence from structured data and the model reasons over what they return. RxTwin's typed tools follow the same split: Cypher templates fetch the path, the model explains it.
- **VeriGraph (first place, HackwithBay 3.0, 2026).** Its verdicts were computed from measurements so "the model literally cannot write a verdict the numbers don't support." RxTwin's verdicts (`SAME_PLANT`, `SAME_REGISTRANT`, `NO_SHARED_SOURCE`, `UNKNOWN`) come from fixed Cypher in the same spirit.

## How we measure

- **pass^k, from τ-bench (Yao et al., 2024):** the chance an agent gets the same item right on every one of k tries. It rewards agents a buyer could rely on, not ones that are right on average.
- **Error bars (Miller, 2024):** confidence intervals for eval scores, clustered when items share a source and paired when two arms answer the same items.
- **McNemar (1947):** the paired test for two arms answering the same questions.
- **Citation precision and recall (ALCE, Gao et al., 2023):** whether each claim in an answer is backed by the evidence the agent cited.

## Entries in this hackathon we build on

- **#131 Same Batch** traces two products back to the same FDA recall with an ANY SHORTEST path. RxTwin's same-source path is that pattern applied to plants.
- **#97 No Substitute** serves the same pharmacy user and asks whether any equivalent pack is off the shortage list. #97 asks whether a substitute exists; we ask which plant it shares.
- **#216 First Call** replays recorded tool calls with hashes, compares its graph agent with a flat-files agent (four file tools over the raw downloads), and says plainly that "A recursive SQL query could return these rows too." It also ran a small open model on graph tools in the browser. RxTwin's baseline differs in one way: it can run code (pandas and DuckDB), not only read files.
- **#288 UNLOCK** counts "confidently wrong" answers. We use the term and credit it.
- **N36 Red Thread** and **N40 Vestigium** published graph-versus-text and rules-versus-free-Cypher agent numbers before us. N40 reports 54% for "the agent's own Cypher" against 100% for its rule-backed agent, on its own task. We cite those as their results, not ours.

## What we do not claim

- That different companies sharing a plant is a discovery. ProPublica and Galdin showed the data first.
- That typed tools beating free-form Cypher is a first. N40 published that kind of number before us.
- That a graph is required. A recursive SQL query or a pandas script can do these joins. The graph returns the path that proves the verdict, and the evaluation tests whether that matters to an agent.

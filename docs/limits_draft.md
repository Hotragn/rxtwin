# Limits (draft for the README)

<!-- MERGED into README.md "Limits" (CTO, a19e601): the README is the live text; this draft is kept for the record. Numbers measured on store v2 (11,860 nodes, 38,303 relationships). Every number here is in docs/numbers.json and `make numbers` checks this file. -->

## Limits

**Many labels name no factory.** The store holds 8,809 in-scope injectable products with a current label. For 4,080 of them (46.3%), the label names no site that manufactures the product, so RxTwin answers `UNKNOWN` and gives the reason. It does not guess. Of those 4,080:

- 979 name a site that packs, labels, relabels or repacks the product, but none that makes it. That is 11.1% of the 8,809.
- 53 name only a site whose operation is "positron emission tomography drug production". RxTwin counts only the "manufacture" operation as a factory, so these PET drugs come back `UNKNOWN` even though the label names where they are produced.
- 2,948 name no establishment for the product at all.

Another 4 products in scope have no label on record in the store. RxTwin says so instead of answering.

**One shared factory is enough for `SAME_PLANT`.** 602 of the 4,729 products that name a factory name more than one. A label does not say which site made a given bag or vial, or how supply splits between sites. So two products that share one of several factories get `SAME_PLANT`, even if most of one product's supply comes from somewhere else. The path in the answer shows which factory they share.

**A label names the factory for the finished product.** Sites that make the active ingredient appear with the operation "API manufacture". The tools do not judge them, so two products can get `NO_SHARED_SOURCE` and still depend on one ingredient plant.

**Labels can lag the plant.** The establishment list in a label is what the labeler filed for that version. It changes only when the labeler publishes a new version. RxTwin dates each factory edge by the label versions on DailyMed, so a question about a date gets the label in force that day, not the plant's real schedule. The Fenwal case shows the gap. Version 7 of the 1000 mL bag's label prints "LABEL ISSUE DATE 07/2023". Its effective date in the label file is Nov 25, 2025, and DailyMed published it on Nov 26, 2025, which is the date the store uses. Version 6, in force on the Helene date, printed Baxter's Deerfield, Illinois address while its structured data named the Marion plant.

**Allocation letters are allocation lists, not proof of where a product is made.** Baxter's letter of October 1, 2024 put a list of product codes on allocation "In follow-up to Baxter's communications this week regarding the impact of Hurricane Helene on our North Cove, NC facility". It does not say each product on the list was made at North Cove, and RxTwin does not treat it as if it did. The outside record that names the plant for Fenwal's ACD-A is Fresenius Kabi Canada's letter of October 18, 2024.

**A substitute is a therapeutic class, not a switch.** `SUBSTITUTE` joins single-ingredient injectable drugs that share an ATC level 4 class in NLM's RxClass. Drugs in one class are not interchangeable for a given patient. When `nearest_independent_source` crosses a substitute edge, it shows a candidate for a pharmacist to review, not a replacement.

**The eval checks the agents against our own graph.** The answer keys are computed from the same tables and store the agents read, twice: once in plain Python and once in Cypher written apart from the tool templates. So the eval measures whether an agent reads the graph correctly, not whether the graph is right about the world. Four of the 90 test questions start from an outside list: two from Pfizer's January 2024 letter listing Rocky Mount products, and two from DailyMed labels (Omidria under two labelers, and the ACD-A products on the day Helene hit). Their answer key is still what the graph says. The outside list is stored with the question as a check on our data, and no agent is graded against it. On both Pfizer questions the graph names the same 12 products as the letter, of the 14 it lists; the other 2 are not in our data.

**One snapshot.** The store is built from openFDA's NDC file (last updated Dec 9, 2026), DailyMed labels (fetched Dec 8 to Dec 11, 2026) and FDA's registration list (fetched Dec 10, 2026). Questions about past dates use past label versions from DailyMed, and those versions are on record only from the date each was published.

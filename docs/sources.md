# Sources

Every outside page the product or the write-up relies on. Each entry has the URL, the date and time I opened it, what it supports, and the exact words relied on. Quotes are copied from the file I downloaded, not from a summary. SHA-256 is of the file as downloaded, so anyone can check they got the same bytes.

Company letters are cited and linked, never copied into the repo. People who signed letters are not named anywhere in this entry.

Opened by the research session on Thu Dec 10 2026 between 02:08 and 02:15 ET unless a row says otherwise.

## 1. The opening case: Hurricane Helene and Baxter North Cove

### 1.1 Fresenius Kabi Canada, ACD-A backorder letter, Oct 18 2024
- URL: https://fresenius-kabi.com/content/dam/fresenius-kabi/ca/documents/product-supply-updates/2024/english/ACD-A%20Backorder%20Notification%2010.18.2024%20EN.pdf
- SHA-256: a6dd386ec4a67659d93ea0c8178283633bbbda93cef3231b955297dc04fd7be8 (1 page, PDF created Oct 19 2024)
- Supports: a supplier other than Baxter told its customers that its ACD-A is made at North Cove, and gave a stockout date.
- Quotes:
  - "Fresenius Kabi Canada regrets to advise that we are encountering a supply interruption on our Anticoagulant Citrate Dextrose USP Formula A 1000 mL effective Oct 21, 2024 until further notice."
  - Table row: "C4B7891X Anticoagulant Citrate Dextrose USP Formula A 1000 mL Oct 21, 2024"
  - "Baxter International is a supplier to Fresenius Kabi for this product, which is manufactured at the Baxter North Cove facility located in Marion, NC."
  - "Baxter's North Cove facility was significantly impacted by the rain and storm surge from Hurricane Helene, which was unprecedented in Western North Carolina."
- Does not say: the word "Fenwal", or any US NDC.

### 1.2 Fresenius Kabi Canada, ACD-A availability update, Oct 31 2024
- URL: https://fresenius-kabi.com/content/dam/fresenius-kabi/ca/documents/product-supply-updates/2024/english/ACD-A%20Backorder%20Notification%2010.31.2024%20EN.pdf
- SHA-256: f957ec9534495147f809872fdfa559b0dc47983b8345c0c397d3525cedab9eef
- Supports: the shortage went on after Oct 21, and the Canadian product has DIN 00788139.
- Quotes:
  - Table row: "C4B7891X 00788139 Anticoagulant Citrate Dextrose USP Formula A 1000 mL"
  - "Open orders placed in Sep and Oct 2024 have been partially filled with 30 days supply based on historical monthly demand."
  - "Given the unprecedented impact of Hurricane Helene on the supplier plant, we anticipate continued supply interruption on Anticoagulant Citrate Dextrose USP Formula A 1000 mL in the coming months."

### 1.3 Health Canada Drug Product Database, DIN 00788139
- URL: https://health-products.canada.ca/api/drug/drugproduct/?din=00788139&lang=en&type=json and https://health-products.canada.ca/api/drug/status/?id=11376&lang=en&type=json
- SHA-256 as fetched Dec 10 2026 14:11 ET: drugproduct 63c60d0d16b4e19d2985403758a77caeb5fdba772276153f0d66d11f54b4b526, status 64967ea3caaf4631465a3ad8afabfeec0aedd3bcf0dee33c90346a673e8dd0e0. Proving command: `python3 -I research/recheck.py hc_dpd hc_dpd_status`.
- Supports: the Canadian product in the letters is a Fresenius Kabi product.
- Values: brand_name "ANTICOAGULANT CITRATE DEXTROSE SOLUTION USP (ACD) FORMULA A", descriptor "FOR USE WITH CYTAPHERESIS DEVICE ONLY", company_name "FRESENIUS KABI AG", status "Marketed".

### 1.4 Fenwal ACD-A label, NDC 0942-0641 (DailyMed)
Two label set ids carry this NDC. Both name the same plant.

| Set id | Version | Effective | In force on September 26, 2024? | Plant named (SPL establishment, operation MANUFACTURE) |
|---|---|---|---|---|
| ab19b011-0a51-4f04-9881-d9fc7cae95ae | 6 | 2022-02-11 | yes (v7 replaced it Nov 2025) | Baxter Healthcare Corporation, DUNS 059140764 |
| ab19b011-0a51-4f04-9881-d9fc7cae95ae | 7 | 2025-11-25 | no (current) | Baxter Healthcare Corporation, DUNS 059140764 |
| 22805f0d-ba58-41ea-b245-19980abcda22 | 6 | 2022-02-11 | yes (still current) | Baxter Healthcare Corporation, DUNS 059140764 |

- URLs: https://dailymed.nlm.nih.gov/dailymed/services/v2/spls/ab19b011-0a51-4f04-9881-d9fc7cae95ae.xml (v7), https://dailymed.nlm.nih.gov/dailymed/getFile.cfm?setid=ab19b011-0a51-4f04-9881-d9fc7cae95ae&type=zip&version=6 (v6), https://dailymed.nlm.nih.gov/dailymed/services/v2/spls/22805f0d-ba58-41ea-b245-19980abcda22.xml, history at `.../spls/{setid}/history.json`
- SHA-256: v7 9f380503b53e71c897e724c6f3c898872b54efbd88a8c03b74ec0d6ac2f9b6ed, v6 XML 9407eb3705c2d0206138ad04a1517859e2a45fa723ff4b3d84c0bd9c3a10e66c, 22805f0d 972048911c7b4211980fd735689b7404e7590f7aa135c678fa9f052b7b52c134
- Labeler on all three: Fenwal, Inc., DUNS 794519020.
- Printed label text, current v7 (label issue date 07/2023): "CODE 4B7891X NDC 0942-0641-04 1000 mL Fenwal" and "Manufactured by: Baxter Healthcare Corporation 65 Pitts Station Rd. Marion, NC 28752 USA Manufactured for: Fenwal, Inc. Lake Zurich, IL 60047 USA".
- Printed label text, set 22805f0d v6, the 500 mL bag, in force on Sep 26 2024 and still current: "CODE 4B7898Q NDC 0942-0641-03 500 mL" and "Manufactured by: Baxter Healthcare Corporation 65 Pitts Station Road Marion, North Carolina 28752".
- Printed label text, set ab19b011 v6, the 1000 mL bag, the version in force on Sep 26 2024 (label issue date 05/2008): "Manufactured by: Baxter Healthcare Corporation Deerfield, IL 60015 USA Manufactured for: Fenwal, Inc. Lake Zurich, IL 60047 USA". This version's printed text does not say Marion. Only its structured establishment record (DUNS 059140764) points to the Marion plant. So on the event date, the 1000 mL bag's label did not print the plant and the 500 mL bag's label did.
- What the product is for, printed on v6: "FOR USE WITH CYTAPHERESIS DEVICE ONLY NOT FOR DIRECT INTRAVENOUS INFUSION".
- The US product code 4B7891X matches the Canadian code C4B7891X. That corroborates that the Canadian bag and the US bag are the same product line. It does not prove they are the same item, so we say "corroborates", never "confirms".

### 1.5 FDA Drug Establishments Current Registration Site (DECRS)
- URL: https://www.accessdata.fda.gov/cder/drls_reg.zip (downloaded Dec 10 2026 02:12 ET; files inside dated Dec 9 2026)
- SHA-256 of the zip: 56619db2a8be607a817d33776fdada2d72614d2596857c73c3d5c52f7c1a6750
- Supports: DUNS 059140764 is Baxter's Marion, NC plant, and DUNS 093132819 is Hospira's Rocky Mount plant.
- Rows (contact columns left out):
  - FEI 1025114, DUNS 059140764, "Baxter Healthcare Corporation", "65 Pitts Station Rd, Marion, North Carolina (NC) 28752, United States (USA)", operations "ANALYSIS; API MANUFACTURE; LABEL; MANUFACTURE; PACK; STERILIZE", registrant "Baxter Healthcare Corporation" 005083209.
  - FEI 1021343, DUNS 093132819, "Hospira, Inc.", "Highway 301 North, Rocky Mount, North Carolina (NC) 27801, United States (USA)", operations "ANALYSIS; LABEL; MANUFACTURE; PACK", registrant "Hospira, Inc." 141588017.
- The DECRS row says "Marion", not "North Cove". The link from that address to the name North Cove comes from Baxter (1.7) and Fresenius Kabi (1.1), which both put North Cove in Marion, NC.

### 1.6 Baxter allocation letter, Oct 1 2024
- URL: https://sponsors.aha.org/rs/710-ZLL-651/images/Allocation%20Letter_HH_10.1.2024%20FINAL.pdf?version=0
- SHA-256: e8d02963eb9f6f3185ef4af431db6ef4b4bbf27bb2ddd972b46b2edca807a6ba (7 pages)
- Supports: Baxter's own allocation list after Helene does not include ACD-A.
- Quotes:
  - Title, in two parts around a dash: "Product Allocations" and "Hurricane Impact on Baxter's North Cove, NC Facility"
  - "we are implementing allocations on the product codes listed in this letter, effective immediately."
  - "In follow-up to Baxter's communications this week regarding the impact of Hurricane Helene on our North Cove, NC facility, we are implementing allocations on the product codes listed in this letter, effective immediately." The letter does not say where each listed product is made.
  - Date line: "October 01, 2024"
  - Categories: BREVIBLOC Premixed Injection, Cardioplegic Solution, Clinimix, Intravia Empty Bags, Irrigation Bag Solutions, Mini-Bag Plus, Sterile Water and Dextrose for Injection, Viaflex IV Solutions (large and small volume), Viaflo IV Solutions.
  - "Additional information on Peritoneal Dialysis products will be following shortly"
- Checked by text search of all 7 pages: no "ACD", "anticoagulant", "citrate", "Fenwal" or "0942" appears.
- What we must not say: that the letter "missed" ACD-A. It is Baxter's allocation list for Baxter's own product codes. Fenwal's bag is sold under Fenwal's code.

### 1.7 Baxter press release, Sep 29 2024
- URL: https://www.baxter.com/baxter-newsroom/baxter-provides-update-north-cove-nc-facility-and-hurricane-helene-relief-plans
- SHA-256: 8346f4e455ce8834e4b3c4fcbd4c1ca4c7f045dd1a8f4b6c83b3088cd1d1aa44 (HTML, may change as the site changes)
- Supports: what Helene did to North Cove, in Baxter's words.
- Quotes:
  - "Published Date: 29 Sep 2024"
  - "Baxter's North Cove facility affected by flooding and currently closed for production as the company assesses extent of the impact"
  - "on the operations of its North Cove facility in Marion, N.C."
  - "The heavy rain and storm surge triggered a levee breach, which led to water permeating the site. The bridges accessing the site have also been damaged."
  - "Opened in 1972, North Cove is Baxter's largest manufacturing facility and includes more than 2,500 employees. The site primarily manufactures intravenous and peritoneal dialysis solutions and is the largest manufacturer of these solutions in the United States."

### 1.8 Baxter, Hurricane Helene summary, final update May 13 2025
- URL: https://www.baxter.com/baxter-newsroom/hurricane-helene-updates
- SHA-256: cacd88487c64891848f781f5e03a4829e46285227d356681b06f8a642c296e4c (HTML)
- Quotes:
  - "Baxter's North Cove manufacturing site was significantly impacted by the rain and storm surge in late September 2024 from Hurricane Helene, which was unprecedented in Western North Carolina and resulted in water flooding the facility."
  - "Today, we are proud to announce that our inventory levels are restored and therefore allocations have been removed for virtually all IV Solutions product codes manufactured at North Cove. This update follows the February announcement that North Cove had returned to pre-hurricane production levels, less than five months after the storm."

### 1.9 FDA Roundup, Oct 11 2024
- URL: https://www.fda.gov/news-events/press-announcements/fda-roundup-october-11-2024
- SHA-256: 9956d693239937cd8a573cd6771f7c94df39e30dd757aaefba2f99e1516bcbb6 (HTML)
- Quotes:
  - "Today, the FDA has issued an immediately-in-effect guidance, Temporary Policies for Compounding Certain Parenteral Drug Products, for compounders to help fill the gaps from the impact of Hurricane Helene on Baxter International's North Cove facility."
  - "The agency now considers Dextrose 70% IV solution, Lactated Ringers IV Solution, and Peritoneal Dialysis Solution to not be commercially available in adequate supply to meet national demand."

### 1.10 FDA Roundup, Oct 18 2024
- URL: https://www.fda.gov/news-events/press-announcements/fda-roundup-october-18-2024
- SHA-256: 1f8121adadf0981b0a81e037cf3be4593c5f3ebd9a1a180971543141c65419da (HTML)
- Quote: "This week, FDA continues ongoing efforts to increase access and supply of IV and peritoneal dialysis (PD) fluids following Hurricane Helene-related damage to Baxter International Inc.'s facility in Marion, North Carolina. Specifically, FDA acted quickly to conduct scientific and regulatory assessments to help facilitate the temporary importation of 23 different IV and PD fluids from five Baxter facilities around the world."
- Note: FDA's "Baxter's manufacturing recovery" page (https://www.fda.gov/drugs/updates-2024-hurricane-season/hurricane-helene-baxters-manufacturing-recovery-north-carolina) returned HTTP 404 on Dec 10 2026. Do not link it.

### 1.11 National Hurricane Center, Tropical Cyclone Report: Hurricane Helene (AL092024)
- URL: https://www.nhc.noaa.gov/data/tcr/AL092024_Helene.pdf (opened Dec 10 2026, 11:20 ET)
- SHA-256: 1c26d49eb1c57032c2297c064038a6cb8363660ef044175eb0c72017f417c2cb
- Supports: the timing of the storm. It does not name Baxter or the plant.
- Quotes:
  - Landfall "about 10 n mi southwest of Perry, Florida, around 0310 UTC 27 September" (11:10 pm EDT on Sep 26).
  - Helene "produced a prolonged period of heavy rainfall from 25" to 27 September (the source writes the range with a dash).
  - "the first weather-driven flash flood emergency was issued at 0739 UTC 27 September as the core of Helene approached the western Carolinas."
  - "Rainfall amounts of 20 to 30 inches occurred over a large area within the mountainous region of western North Carolina."
- What no source gives: the day North Cove flooded. Baxter says "late September 2024". Write "late September 2024", or call 2024-09-26 the landfall date.

## 2. Who Fenwal is (ownership history)

### 2.1 Baxter FY2007 annual report, Form 10-K exhibit 13 (SEC EDGAR)
- URL: https://www.sec.gov/Archives/edgar/data/0000010456/000095013708002771/c22852exv13.htm
- SHA-256: 9e70f8074dec32f827e63c3551ad7d68672eec638115a9001107560f1de84dd1
- Supports: Fenwal Inc. is Baxter's former Transfusion Therapies business, sold in 2007, and Baxter kept making products for it after the sale.
- Quotes (Note 3):
  - "On February 28, 2007, the company divested substantially all of the assets and liabilities of its TT business to an affiliate of TPG Capital, L.P. (TPG), which established the new company as Fenwal Inc. (Fenwal), for $540 million."
  - "Under transition agreements, the company is providing manufacturing and support services to Fenwal for a period of time after divestiture, which varies based on the product or service provided and other factors, but generally approximates two years."
  - "The TT product line included products and systems for use in the collection and preparation of blood and blood components."

### 2.2 Fresenius, Jul 20 2012 and Dec 14 2012
- URLs: https://www.fresenius.com/sites/default/files/2021-11/IN_Fenwal_eng.pdf (SHA-256 8258a024abc26abfcfe9208c8203aaa5f825efa7fb11116cc75a41be570e80a2) and https://www.fresenius.com/sites/default/files/2021-11/Kabi_Fenwal_Closing_eng.pdf (SHA-256 66d5e976d2e1c8e525f28587d61da925eff5bb5973827993557bdd5e727f8e88)
- Quotes:
  - Jul 20 2012: "Fresenius Kabi has signed a definitive agreement to acquire Fenwal Holdings, Inc., a leading U.S.-based provider of transfusion technology products for blood collection, separation and processing, from TPG and Maverick Capital."
  - Dec 14 2012: "Fresenius Kabi has successfully closed the acquisition of Fenwal Holdings, Inc." and "Fenwal will be consolidated as of December 1, 2012."

Plain summary for the write-up: Fenwal was Baxter's blood business until Feb 2007, owned by TPG and Maverick from 2007 to 2012, and has been part of Fresenius Kabi since Dec 2012. In Sep 2024 its ACD-A label named Baxter's Marion plant as the plant that makes it.

## 3. The second case: Pfizer Rocky Mount

### 3.1 Pfizer Hospital US letter, Jan 17 2024 (hosted by FDA)
- URL: https://www.fda.gov/media/175558/download
- SHA-256: b1ffa24acdd228a5d1c96978877c2cb9496a37f3b0e8e68cce60667f9f2ff5a4
- Supports: the list of Rocky Mount products on Pfizer's emergency order process.
- Quotes:
  - Title: "Inventory Management Update for Pfizer Hospital Rocky Mount Products"
  - "On September 25, 2023, Pfizer announced that it had restarted the majority of its manufacturing lines at the Rocky Mount, North Carolina facility following severe damage from a tornado that occurred on July 19."
- Count, by hand from Tables 1 and 2 and the Appendix: 14 distinct product NDCs, all labeler code 00409 (Hospira): 00409-1141, -1775, -2344, -3294, -3299, -4092, -4910, -5555, -5820, -6625, -7295, -7391, -9104, -9157.

### 3.2 Pfizer press release, Jul 31 2023
- URL: https://cdn.pfizer.com/pfizercom/Rocky-Mount-Update-31JUL23.pdf
- SHA-256: 144506cf27462db80b2863d3888b253bc01e4ab850ee0b571fc77d5c1d8c0d87
- Quotes:
  - "a destructive tornado that damaged predominantly the warehouse portion of its Rocky Mount manufacturing facility on July 19."
  - "The Rocky Mount facility produces nearly 50 high-quality medicines including anesthesia, analgesia, and micronutrients."
  - "These medicines make up about 25 percent of Pfizer's sterile injectables used in U.S. hospitals, which equates to approximately 8 percent of the U.S. hospital supply." (supports calling Rocky Mount a sterile injectables plant)

### 3.3 Other labelers whose labels name the Rocky Mount plant
- Rayner Surgical Inc., Omidria, NDC 82604-600, set id f25d7a42-da2a-7310-e053-2995a90a590f v2 (effective 2023-07-07): manufacture establishments "Hospira" DUNS 093132819 and "Patheon Manufacturing Services LLC" DUNS 079415560. SHA-256 2a996c9eb85e9e979f9cc2fc7e9a321dea9a6b3b3a7a4e9f769b15b53b4f9f47.
- Omeros Corporation, Omidria, NDC 62225-600, set id 21470688-4e81-4ea5-ac38-f72e10552e7e v16 (effective 2026-04-08): the same two manufacture establishments. SHA-256 c7c0dfa5e290c3eb782f41af8a598f534c3b21474ea5cc4300b0e9bd1e752bc4.
- Omeros sold Omidria to Rayner: "Omeros Corporation (Nasdaq: OMER) today announced that it has completed the sale of OMIDRIA (phenylephrine and ketorolac intraocular solution) 1.0%/0.3% to Rayner Surgical Group Inc., an affiliate of Rayner Surgical Group Limited." Press release Dec 23 2021, SEC exhibit 99.1: https://www.sec.gov/Archives/edgar/data/1285819/000155837021017078/omer-20211223xex99d1.htm (SHA-256 53a10a581f6e1b4958744a5dacfc943788b8c38fccc3e510571929c1da21183b).
- ICU Medical FY2018 10-K: "Our IV Solutions are manufactured at our manufacturing facility in Austin, Texas and by a third party manufacturer Pfizer in Rocky Mount, North Carolina." https://www.sec.gov/Archives/edgar/data/883984/000088398419000007/icui1231201810-k.htm (SHA-256 9cd75f668ed34e9703d8408b56b788ea44d9e3f14b3254f12c534e1f1c2f5c60). The same filing says ICU bought Pfizer's Hospira Infusion Systems business.

## 4. Other ACD-A labels (who else sells ACD-A in the US)

From DailyMed, Dec 10 2026. The plants are the SPL establishments with operation MANUFACTURE.

| Labeler | NDC | Set id, version, effective | Plant named | In openFDA NDC file? |
|---|---|---|---|---|
| Fenwal, Inc. | 0942-0641 | see 1.4 | Baxter Healthcare Corporation 059140764 (Marion, NC) | yes |
| Fenwal, Inc. (ACD Blood-Pack units) | 0942-9001 | ba894daa-688e-4a9e-bd74-e71797f951bb v9, 2022-04-27 | Fenwal International, Inc. 091164590 | yes |
| Terumo BCT, Ltd | 14537-820 | 0130d7c8-d067-4528-beb7-166559c33be9 v2, 2025-01-21 | Terumo BCT, Ltd 233649834 | yes |
| Arteriocyte Medical Systems, Inc. | 43203-852 | b850deac-161f-4bb0-ac7f-bceac2a230c0 v4, 2025-01-23 | Terumo BCT, Ltd. 233649834 | yes |
| Citra Labs LLC | 23731-6051 | 5bcd261e-ebba-4ecb-af22-e5aaeb04499b v5, 2023-02-14 | Citra Labs LLC 962863838 | yes |
| Haemonetics Manufacturing Inc | 53157-796 | ec28b740-2fd1-453e-9ee9-1aa20d223d6c v1, 2015-02-09 | Haemonetics Manufacturing Inc 078598396 | no |

These are what labels say today and on their effective dates. Whether each was on the market in Sep 2024 is not checked here.

## 5. Prior work we credit

Proving command for every quote in this section: `python3 -I research/recheck.py propublica galdin_2023 verigraph dp_097 dp_131 dp_216 dp_216_agentdoc dp_288 dp_n36 dp_n40` (last run Dec 10 2026: 0 failed checks). Opened Dec 10 2026.

### 5.1 ProPublica, Rx Inspector methodology
- "How We Created a Tool That Tells You Where Your Generic Drugs Were Made", by Brandon Roberts, Nick McMillan, Ruth Talbot, Kevin Uhrmacher and Ken Schwencke, ProPublica, December 18, 2025.
- URL: https://www.propublica.org/article/rx-inspector-fda-generic-drug-tool-methodology
- SHA-256: 3f8a02f0d9953977481b41208b55e204180c6c29ad8bb4602689bf4582b0a973 (HTML)
- What they did, in their words:
  - The FDA registration list "has two numeric identifiers: the FDA Establishment Identifier and a Dun & Bradstreet, or DUNS, number."
  - "For repackaged or relabeled drugs, we traced back to the original label using the source NDC code."
  - "In total, we were able to match more than 39,250 products to a manufacturing facility."
  - Scope: "Thus, Rx Inspector does not include brand-name or over-the-counter drugs, at least for now."
- How we relate: ProPublica joined labels to plants for the public, for generic drugs. We use the same kind of join, put it behind an agent's tool at the moment a buyer picks a backup, and keep each label version's dates. We do not claim the join as new.
- Note for the write-up: Fenwal's ACD-A is an NDA product (openFDA marketing_category "NDA"), so it falls outside Rx Inspector's generic-only scope. Whether Rx Inspector lists it: not checked. Do not say it does or does not.

### 5.2 Galdin 2023, working paper
- Anaïs Galdin, "Resilience of Global Supply Chains and Generic Drug Shortages", Job Market Paper, Princeton University, November 14, 2023. No DOI: Crossref search for the title returns no record (checked Dec 10 2026). Cite as a working paper.
- URL opened: https://events.bse.eu/live/files/4821-a-galdinpdf (134 pages, SHA-256 3488869b0bf8a99af131305b55103a375c9dda6a15a1cabb2f69ee3b97c8ff2b)
- A later version dated Mar 20 2024 is reported at https://conference.nber.org/conf_papers/f211203/f211203.pdf. Not checked: that server refused connections from this machine. Cite the Nov 2023 version.
- What she did, in her words: "Using detailed U.S. customs records from a proprietary source (Descartes Datamyne), I use text analysis techniques to identify injectable drug names in detailed descriptions of U.S. import shipments." Headline: "Compared to their U.S.-made counterparts, drugs offshored to South-East Asia are 56% more likely to face shortages, which last 130 days longer on average."
- How we relate: Galdin maps sterile injectables to plants through import records and asks what drives shortages. We read the plant the public label names and ask one narrower question at decision time: does this backup share a plant with the one that went down?

### 5.3 VeriGraph (past Neo4j hackathon winner)
- Neo4j blog, "Graph used right & built fast: Neo4j at HackwithBay 3.0", Jeremy Adams, July 10, 2026: https://neo4j.com/blog/developer/graph-used-right-built-fast-neo4j-at-hackwithbay-3-0/
- SHA-256 as fetched Dec 10 2026 14:11 ET: 2bd132e4551d62c6cdea45db72635c56387b9b5e553be6522cbc917e35595f15 (HTML)
- Quotes: "the model literally cannot write a verdict the numbers don't support." and "Only deterministic Python (curator.py, graph.py) ever writes to Neo4j; the agent reads via natural-language-to-Cypher but never writes."
- What we take: our verdicts come from fixed Cypher, never from the model.

### 5.4 Gallery entries (Relate hackathon, Devpost)

SHA-256 of each page as fetched Dec 10 2026 14:11 ET (Devpost pages change their bytes between fetches, so the quotes decide; proving command `python3 -I research/recheck.py dp_097 dp_131 dp_216 dp_216_agentdoc dp_288 dp_n36 dp_n40`, 0 failed checks): #97 640ad635df48..., #131 8962a9d87cca..., #216 dcff64008487..., #216 agent doc 58bca1f0828c..., #288 854b607824f1..., N36 8f768c0781e8..., N40 b014d2ace491.... Full hashes are in research/recheck.py.

| Entry | URL | What it did (quoted from its live page) | Why we credit it |
|---|---|---|---|
| #131 Same Batch | https://devpost.com/software/same-batch | Lets you "pick two products and see whether they trace back to the same recall"; "A Cypher ANY SHORTEST query can explain how" two products trace to one recall. | The same-upstream-source path pattern on FDA data. |
| #97 No Substitute | https://devpost.com/software/no-substitute | "No Substitute shows in one look that every pack of its equivalence group was on the list that day"; "109 blackouts in 76 equivalence groups"; "It never suggests a switch and never says what a pharmacy holds." | The pharmacy user and the substitute question. Contrast line: "#97 asks whether a substitute exists; we ask which plant it shares." |
| #216 First Call | https://devpost.com/software/first-call | "57 of 57 against 3 of 57." "Web search is an easy opponent, so a separate pre-registered run gave the model the public files and no graph. Its median run named 75 of Asheboro's 77 systems, and 39 of 78 from Greensboro's T.Z. Osborne outfall." "A recursive SQL query could return these rows too." Its agent doc says the flat arm gets "four file tools over seven of the public files" (https://raw.githubusercontent.com/esbuilds/first-call/main/docs/agent.md). | Hash replay, the flat-files arm, the "SQL could do it" line, a small open model on graph tools. |
| #288 UNLOCK | https://devpost.com/software/relate-1l4i37 | "incident reports resolved 21/22 vs 9/22 for plain text search (0 vs 13 confidently wrong)"; "Two AI agents, one memory."; "The running application uses no AI for its results". | The "confidently wrong" measure. |
| N36 Red Thread | https://devpost.com/software/red-thread-f5a8km | "text 86 of 108, the graph 106 of 108"; "No grader model, no answer key written by hand." | Prior published graph-vs-text agent numbers. |
| N40 Vestigium | https://devpost.com/software/vestigium-972ef1 | "Rule-backed agent 100% vs 56% for an agent reading documents alone"; "A graph alone does not make an agent reliable (54% with the agent's own Cypher, at 39× the tokens). A graph with deterministic checks does (100%)." | Prior published number for free-form Cypher vs fixed rules. |

Wording rule for N40: its 54% is "the agent's own Cypher" against a 100% rule-backed agent, on its own task. Cite it as their result on their task, never as ours or as a general rate.

## 6. Papers

Every id below was resolved on Dec 10 2026: arXiv ids through the arXiv API (https://export.arxiv.org/api/query?id_list=...), DOIs through the Crossref API (https://api.crossref.org/works/{doi}), with abstracts read on arXiv or PubMed. Proving command: `bash research/check_papers.sh` (if the arXiv API is throttling, it checks arXiv ids through DataCite, which holds each arXiv DOI 10.48550/arXiv.ID; last run Dec 10 2026: "RESULT: all papers resolve").

| Cite as | Id | Title as registered | Used for |
|---|---|---|---|
| Yao, Shinn, Razavi, Narasimhan 2024 | arXiv:2406.12045 | τ-bench: A Benchmark for Tool-Agent-User Interaction in Real-World Domains | pass^k, reliability across repeated runs |
| Miller 2024 | arXiv:2411.00640 | Adding Error Bars to Evals: A Statistical Approach to Language Model Evaluations | confidence intervals, clustered and paired comparisons |
| McNemar 1947 | doi:10.1007/BF02295996 | Note on the Sampling Error of the Difference Between Correlated Proportions or Percentages (Psychometrika 12(2):153-157) | paired test between two arms on the same items |
| Gao, Yen, Yu, Chen 2023 | arXiv:2305.14627 | Enabling Large Language Models to Generate Text with Citations | citation precision and recall (ALCE) |
| Connor 1987 | doi:10.2307/2531961 | Sample Size for Testing Differences in Proportions for the Paired-Sample Design (Biometrics 43(1):207) | how many paired questions the eval needs (ml's 85 for 80% power) |
| Hatton, Leighton, Englander 2022 | doi:10.1177/10600280211069540 | Countries Manufacturing Pharmaceuticals for the US Market: A 10-Year Analysis of Public Data (Ann Pharmacother 56(10):1106-1112) | public FDA data can place manufacturing; they recommend labels show the manufacturer |
| Socal, Ahn, Greene, Anderson 2023 | doi:10.1377/hlthaff.2022.01120 | Competition And Vulnerabilities In The Global Supply Chain For US Generic Active Pharmaceutical Ingredients (Health Affairs 42(3):407-415) | hidden concentration behind many finished-drug makers |
| Wang et al. 2024 (CodeAct) | arXiv:2402.01030 | Executable Code Actions Elicit Better LLM Agents | the case for the code-sandbox baseline being strong |
| Ozsoy, Messallem, Besga, Minneci 2024 | arXiv:2412.10064 | Text2Cypher: Bridging Natural Language and Graph Databases | free-form Cypher generation is error-prone without tuning |
| Jiang et al. 2023 (StructGPT) | arXiv:2305.09645 | StructGPT: A General Framework for Large Language Model to Reason over Structured Data | fixed interfaces for reading structured data |

Checked and not used: Dhuliawala et al. arXiv:2309.11495 (Chain-of-Verification) and Chen et al. arXiv:2107.03374 (pass@k) resolve correctly, but nothing in the product depends on them. Mazer-Amirshahi and Fox, NEJM 2018, doi:10.1056/NEJMp1800347, resolves, but I could not read its text, so it is left out. Socal, Crane, Anderson, JAMA 2024, doi:10.1001/jama.2024.5296 resolves; PubMed lists an erratum (doi:10.1001/jama.2024.11152); not read in full, left out.

## 7. Model prices used in the eval budget

Fetched Dec 10 2026. Proving command: `python3 -I research/recheck.py groq_price gemini_price groq_limits cerebras_limits cerebras_qwen` (Cerebras pages added Fri Dec 11 2026, 01:10 ET: 7 PASS, 0 FAIL). Both pages change their bytes on every fetch, so the quotes decide, not the hash.

| Source | URL | Supports | Exact text |
|---|---|---|---|
| Groq models page | https://console.groq.com/docs/models | gpt-oss-120b price on Groq | Column header "PRICE PER 1M TOKENS"; row "GPT OSS 120B openai/gpt-oss-120b ... $0.33 input $0.71 output" |
| Google Gemini API pricing | https://ai.google.dev/gemini-api/docs/pricing (redirects to https://aistudio.google.com/docs/pricing) | gemini-3.8-flash paid price, Standard tab | "Paid Tier, per 1M tokens in USD"; input "$0.75 through December 31, 2026. $1.50 starting January 1, 2027."; output (including thinking tokens) "$3.75 through December 31, 2026. $7.50 starting January 1, 2027." |

| Groq rate limits page | https://console.groq.com/docs/rate-limits | Free plan limits for the eval models; what Groq's response headers report | Table "Free Plan Limits", columns "MODEL ID RPM RPD TPM TPD": "openai/gpt-oss-120b 30 1K 8K 200K" and "openai/gpt-oss-20b 30 1K 8K 200K". Headers: "x-ratelimit-limit-requests ... Always refers to Requests Per Day (RPD)", "x-ratelimit-limit-tokens ... Always refers to Tokens Per Minute (TPM)". |

| Cerebras rate limits page | https://inference-docs.cerebras.ai/support/rate-limits | Cerebras free trial terms and limits for qwen-3.8-27b | Free Trial table: "These limits apply while you use the $5 in Free Trial credits" and "qwen-3.8-27b 1 300 150K 750K 2 N/A N/A" (RPM, uncached TPM, total TPM, TPH, TPD); note 2: "No hourly or daily token caps apply to Qwen 3.8 27B on either tier."; FAQ: "New accounts receive $5 in free credits after adding a verified payment method.", "If you skip adding a payment method at sign-up, Playground and API access remain inactive until you do.", "No. The Free Trial is time- and credit-bounded: $5 in credits that expire 30 days after they're granted." |
| Cerebras prompt caching page | https://inference-docs.cerebras.ai/capabilities/prompt-caching | cached input tokens cost the same as fresh ones | "There is no additional fee for using prompt caching. Input tokens, whether served from the cache or processed fresh, are billed at the standard input token rate for the respective model." (fetched Fri Dec 11 2026, 07:25 ET; `python3 -I research/recheck.py cerebras_caching` gives PASS) |
| Cerebras model page, Qwen 3.8 27B | https://inference-docs.cerebras.ai/models/qwen-3.8-27b | its price | In the page source: "pricing:{inputPrice:`$0.99 / M tokens`,outputPrice:`$1.49 / M tokens`}" |
| Cerebras model page, OpenAI GPT OSS | https://inference-docs.cerebras.ai/models/openai-oss | the price of gpt-oss-120b, the second model (amendment 3) | In the page source: "pricing:{inputPrice:`$0.35 / M tokens`,outputPrice:`$0.75 / M tokens`}" (fetched Fri Dec 11 2026, 08:01 ET; `python3 -I research/recheck.py cerebras_gptoss` gives PASS) |
| Cerebras pricing page | https://www.cerebras.ai/pricing | the same two prices on Cerebras's main pricing page | In the page source, one table row each: "GPT OSS 120B", "~3000 tokens/s", "$0.35/M tokens", "$0.75/M tokens" and "Qwen 3.8 27B", "~1,850 tokens/s", "$0.99/M tokens", "$1.49/M tokens" (`recheck.py cerebras_pricing` PASS) |
| Cerebras rate limits page, gpt-oss-120b rows | https://inference-docs.cerebras.ai/support/rate-limits | gpt-oss-120b limits by tier | Free Trial table (RPM, uncached TPM, total TPM, TPH, TPD): "gpt-oss-120b 5 30K 90K 1M 1M". Developer (Pay as You Go) table (uncached TPM, total TPM, RPM): "gpt-oss-120b 500K 1.5M 1K", and "Hourly and daily restrictions don't apply to Developer (Pay as You Go) tier users." (`recheck.py cerebras_limits` PASS, 9 quotes) |

groq.com/pricing now redirects to the Groq home page, so the models page is the one to cite. Google's page keeps its price table as page source inside a script; a plain text dump of the page shows no prices, so the check reads the raw page and cuts it to the gemini-3.8-flash section. Any cost written for runs on or after Jan 1 2027 must use the doubled Gemini price.


The Groq rate limits page shows the Free plan table by default (the Developer tab must be clicked). Its gpt-oss rows match the headers ml read on this box's key (1,000 requests a day, 8,000 tokens a minute). Groq's headers report requests per day and tokens per minute only, so the 200K tokens per day limit never shows up in a response header.

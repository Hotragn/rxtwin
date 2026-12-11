"""Re-download every outside source in docs/sources.md and check it.

For each source: fetch the URL, print its SHA-256 (and whether it matches the
hash recorded on Dec 10 2026), turn it into text, and check that every quoted
line is in it. For DailyMed labels it also checks which factory DUNS the label
names. Exit code is 0 only if every quote and every factory check passes.

Usage (from the repo root):
    python3 -I research/recheck.py            # all sources
    python3 -I research/recheck.py fk_1018    # one source by key

Needs network and `pdftotext` (poppler-utils). Downloads go to
research/dl/recheck/ which is gitignored. HTML pages can change their bytes
without changing their words, so for HTML a hash change is printed as a note,
not a failure; the quote checks are what count.
"""
import hashlib
import html
import io
import json
import os
import re
import subprocess
import sys
import zipfile
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "dl", "recheck")
UA_BROWSER = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36"
UA_SEC = "rxtwin-research-check admin@example.org"  # SEC asks for a contact-style UA; generic on purpose
NS = "{urn:hl7-org:v3}"

# key, url, kind, recorded sha256 (Dec 10 2026), quotes that must appear
SOURCES = [
    ("fk_1018", "https://fresenius-kabi.com/content/dam/fresenius-kabi/ca/documents/product-supply-updates/2024/english/ACD-A%20Backorder%20Notification%2010.18.2024%20EN.pdf",
     "pdf", "a6dd386ec4a67659d93ea0c8178283633bbbda93cef3231b955297dc04fd7be8", [
         "October 18, 2024",
         "Fresenius Kabi Canada regrets to advise that we are encountering a supply interruption on our Anticoagulant Citrate Dextrose USP Formula A 1000 mL effective Oct 21, 2024 until further notice.",
         "C4B7891X Anticoagulant Citrate Dextrose USP Formula A 1000 mL Oct 21, 2024",
         "Baxter International is a supplier to Fresenius Kabi for this product, which is manufactured at the Baxter North Cove facility located in Marion, NC.",
         "Baxter's North Cove facility was significantly impacted by the rain and storm surge from Hurricane Helene, which was unprecedented in Western North Carolina.",
     ], ["Fenwal"]),
    ("fk_1031", "https://fresenius-kabi.com/content/dam/fresenius-kabi/ca/documents/product-supply-updates/2024/english/ACD-A%20Backorder%20Notification%2010.31.2024%20EN.pdf",
     "pdf", "f957ec9534495147f809872fdfa559b0dc47983b8345c0c397d3525cedab9eef", [
         "October 31, 2024",
         "C4B7891X 00788139 Anticoagulant Citrate Dextrose USP Formula A 1000 mL",
         "Open orders placed in Sep and Oct 2024 have been partially filled with 30 days supply based on historical monthly demand.",
         "Given the unprecedented impact of Hurricane Helene on the supplier plant, we anticipate continued supply interruption on Anticoagulant Citrate Dextrose USP Formula A 1000 mL in the coming months.",
     ], []),
    ("baxter_alloc", "https://sponsors.aha.org/rs/710-ZLL-651/images/Allocation%20Letter_HH_10.1.2024%20FINAL.pdf?version=0",
     "pdf", "e8d02963eb9f6f3185ef4af431db6ef4b4bbf27bb2ddd972b46b2edca807a6ba", [
         "October 01, 2024",
         "Product Allocations",
         "Hurricane Impact on Baxter's North Cove, NC Facility",
         "we are implementing allocations on the product codes listed in this letter, effective immediately.",
         "In follow-up to Baxter's communications this week regarding the impact of Hurricane Helene on our North Cove, NC facility, we are implementing allocations",
         "Additional information on Peritoneal Dialysis products will be following shortly",
     ], ["ACD", "anticoagulant", "citrate", "Fenwal", "0942"]),
    ("pfizer_rm_letter", "https://www.fda.gov/media/175558/download",
     "pdf", "b1ffa24acdd228a5d1c96978877c2cb9496a37f3b0e8e68cce60667f9f2ff5a4", [
         "January 17, 2024",
         "Inventory Management Update for Pfizer Hospital Rocky Mount Products",
         "On September 25, 2023, Pfizer announced that it had restarted the majority of its manufacturing lines at the Rocky Mount, North Carolina facility following severe damage from a tornado that occurred on July 19.",
     ], []),
    ("pfizer_rm_0731", "https://cdn.pfizer.com/pfizercom/Rocky-Mount-Update-31JUL23.pdf",
     "pdf", "144506cf27462db80b2863d3888b253bc01e4ab850ee0b571fc77d5c1d8c0d87", [
         "a destructive tornado that damaged predominantly the warehouse portion of its Rocky Mount manufacturing facility on July 19.",
         "The Rocky Mount facility produces nearly 50 high-quality medicines including anesthesia, analgesia, and micronutrients.",
         "These medicines make up about 25 percent of Pfizer's sterile injectables used in U.S. hospitals, which equates to approximately 8 percent of the U.S. hospital supply.",
     ], []),
    ("baxter_0929", "https://www.baxter.com/baxter-newsroom/baxter-provides-update-north-cove-nc-facility-and-hurricane-helene-relief-plans",
     "html", "8346f4e455ce8834e4b3c4fcbd4c1ca4c7f045dd1a8f4b6c83b3088cd1d1aa44", [
         "Published Date: 29 Sep 2024",
         "Published Location: DEERFIELD, Ill.",
         "Baxter's North Cove facility affected by flooding and currently closed for production as the company assesses extent of the impact",
         "on the operations of its North Cove facility in Marion, N.C.",
         "The heavy rain and storm surge triggered a levee breach, which led to water permeating the site. The bridges accessing the site have also been damaged.",
         "Opened in 1972, North Cove is Baxter's largest manufacturing facility and includes more than 2,500 employees. The site primarily manufactures intravenous and peritoneal dialysis solutions and is the largest manufacturer of these solutions in the United States.",
     ], []),
    ("baxter_summary", "https://www.baxter.com/baxter-newsroom/hurricane-helene-updates",
     "html", "cacd88487c64891848f781f5e03a4829e46285227d356681b06f8a642c296e4c", [
         "Published Date: 13 May 2025",
         "Baxter's North Cove manufacturing site was significantly impacted by the rain and storm surge in late September 2024 from Hurricane Helene, which was unprecedented in Western North Carolina and resulted in water flooding the facility.",
         "Today, we are proud to announce that our inventory levels are restored and therefore allocations have been removed for virtually all IV Solutions product codes manufactured at North Cove. This update follows the February announcement that North Cove had returned to pre-hurricane production levels, less than five months after the storm.",
     ], []),
    ("fda_1011", "https://www.fda.gov/news-events/press-announcements/fda-roundup-october-11-2024",
     "html", "9956d693239937cd8a573cd6771f7c94df39e30dd757aaefba2f99e1516bcbb6", [
         "Today, the FDA has issued an immediately-in-effect guidance, Temporary Policies for Compounding Certain Parenteral Drug Products, for compounders to help fill the gaps from the impact of Hurricane Helene on Baxter International's North Cove facility.",
         "The agency now considers Dextrose 70% IV solution, Lactated Ringers IV Solution, and Peritoneal Dialysis Solution to not be commercially available in adequate supply to meet national demand.",
     ], []),
    ("fda_1018", "https://www.fda.gov/news-events/press-announcements/fda-roundup-october-18-2024",
     "html", "1f8121adadf0981b0a81e037cf3be4593c5f3ebd9a1a180971543141c65419da", [
         "This week, FDA continues ongoing efforts to increase access and supply of IV and peritoneal dialysis (PD) fluids following Hurricane Helene-related damage to Baxter International Inc.'s facility in Marion, North Carolina.",
         "Specifically, FDA acted quickly to conduct scientific and regulatory assessments to help facilitate the temporary importation of 23 different IV and PD fluids from five Baxter facilities around the world.",
     ], []),
    ("baxter_10k_2007", "https://www.sec.gov/Archives/edgar/data/0000010456/000095013708002771/c22852exv13.htm",
     "html", "9e70f8074dec32f827e63c3551ad7d68672eec638115a9001107560f1de84dd1", [
         "On February 28, 2007, the company divested substantially all of the assets and liabilities of its TT business to an affiliate of TPG Capital, L.P. (TPG), which established the new company as Fenwal Inc. (Fenwal), for $540 million.",
         "Under transition agreements, the company is providing manufacturing and support services to Fenwal for a period of time after divestiture, which varies based on the product or service provided and other factors, but generally approximates two years.",
         "The TT product line included products and systems for use in the collection and preparation of blood and blood components.",
     ], []),
    ("fresenius_0720", "https://www.fresenius.com/sites/default/files/2021-11/IN_Fenwal_eng.pdf",
     "pdf", "8258a024abc26abfcfe9208c8203aaa5f825efa7fb11116cc75a41be570e80a2", [
         "July 20, 2012",
         "Fresenius Kabi has signed a definitive agreement to acquire Fenwal Holdings, Inc., a leading U.S.-based provider of transfusion technology products for blood collection, separation and processing, from TPG and Maverick Capital.",
     ], []),
    ("fresenius_1214", "https://www.fresenius.com/sites/default/files/2021-11/Kabi_Fenwal_Closing_eng.pdf",
     "pdf", "66d5e976d2e1c8e525f28587d61da925eff5bb5973827993557bdd5e727f8e88", [
         "Fresenius Kabi has successfully closed the acquisition of Fenwal Holdings, Inc.",
         "Fenwal will be consolidated as of December 1, 2012.",
     ], []),
    ("icu_10k_2018", "https://www.sec.gov/Archives/edgar/data/883984/000088398419000007/icui1231201810-k.htm",
     "html", "9cd75f668ed34e9703d8408b56b788ea44d9e3f14b3254f12c534e1f1c2f5c60", [
         "Our IV Solutions are manufactured at our manufacturing facility in Austin, Texas and by a third party manufacturer Pfizer in Rocky Mount, North Carolina.",
         "Hospira Infusion Systems",
     ], []),
    ("omeros_1223", "https://www.sec.gov/Archives/edgar/data/1285819/000155837021017078/omer-20211223xex99d1.htm",
     "html", "53a10a581f6e1b4958744a5dacfc943788b8c38fccc3e510571929c1da21183b", [
         "today announced that it has completed the sale of OMIDRIA (phenylephrine and ketorolac intraocular solution) 1.0%/0.3% to Rayner Surgical Group Inc., an affiliate of Rayner Surgical Group Limited.",
     ], []),
    ("nhc_helene", "https://www.nhc.noaa.gov/data/tcr/AL092024_Helene.pdf",
     "pdf", "1c26d49eb1c57032c2297c064038a6cb8363660ef044175eb0c72017f417c2cb", [
         "made landfall about 10 n mi southwest of Perry, Florida, around 0310 UTC 27 September",
         "produced a prolonged period of heavy rainfall from 25",
         "the first weather-driven flash flood emergency was issued at 0739 UTC 27 September as the core of Helene approached the western Carolinas.",
         "Rainfall amounts of 20 to 30 inches occurred over a large area within the mountainous region of western North Carolina.",
     ], []),
    # Prior work we credit
    # Model prices quoted by ml (team/out/ml.md) and STATUS. The Groq table is plain HTML.
    ("groq_price", "https://console.groq.com/docs/models",
     "html", "2a0b5bdfdc29a8201c48245bd52c410659921ef8a27a43e86148538b231e0b76", [
         "PRICE PER 1M TOKENS",
         "GPT OSS 120B openai/gpt-oss-120b",
         "$0.33 input $0.71 output",
     ], []),
    # Groq free plan limits. The Free tab is the one the page shows by default; its numbers
    # match the response headers ml saw on the free key (1K requests a day, 8K tokens a minute).
    ("groq_limits", "https://console.groq.com/docs/rate-limits",
     "html", "262cb5d009b6943f17c4e1a092b0a6fe4d9bf84ea42ce84c84141f0a227df162", [
         "Free Plan Limits",
         "MODEL ID RPM RPD TPM TPD",
         "openai/gpt-oss-120b 30 1K 8K 200K",
         "openai/gpt-oss-20b 30 1K 8K 200K",
         "x-ratelimit-limit-tokens 18000 Always refers to Tokens Per Minute (TPM)",
         "x-ratelimit-limit-requests 14400 Always refers to Requests Per Day (RPD)",
     ], []),
    # Cerebras, the signup STATUS recommends (Thu 20:15). The limits page text is plain HTML.
    ("cerebras_limits", "https://inference-docs.cerebras.ai/support/rate-limits",
     "html", "c9308b7fbabba8399c996aa39dbf275b93dd1ab6726ea92a63550214506eea29", [
         "These limits apply while you use the $5 in Free Trial credits",
         "qwen-3.8-27b 1 300 150K 750K 2 N/A N/A",
         "gpt-oss-120b 5 30K 90K 1M 1M",
         "gpt-oss-120b 500K 1.5M 1K",
         "Hourly and daily restrictions don't apply to Developer (Pay as You Go) tier users.",
         "No hourly or daily token caps apply to Qwen 3.8 27B on either tier.",
         "New accounts receive $5 in free credits after adding a verified payment method.",
         "If you skip adding a payment method at sign-up, Playground and API access remain inactive until you do.",
         "No. The Free Trial is time- and credit-bounded: $5 in credits that expire 30 days after they're granted.",
     ], []),
    ("cerebras_caching", "https://inference-docs.cerebras.ai/capabilities/prompt-caching",
     "html", "", [
         "There is no additional fee for using prompt caching. Input tokens, whether served from the cache or processed fresh, are billed at the standard input token rate for the respective model.",
     ], []),
    ("cerebras_qwen", "https://inference-docs.cerebras.ai/models/qwen-3.8-27b",
     "raw", "", ["pricing:{inputPrice:`$0.99 / M tokens`,outputPrice:`$1.49 / M tokens`}"], []),
    # gpt-oss-120b, the second model in amendment 3: its model page and Cerebras's pricing page.
    ("cerebras_gptoss", "https://inference-docs.cerebras.ai/models/openai-oss",
     "raw", "", ["pricing:{inputPrice:`$0.35 / M tokens`,outputPrice:`$0.75 / M tokens`}"], []),
    ("cerebras_pricing", "https://www.cerebras.ai/pricing",
     "raw", "", ['GPT OSS 120B\\",\\"~3000 tokens/s\\",\\"$$0.35/M tokens\\",\\"$$0.75/M tokens\\"',
                 'Qwen 3.8 27B\\",\\"~1,850 tokens/s\\",\\"$$0.99/M tokens\\",\\"$$1.49/M tokens\\"'], []),
    # Google keeps the price table as page source inside a script, so this one is read raw
    # and cut to the gemini-3.8-flash section (see run_source).
    ("gemini_price", "https://ai.google.dev/gemini-api/docs/pricing",
     "raw", "ba4ce17a4c73b0c46e75dcd0065dd8a4991c895119bc70719bb883dadbf101ed", [
         "Paid Tier, per 1M tokens in USD",
         "* Input price * Free of charge * $0.75 through December 31, 2026. $1.50 starting January 1, 2027.",
         "* Output price (including thinking tokens) * Free of charge * $3.75 through December 31, 2026. $7.50 starting January 1, 2027.",
     ], []),
    ("propublica", "https://www.propublica.org/article/rx-inspector-fda-generic-drug-tool-methodology",
     "html", "3f8a02f0d9953977481b41208b55e204180c6c29ad8bb4602689bf4582b0a973", [
         "How We Created a Tool That Tells You Where Your Generic Drugs Were Made",
         "December 18, 2025",
         "It also has two numeric identifiers: the FDA Establishment Identifier and a Dun & Bradstreet, or DUNS, number.",
         "For repackaged or relabeled drugs, we traced back to the original label using the source NDC code.",
         "In total, we were able to match more than 39,250 products to a manufacturing facility.",
         "Thus, Rx Inspector does not include brand-name or over-the-counter drugs, at least for now.",
     ], []),
    ("galdin_2023", "https://events.bse.eu/live/files/4821-a-galdinpdf",
     "pdf", "3488869b0bf8a99af131305b55103a375c9dda6a15a1cabb2f69ee3b97c8ff2b", [
         "Resilience of Global Supply Chains and Generic Drug Shortages",
         "Job Market Paper November 14, 2023",
         "Compared to their U.S.-made counterparts, drugs offshored to South-East Asia are 56% more likely to face shortages, which last 130 days longer on average.",
         "Using detailed U.S. customs records from a proprietary source (Descartes Datamyne), I use text analysis techniques to identify injectable drug names in detailed descriptions of U.S. import shipments.",
     ], []),
    # Health Canada Drug Product Database API (JSON, read as text).
    ("hc_dpd", "https://health-products.canada.ca/api/drug/drugproduct/?din=00788139&lang=en&type=json",
     "html", "63c60d0d16b4e19d2985403758a77caeb5fdba772276153f0d66d11f54b4b526", [
         '"brand_name":"ANTICOAGULANT CITRATE DEXTROSE SOLUTION USP (ACD) FORMULA A"',
         '"descriptor":"FOR USE WITH CYTAPHERESIS DEVICE ONLY"',
         '"company_name":"FRESENIUS KABI AG"',
     ], []),
    ("hc_dpd_status", "https://health-products.canada.ca/api/drug/status/?id=11376&lang=en&type=json",
     "html", "64967ea3caaf4631465a3ad8afabfeec0aedd3bcf0dee33c90346a673e8dd0e0", ['"status":"Marketed"'], []),
    ("verigraph", "https://neo4j.com/blog/developer/graph-used-right-built-fast-neo4j-at-hackwithbay-3-0/",
     "html", "2bd132e4551d62c6cdea45db72635c56387b9b5e553be6522cbc917e35595f15", [
         "the model literally cannot write a verdict the numbers don't support.",
         "Only deterministic Python (curator.py, graph.py) ever writes to Neo4j; the agent reads via natural-language-to-Cypher but never writes.",
     ], []),
    ("dp_097", "https://devpost.com/software/no-substitute", "html", "640ad635df480ed027d349315efe6c4a05fa57ae690389bd01567ec6c027bab6", [
        "No Substitute shows in one look that every pack of its equivalence group was on the list that day",
        "109 blackouts in 76 equivalence groups",
        "It never suggests a switch and never says what a pharmacy holds.",
    ], []),
    ("dp_131", "https://devpost.com/software/same-batch", "html", "8962a9d87cca19aa5bc51331a3262ec28caf2e01930cdfb8b7b77c934be8dd79", [
        "pick two products and see whether they trace back to the same recall",
        "A Cypher ANY SHORTEST query can explain how",
    ], []),
    ("dp_216", "https://devpost.com/software/first-call", "html", "dcff64008487a8bc72a3eaa813e8e8c3c0aa71152d3962a447aea8372db5f6e0", [
        "57 of 57 against 3 of 57.",
        "Web search is an easy opponent, so a separate pre-registered run gave the model the public files and no graph. Its median run named 75 of Asheboro's 77 systems, and 39 of 78 from Greensboro's T.Z. Osborne outfall.",
        "A recursive SQL query could return these rows too.",
    ], []),
    ("dp_216_agentdoc", "https://raw.githubusercontent.com/esbuilds/first-call/main/docs/agent.md", "html", "58bca1f0828c5e096b3484e2d02cce7bb4783d929ef824a18f8f9089dd684cf7", [
        "with four file tools over seven of the public files the pipeline downloads, and with Relate's MCP server on the committed store.",
        "With the graph it made the right call 9 of 9 times",
    ], []),
    ("dp_288", "https://devpost.com/software/relate-1l4i37", "html", "854b607824f1e8fb989626334f0707c0fdf17611402e4079a034fa54e990c47c", [
        "incident reports resolved 21/22 vs 9/22 for plain text search (0 vs 13 confidently wrong)",
        "Two AI agents, one memory.",
        "The running application uses no AI for its results",
    ], []),
    ("dp_n36", "https://devpost.com/software/red-thread-f5a8km", "html", "8f768c0781e8424ab81abe9b25b4d4031fe37a56cc6fb1544d28d69af143c5a5", [
        "text 86 of 108, the graph 106 of 108",
        "No grader model, no answer key written by hand.",
    ], []),
    ("dp_n40", "https://devpost.com/software/vestigium-972ef1", "html", "b014d2ace4914e3e652d649385a694b15b714cabc50020902f2ee2bf0b109243", [
        "A graph alone does not make an agent reliable (54% with the agent's own Cypher, at 39× the tokens). A graph with deterministic checks does (100%).",
        "Rule-backed agent 100% vs 56% for an agent reading documents alone",
    ], []),
]

# key, url, expected (setid, version, effective, labeler DUNS, {manufacture DUNS}), printed-text quotes
LABELS = [
    ("fenwal_ab19_v7", "https://dailymed.nlm.nih.gov/dailymed/services/v2/spls/ab19b011-0a51-4f04-9881-d9fc7cae95ae.xml",
     ("ab19b011-0a51-4f04-9881-d9fc7cae95ae", "7", "20251125", "794519020", {"059140764"}),
     ["CODE 4B7891X NDC 0942-0641-04",
      "Manufactured by: Baxter Healthcare Corporation 65 Pitts Station Rd. Marion, NC 28752 USA Manufactured for: Fenwal, Inc. Lake Zurich, IL 60047 USA",
      "LABEL ISSUE DATE 07/2023"]),
    ("fenwal_ab19_v6", "https://dailymed.nlm.nih.gov/dailymed/getFile.cfm?setid=ab19b011-0a51-4f04-9881-d9fc7cae95ae&type=zip&version=6",
     ("ab19b011-0a51-4f04-9881-d9fc7cae95ae", "6", "20220211", "794519020", {"059140764"}),
     ["CODE 4B7891X NDC 0942-0641-04",
      "Manufactured by: Baxter Healthcare Corporation Deerfield, IL 60015 USA Manufactured for: Fenwal, Inc. Lake Zurich, IL 60047 USA",
      "FOR USE WITH CYTAPHERESIS DEVICE ONLY NOT FOR DIRECT INTRAVENOUS INFUSION"]),
    ("fenwal_2280_v6", "https://dailymed.nlm.nih.gov/dailymed/services/v2/spls/22805f0d-ba58-41ea-b245-19980abcda22.xml",
     ("22805f0d-ba58-41ea-b245-19980abcda22", "6", "20220211", "794519020", {"059140764"}),
     ["CODE 4B7898Q NDC 0942-0641-03 500 mL",
      "Manufactured by: Baxter Healthcare Corporation 65 Pitts Station Road Marion, North Carolina 28752"]),
    ("rayner_omidria", "https://dailymed.nlm.nih.gov/dailymed/services/v2/spls/f25d7a42-da2a-7310-e053-2995a90a590f.xml",
     ("f25d7a42-da2a-7310-e053-2995a90a590f", "2", "20230707", "118502278", {"093132819", "079415560"}), []),
    ("omeros_omidria", "https://dailymed.nlm.nih.gov/dailymed/services/v2/spls/21470688-4e81-4ea5-ac38-f72e10552e7e.xml",
     ("21470688-4e81-4ea5-ac38-f72e10552e7e", "16", "20260408", "033364923", {"093132819", "079415560"}), []),
    ("terumo_acda", "https://dailymed.nlm.nih.gov/dailymed/services/v2/spls/0130d7c8-d067-4528-beb7-166559c33be9.xml",
     ("0130d7c8-d067-4528-beb7-166559c33be9", "2", "20250121", "233649834", {"233649834"}), []),
    ("arteriocyte_acda", "https://dailymed.nlm.nih.gov/dailymed/services/v2/spls/b850deac-161f-4bb0-ac7f-bceac2a230c0.xml",
     ("b850deac-161f-4bb0-ac7f-bceac2a230c0", "4", "20250123", "809012870", {"233649834"}), []),
    ("citra_acda", "https://dailymed.nlm.nih.gov/dailymed/services/v2/spls/5bcd261e-ebba-4ecb-af22-e5aaeb04499b.xml",
     ("5bcd261e-ebba-4ecb-af22-e5aaeb04499b", "5", "20230214", "962863838", {"962863838"}), []),
    ("haemonetics_acda", "https://dailymed.nlm.nih.gov/dailymed/services/v2/spls/ec28b740-2fd1-453e-9ee9-1aa20d223d6c.xml",
     ("ec28b740-2fd1-453e-9ee9-1aa20d223d6c", "1", "20150209", "078598396", {"078598396"}), []),
    ("fenwal_acd_bloodpack", "https://dailymed.nlm.nih.gov/dailymed/services/v2/spls/ba894daa-688e-4a9e-bd74-e71797f951bb.xml",
     ("ba894daa-688e-4a9e-bd74-e71797f951bb", "9", "20220427", "794519020", {"091164590"}), []),
]

DECRS_URL = "https://www.accessdata.fda.gov/cder/drls_reg.zip"
DECRS_ROWS = {  # DUNS -> (FEI, firm, address, registrant DUNS)
    "059140764": ("1025114", "Baxter Healthcare Corporation",
                  "65 Pitts Station Rd, Marion, North Carolina (NC) 28752, United States (USA)", "005083209"),
    "093132819": ("1021343", "Hospira, Inc.",
                  "Highway 301 North, Rocky Mount, North Carolina (NC) 27801, United States (USA)", "141588017"),
}

RAW_ANCHORS = {"gemini_price": 'id="gemini-3.8-flash"', "cerebras_qwen": "pricing:{inputPrice:",
               "cerebras_gptoss": "pricing:{inputPrice:", "cerebras_pricing": "GPT OSS 120B"}

FAILS = []


def norm(s):
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    s = s.replace(" ", " ")
    s = re.sub(r"\s+", " ", s)
    # Tag stripping leaves "Inc . ," and "Products ,": drop spaces before punctuation.
    s = re.sub(r" +([.,;:])", r"\1", s)
    return s.strip()


def fetch(url):
    # curl, not urllib: some hosts (Devpost) refuse Python's TLS client with 403.
    # Pfizer's CloudFront answers 403 to quick repeat requests, hence the retry delay.
    ua = UA_SEC if "sec.gov" in url else UA_BROWSER
    r = subprocess.run(["curl", "-sSL", "--fail", "--max-time", "90", "--retry", "3", "--retry-delay", "10", "--retry-all-errors", "-A", ua, url],
                       capture_output=True, check=False)
    if r.returncode != 0:
        raise RuntimeError(f"curl exit {r.returncode}: {r.stderr.decode(errors='replace').strip()}")
    return r.stdout


def to_text(data, kind, path):
    if kind == "pdf":
        return subprocess.run(["pdftotext", "-raw", path, "-"], capture_output=True, text=True, check=True).stdout
    if kind == "raw":
        # Pages that keep their tables in page source: read raw, cut to the section that matters.
        t = html.unescape(data.decode("utf-8", errors="replace")).replace("\\n", "\n")
        anchor = RAW_ANCHORS[os.path.basename(path).rsplit(".", 1)[0]]
        i = t.find(anchor)
        return t[i:i + 1500] if i >= 0 else ""
    t = data.decode("utf-8", errors="replace")
    if "sec.gov" in path or t.count("&#") > 50:
        t = data.decode("latin-1")
    t = re.sub(r"(?is)<(script|style|noscript)[^>]*>.*?</\1>", " ", t)
    t = re.sub(r"<[^>]+>", " ", t)
    return html.unescape(t)


def check(ok, msg):
    print(("  PASS " if ok else "  FAIL ") + msg)
    if not ok:
        FAILS.append(msg)


def run_source(key, url, kind, sha, quotes, absent):
    print(f"== {key}  {url}")
    try:
        data = fetch(url)
    except Exception as e:  # network errors are failures, reported plainly
        check(False, f"{key}: fetch failed: {e}")
        return
    path = os.path.join(OUT, key + "." + kind)
    open(path, "wb").write(data)
    got = hashlib.sha256(data).hexdigest()
    same = got == sha
    if kind == "pdf":
        check(same, f"{key}: sha256 {got} {'matches' if same else 'DIFFERS from'} recorded")
    else:
        print(f"  NOTE {key}: sha256 {got} {'matches' if same else 'differs from'} recorded (HTML; quotes decide)")
    text = norm(to_text(data, kind, path))
    for q in quotes:
        check(norm(q) in text, f"{key}: quote present: {q[:90]}")
    if key == "pfizer_rm_letter":
        ndcs = sorted(set(re.findall(r"00409- ?(\d{4})", text)))
        check(len(ndcs) == 14, f"{key}: {len(ndcs)} distinct product NDCs, all labeler 00409: {' '.join(ndcs)}")
    low = text.lower()
    for a in absent:
        check(a.lower() not in low, f"{key}: word absent: {a}")


def spl_root(data):
    if data[:2] == b"PK":
        z = zipfile.ZipFile(io.BytesIO(data))
        name = [n for n in z.namelist() if n.endswith(".xml")][0]
        data = z.read(name)
    return ET.fromstring(data)


def manufacture_duns(root):
    found = set()
    for ent in root.iter(f"{NS}assignedEntity"):
        perf = ent.findall(f"{NS}performance")
        org = ent.find(f"{NS}assignedOrganization")
        if not perf or org is None:
            continue
        ops = {(a.find(f"{NS}code").get("displayName") or "").lower()
               for p in perf for a in p.iter(f"{NS}actDefinition") if a.find(f"{NS}code") is not None}
        codes = {a.find(f"{NS}code").get("code") for p in perf for a in p.iter(f"{NS}actDefinition")
                 if a.find(f"{NS}code") is not None}
        if "manufacture" in ops or "C43360" in codes:
            for i in org.findall(f"{NS}id"):
                if i.get("root") == "1.3.6.1.4.1.519.1":
                    found.add(i.get("extension"))
    return found


def run_label(key, url, expected, quotes):
    setid, version, eff, labeler, mfg = expected
    print(f"== {key}  {url}")
    try:
        data = fetch(url)
    except Exception as e:
        check(False, f"{key}: fetch failed: {e}")
        return
    open(os.path.join(OUT, key + (".zip" if data[:2] == b"PK" else ".xml")), "wb").write(data)
    root = spl_root(data)
    got = (root.find(f"{NS}setId").get("root"), root.find(f"{NS}versionNumber").get("value"),
           root.find(f"{NS}effectiveTime").get("value"))
    check(got == (setid, version, eff), f"{key}: setid/version/effective {got}")
    rep = root.find(f".//{NS}author/{NS}assignedEntity/{NS}representedOrganization")
    lab = [i.get("extension") for i in rep.findall(f"{NS}id") if i.get("root") == "1.3.6.1.4.1.519.1"]
    check(lab == [labeler], f"{key}: labeler DUNS {lab}")
    m = manufacture_duns(root)
    check(m == mfg, f"{key}: manufacture DUNS {sorted(m)}")
    text = norm(html.unescape(re.sub(r"<[^>]+>", " ", ET.tostring(root, encoding="unicode"))))
    for q in quotes:
        check(norm(q) in text, f"{key}: printed text present: {q[:90]}")


def run_decrs():
    print(f"== decrs  {DECRS_URL}")
    try:
        data = fetch(DECRS_URL)
    except Exception as e:
        check(False, f"decrs: fetch failed: {e}")
        return
    z = zipfile.ZipFile(io.BytesIO(data))
    name = [n for n in z.namelist() if n.endswith(".txt")][0]
    print(f"  NOTE decrs: {name} dated {z.getinfo(name).date_time[:3]}")
    rows = {}
    for line in z.read(name).decode("latin-1").splitlines():
        f = [c.strip() for c in line.split("\t")]
        if len(f) > 10 and f[1] in DECRS_ROWS:
            rows[f[1]] = (f[0], f[2], f[3], f[10])  # contact columns are never read out
    for duns, exp in DECRS_ROWS.items():
        check(rows.get(duns) == exp, f"decrs: DUNS {duns} -> {rows.get(duns)}")


def main(keys):
    os.makedirs(OUT, exist_ok=True)
    for s in SOURCES:
        if not keys or s[0] in keys:
            run_source(*s)
    for l in LABELS:
        if not keys or l[0] in keys:
            run_label(*l)
    if not keys or "decrs" in keys:
        run_decrs()
    print(f"\nRESULT: {len(FAILS)} failed checks")
    for f in FAILS:
        print("  -", f)
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main(set(sys.argv[1:]))

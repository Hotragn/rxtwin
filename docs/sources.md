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
- Supports: the Canadian product in the letters is a Fresenius Kabi product.
- Values: brand_name "ANTICOAGULANT CITRATE DEXTROSE SOLUTION USP (ACD) FORMULA A", descriptor "FOR USE WITH CYTAPHERESIS DEVICE ONLY", company_name "FRESENIUS KABI AG", status "Marketed".

### 1.4 Fenwal ACD-A label, NDC 0942-0641 (DailyMed)
Two label set ids carry this NDC. Both name the same factory.

| Set id | Version | Effective | In force on Sep 26 2024? | Factory named (SPL establishment, operation MANUFACTURE) |
|---|---|---|---|---|
| ab19b011-0a51-4f04-9881-d9fc7cae95ae | 6 | 2022-02-11 | yes (v7 replaced it Nov 2025) | Baxter Healthcare Corporation, DUNS 059140764 |
| ab19b011-0a51-4f04-9881-d9fc7cae95ae | 7 | 2025-11-25 | no (current) | Baxter Healthcare Corporation, DUNS 059140764 |
| 22805f0d-ba58-41ea-b245-19980abcda22 | 6 | 2022-02-11 | yes (still current) | Baxter Healthcare Corporation, DUNS 059140764 |

- URLs: https://dailymed.nlm.nih.gov/dailymed/services/v2/spls/ab19b011-0a51-4f04-9881-d9fc7cae95ae.xml (v7), https://dailymed.nlm.nih.gov/dailymed/getFile.cfm?setid=ab19b011-0a51-4f04-9881-d9fc7cae95ae&type=zip&version=6 (v6), https://dailymed.nlm.nih.gov/dailymed/services/v2/spls/22805f0d-ba58-41ea-b245-19980abcda22.xml, history at .../spls/{setid}/history.json
- SHA-256: v7 9f380503b53e71c897e724c6f3c898872b54efbd88a8c03b74ec0d6ac2f9b6ed, v6 XML 9407eb3705c2d0206138ad04a1517859e2a45fa723ff4b3d84c0bd9c3a10e66c, 22805f0d 972048911c7b4211980fd735689b7404e7590f7aa135c678fa9f052b7b52c134
- Labeler on all three: Fenwal, Inc., DUNS 794519020.
- Printed label text, current v7 (label issue date 07/2023): "CODE 4B7891X NDC 0942-0641-04 1000 mL Fenwal" and "Manufactured by: Baxter Healthcare Corporation 65 Pitts Station Rd. Marion, NC 28752 USA Manufactured for: Fenwal, Inc. Lake Zurich, IL 60047 USA".
- Printed label text, v6, the version in force on Sep 26 2024 (label issue date 05/2008): "Manufactured by: Baxter Healthcare Corporation Deerfield, IL 60015 USA Manufactured for: Fenwal, Inc. Lake Zurich, IL 60047 USA". This version's printed text does not say Marion. Only its structured establishment record (DUNS 059140764) points to the Marion plant.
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
  - Title: "Product Allocations – Hurricane Impact on Baxter's North Cove, NC Facility"
  - "we are implementing allocations on the product codes listed in this letter, effective immediately."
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

Plain summary for the write-up: Fenwal was Baxter's blood business until Feb 2007, owned by TPG and Maverick from 2007 to 2012, and has been part of Fresenius Kabi since Dec 2012. In Sep 2024 its ACD-A label named Baxter's Marion plant as the factory.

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
  - "These medicines make up about 25 percent of Pfizer's sterile injectables used in U.S. hospitals, which equates to approximately 8 percent of the U.S. hospital supply."

### 3.3 Other labelers whose labels name the Rocky Mount plant
- Rayner Surgical Inc., Omidria, NDC 82604-600, set id f25d7a42-da2a-7310-e053-2995a90a590f v2 (effective 2023-07-07): manufacture establishments "Hospira" DUNS 093132819 and "Patheon Manufacturing Services LLC" DUNS 079415560. SHA-256 2a996c9eb85e9e979f9cc2fc7e9a321dea9a6b3b3a7a4e9f769b15b53b4f9f47.
- Omeros Corporation, Omidria, NDC 62225-600, set id 21470688-4e81-4ea5-ac38-f72e10552e7e v16 (effective 2026-04-08): the same two manufacture establishments. SHA-256 c7c0dfa5e290c3eb782f41af8a598f534c3b21474ea5cc4300b0e9bd1e752bc4.
- Omeros sold Omidria to Rayner: "Omeros Corporation (Nasdaq: OMER) today announced that it has completed the sale of OMIDRIA (phenylephrine and ketorolac intraocular solution) 1.0%/0.3% to Rayner Surgical Group Inc., an affiliate of Rayner Surgical Group Limited." Press release Dec 23 2021, SEC exhibit 99.1: https://www.sec.gov/Archives/edgar/data/1285819/000155837021017078/omer-20211223xex99d1.htm (SHA-256 53a10a581f6e1b4958744a5dacfc943788b8c38fccc3e510571929c1da21183b).
- ICU Medical FY2018 10-K: "Our IV Solutions are manufactured at our manufacturing facility in Austin, Texas and by a third party manufacturer Pfizer in Rocky Mount, North Carolina." https://www.sec.gov/Archives/edgar/data/883984/000088398419000007/icui1231201810-k.htm (SHA-256 9cd75f668ed34e9703d8408b56b788ea44d9e3f14b3254f12c534e1f1c2f5c60). The same filing says ICU bought Pfizer's Hospira Infusion Systems business.

## 4. Other ACD-A labels (who else sells ACD-A in the US)

From DailyMed, Dec 10 2026. Factories are the SPL establishments with operation MANUFACTURE.

| Labeler | NDC | Set id, version, effective | Factory named | In openFDA NDC file? |
|---|---|---|---|---|
| Fenwal, Inc. | 0942-0641 | see 1.4 | Baxter Healthcare Corporation 059140764 (Marion, NC) | yes |
| Fenwal, Inc. (ACD Blood-Pack units) | 0942-9001 | ba894daa-688e-4a9e-bd74-e71797f951bb v9, 2022-04-27 | Fenwal International, Inc. 091164590 | yes |
| Terumo BCT, Ltd | 14537-820 | 0130d7c8-d067-4528-beb7-166559c33be9 v2, 2025-01-21 | Terumo BCT, Ltd 233649834 | yes |
| Arteriocyte Medical Systems, Inc. | 43203-852 | b850deac-161f-4bb0-ac7f-bceac2a230c0 v4, 2025-01-23 | Terumo BCT, Ltd. 233649834 | yes |
| Citra Labs LLC | 23731-6051 | 5bcd261e-ebba-4ecb-af22-e5aaeb04499b v5, 2023-02-14 | Citra Labs LLC 962863838 | yes |
| Haemonetics Manufacturing Inc | 53157-796 | ec28b740-2fd1-453e-9ee9-1aa20d223d6c v1, 2015-02-09 | Haemonetics Manufacturing Inc 078598396 | no |

These are what labels say today and on their effective dates. Whether each was on the market in Sep 2024 is not checked here.

## 5. Prior work we credit

Filled in below as each is opened and checked.

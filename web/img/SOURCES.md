# Image sources

Both images are FDA label images published on DailyMed (U.S. National Library of Medicine). They are copied unchanged.

| File | What it is | Set id and version | Source | Fetched |
|---|---|---|---|---|
| fenwal-acda-1000ml-label-v6.jpg | Fenwal ACD-A 1000 mL bag label, NDC 0942-0641-04, CODE 4B7891X, label issue date 05/2008. The label in force on Sep 26, 2024. | ab19b011-0a51-4f04-9881-d9fc7cae95ae, SPL version 6, effective 2022-02-11 | image-02.jpg inside https://dailymed.nlm.nih.gov/dailymed/getFile.cfm?setid=ab19b011-0a51-4f04-9881-d9fc7cae95ae&type=zip&version=6 | Dec 10, 2026, 15:40 UTC |
| fenwal-acda-1000ml-label-v7.jpg | The same bag label, NDC 0942-0641-04, CODE 4B7891X, label issue date 07/2023 | ab19b011-0a51-4f04-9881-d9fc7cae95ae, SPL version 7, effective 2025-11-25 | https://dailymed.nlm.nih.gov/dailymed/image.cfm?setid=ab19b011-0a51-4f04-9881-d9fc7cae95ae&name=image-02.jpg | Dec 10, 2026, 07:08 UTC |

What each version prints (checked in the SPL XML of each version on Dec 10, 2026):
- Version 6: "Manufactured by: Baxter Healthcare Corporation Deerfield, IL 60015 USA", then "Manufactured for: Fenwal, Inc. Lake Zurich, IL 60047 USA".
- Version 7: "Manufactured by: Baxter Healthcare Corporation 65 Pitts Station Rd. Marion, NC 28752 USA", then "Manufactured for: Fenwal, Inc. Lake Zurich, IL 60047 USA".
- The establishment list of both 1000 mL versions, and of the 500 mL label below, names Baxter Healthcare Corporation, DUNS 059140764, with operation MANUFACTURE.

The version 6 zip holds the SPL XML (052fbb41-5092-4bdb-a356-cbf27ce5bf23.xml: setId ab19b011, versionNumber 6, effectiveTime 20220211), image-01.jpg and image-02.jpg. image-02.jpg is the bag label.

NDC 0942-0641 covers two bags. Both images above are the 1000 mL bag (package 0942-0641-04). The other is the 500 mL bag, package 0942-0641-03, CODE 4B7898Q, set id 22805f0d-ba58-41ea-b245-19980abcda22, version 6, effective 2022-02-11, also in force on Sep 26, 2024. Its label prints "Manufactured by: Baxter Healthcare Corporation 65 Pitts Station Road Marion, North Carolina 28752". The page does not show its image. Where the store cites it, the page says which label the row came from.

SHA-256:
    14a2ea2dd4a4cabe75342312ab7fcf69e41c69c5ccbae0bbc2b24384916a0529  ab19b011 version 6 zip, as downloaded
    9407eb3705c2d0206138ad04a1517859e2a45fa723ff4b3d84c0bd9c3a10e66c  052fbb41-5092-4bdb-a356-cbf27ce5bf23.xml, in that zip
    51451a5a5adf085d3406abced5dff088125f035bcd29432d768df34be297bf71  img/fenwal-acda-1000ml-label-v6.jpg (image-02.jpg in that zip)
    094013acd08770b24ad3d4c642318fd9e26421b1478b5c14704f0d0a13e0781a  img/fenwal-acda-1000ml-label-v7.jpg

# Fixture store

Hand-written CSVs in the CONTRACT schema. Every company, plant and NDC here is made up for tests. None of it is real FDA data.

| Case | Products | Expected |
|---|---|---|
| Different labeler, same plant (the Fenwal shape) | 0001-0001 (Bigco) and 0002-0002 (Brandco), both at S012345678 | SAME_PLANT |
| One product named by two labels at once | 0002-0002 has set-brand-a v7 and set-brand-b v6 in force | two proof paths |
| Other plant, same registrant | 0001-0001 and 00003-001 (S023648251, leading zero, registered by Bigco) | SAME_REGISTRANT |
| Label names no factory | 0004-0004 names only a packer (OTHER_OP) | UNKNOWN |
| Independent | 0001-0001 and 0005-0005 | NO_SHARED_SOURCE |
| Dated label change | 0006-0006: v1 at the North Plant until 2024-06-01, v2 at its own plant after | SAME_PLANT on 2024-01-01, NO_SHARED_SOURCE today |
| Plant with no registrant | 0009-0012 at S090000009 | NO_SHARED_SOURCE, registrant null |
| Substitute hop | ACD-A to ALTCITRATE, MONODRUG to MONOSUB | nearest at 4 hops |
| No independent source | LONELY, only at the North Plant, no substitute | NONE_FOUND |
| No factory at all | 0004-0011 | nearest UNKNOWN |
| Event | fixture-flood hit S012345678 on 2024-09-26 | |

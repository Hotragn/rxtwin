# RxTwin visual identity

RxTwin is about one thing: the plant line in a label's small print. The identity borrows from the objects in that story: the label stock of an IV bag, the black type printed on it, the numbered gauge down its sides, a pharmacist's red pen, the amber of a shortage notice, and the green-grey of a plant floor. It should look like a working document someone marked up, not like a software template.

## Wordmark

"RxTwin" set in Public Sans ExtraBold (800), tight tracking (-0.035em), with one detail: a thin pen-red line under the name that starts as one stroke under "Rx" and splits into two strokes under "Twin". One source, two products: one plant line feeding two brands. The line is an inline SVG (`web/index.html`, class `wm-line`), drawn with a non-scaling 1.6 px stroke so it stays thin at any size.

Next to it, in regular weight: "Different company. Same plant."

The favicon (`web/img/favicon.svg`) is the same idea at 32 px: "Rx" in label stock on docket ink, with the forked line under it.

Don'ts: no pill icons, no capsules, no molecules, no gradients, no glow, no emoji.

## Palette

Seven colours, plus a white surface and a light rule. Each has one job. The tints and shades in `web/css/site.css` are working versions of these seven, used for fills behind text.

| Name | Hex | Job |
|---|---|---|
| Label Stock | `#F6F4EE` | Paper. The page background, like the white of a bag label under room light. |
| Surface | `#FFFFFF` | The one raised surface: the things you act on (a result, the search, an event card). Added in the Friday redesign. |
| Light Rule | `#E4DFD3` | The 1 px edge of that surface and the line between rows. Lighter than Ledger Rule so boxes stop shouting. Never text. |
| Docket Ink | `#17191C` | Ink. Body text, strong rules, the borders of boxes and stamps, focus rings. |
| Ledger Rule | `#C9C1AF` | Hairlines between rows and sections. Never used for text. |
| Pen Red | `#B42318` | `SAME_PLANT`, and the hand-drawn circle around the plant line. Text shade `#8F1C13` on wash `#F8E4DF`. |
| Stamp Violet | `#5B3A86` | `SAME_REGISTRANT`. The purple ink of lot and expiry stamps. Wash `#ECE5F3`. |
| Floor Green | `#33594A` | `NO_SHARED_SOURCE` and "hash matches". Text shade `#2C5041` on wash `#E2ECE6`. |
| Shortage Amber | `#F2B833` | `UNKNOWN` and sample mode. Text shade `#6E4300` on wash `#FBEBC2`, line `#B07A0C`. |

Contrast, measured with the WCAG 2 formula (`tests/web/test_contrast.py` checks every pair):

| Text on background | Ratio | AA (4.5:1) |
|---|---|---|
| Docket Ink on Label Stock | 16.01 | pass |
| Secondary ink `#464B52` on Label Stock | 7.99 | pass |
| Tertiary ink `#50555C` on Label Stock | 6.83 | pass |
| Tertiary ink on panel `#EEEAE0` | 6.25 | pass |
| Pen Red on Label Stock | 5.98 | pass |
| Pen Red text shade on its wash | 7.32 | pass |
| Stamp Violet on Label Stock | 7.97 | pass |
| Stamp Violet on its wash | 7.13 | pass |
| Floor Green text shade on its wash | 7.45 | pass |
| Amber text shade on its wash | 7.20 | pass |
| White on Pen Red (event tab in the path) | 6.57 | pass |
| Amber line `#B07A0C` on Label Stock (non-text, 3:1) | 3.39 | pass |

Colour is never the only signal. Every verdict also has its own glyph and always shows its code in text:

| Verdict | Glyph | Border |
|---|---|---|
| `SAME_PLANT` | a ring with a filled centre: one source | double, solid |
| `SAME_REGISTRANT` | two filled dots joined by a bracket above | double, solid |
| `NO_SHARED_SOURCE` | two separate open circles | double, solid |
| `UNKNOWN` | a dashed circle with a question mark | dashed |

Hash badges work the same way: a filled check for a match, a solid red disc for a mismatch, a dashed amber ring for sample mode, and the state is always written out in words.

## Type

Two families, both under the SIL Open Font License, self-hosted as woff2 in `web/fonts/` with their licences.

- **Public Sans** (variable, 100 to 900). The typeface of the U.S. Web Design System, made for federal websites. It has the plain authority of a government form, and its heavy weights sit close to the bold grotesque printed on the Fenwal label. 800 only for the wordmark and the one display line on a page; 600 for headings and labels; 400 for reading.
- **IBM Plex Mono** (400 and 600), only for codes a person types or reads back: NDCs, DUNS numbers, set ids, verdict codes, hashes and Cypher. Codes on a label are read character by character, so they get a monospace face. Labels are not codes, so they are sentence case in Public Sans.

Five sizes (Friday redesign, `web/css/tokens.css`): display 56/60, heading 32/40, subheading 20/28, body 18/29, small 15/22. Nothing smaller than 15 px, and small text is in a darker muted ink than before (6.83:1 on the paper).

### Why this pairing and this palette

We kept both families and the seven colours on purpose. A grotesque from a government design system and IBM's mono read as a public record and a terminal, which is what RxTwin is: FDA's own records, queried. A warm off-white ground with one near-black ink keeps long reading calm, and a single strong red has one job, `SAME_PLANT`, so the eye goes to it first. Violet, green and amber are muted and only mark the other verdicts. No gradients, no glow, no second accent. The redesign changed how the colours are used rather than which colours: fewer boxes, lighter rules, one white surface, and space instead of lines between sections.

## Custom elements

- **The label crop with a pen circle.** The real DailyMed label image, unaltered, with an SVG overlay in the image's own pixel space. The circle is drawn as a hand would draw it: it starts upper left, drifts outward as it goes round and overshoots its start. A short underline with a flick marks the brand. Both draw in once on load; with reduced motion they appear already drawn. Code: `web/js/marks.js`.
- **The label gauge as section numbers.** The bag label prints a numbered gauge, 1 to 9, down both sides. The sections of the worked example on /case/ start with the same mark in heavy type.
- **The idea, drawn once.** The first screen of / has one original SVG (in `web/index.html`, decorative and hidden from screen readers): two labels from different labelers, each with the plant line circled in Pen Red, joined to one plant. The two lines and the circles draw once on load; with reduced motion they appear drawn.
- **The path diagram.** Labeler, product, plant on the label, FDA registrant, as connected boxes with orthogonal connectors and relationship names on the lines, like a draw.io diagram traced by hand: each box edge has a small seeded wobble, the same on every load. The shared plant is outlined in Pen Red; a plant hit by an event carries a red tab. On narrow screens the diagram turns vertical. Screen readers get the same path as a list of sentences. Code: `web/js/path-diagram.js`.
- **Verdict stamps.** The verdict code in monospace inside a double rule, like a rubber stamp. The large stamp in the first screen sits rotated 1.2 degrees and lands with a short press; with reduced motion it just appears.
- **Hash badges.** A small round mark plus words: "Re-ran live in your browser in N ms: hash matches", with the first ten hex digits of the hash.

## Why

Judges see many dark dashboards with neon accents and gradient hero blocks. RxTwin's subject is printed paper, so the page looks like paper. The red pen is the one loud colour, kept for the moment that matters: the plant line and the `SAME_PLANT` verdict.

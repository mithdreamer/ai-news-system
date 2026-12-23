# Editorial identity
A news-first redesign of quiet-reading-redesign (62a46c404457c32e481fb71adeb7c224a218efde). The real digest is calm but recognizably news: a new original A/news-lines SVG mark, typographic editorial lead and restrained red section labels, real publisher and original RSS time under every story, independent links to publisher, optional remaining lead summary and alternate reporting disclosure. Missing/ambiguous source time is omitted, never replaced with ingestion time. One ranked lead and next three ordered stories are grouped separately, never duplicated in category results. Native mobile category select is visually an understated editorial text-and-chevron control; desktop choices share selection. TR/EN visible toggles have full language labels, persist preference. Existing archive/search, installation, source safety, bilingual empty states, and newsletter unchanged except shared website typography/provenance on search page. No generated imagery.

## Fonts
Lora Regular and Bold and IBM Plex Sans Regular and Bold were sourced from the local open-source font installation, converted losslessly to WOFF by fontTools for this branch, and checked for Turkish glyphs İıĞğŞşÇçÖöÜü. OFL 1.1 licenses are colocated in docs/assets/fonts. Existing Source Sans 3 remains as a fallback. Font files are pinned in the branch; service worker v14 precaches the new exact assets.

## Release scope
Only source, static styles/JS/WOFF assets/licenses, and tests are changed. No generated issue pages, news data, deployment workflow, or live newsletter changes.
ac32042e8a4a02a6e54a114ee7cfc2a51c8e5c82fbc5d7d60953e9444b65642a  docs/assets/fonts/editorial-lora-bold.woff
41d2ee6ca6eeab2cfa2e036ce53e5507ee52bfb31f2542c743001987ca0c19e8  docs/assets/fonts/editorial-lora-regular.woff
0dfcaa61f478ec5bd9b772cd68ade69245ecab0dd6b18e61af7d27b3655a8b5f  docs/assets/fonts/editorial-plex-bold.woff
1fc75a734bad1d97dfe2d64e094d615976ced50d110c783dc53aaecd56f8c2ba  docs/assets/fonts/editorial-plex-regular.woff

# AI Haber redesign

Base: mithdreamer/ai-news-system, upstream main at ca92fbe.

A news brief should show the actual reporting first. The saved edition date and a source link stay close to the main story; short headlines create a second reading path without repeating the lead’s summary. The newspaper-like layout uses paper, a restrained green accent, and typographic hierarchy instead of decorative grids, hero art or animation.

The original repository’s Turkish and English feed logic, coverage-based ranking, related sources, Buttondown form, archive search, install flow and service worker are retained. The checked-in issue is July 10, 2026 and contains only Turkish items. Bilingual switching and multi-source links were additionally exercised with local fixtures. Nothing was sent to Buttondown; form destination and validation markup were inspected. Offline reload passed in Chromium; actual iOS installation was not tested.

To preview the existing build, serve the website folder with any static server. From the source checkout, the following commands render the repository’s saved data and start a local server without fetching, sending or publishing:

```sh
python scripts/render_snapshot.py
python -m http.server 8000 --directory docs
```

Open http://localhost:8000/. Search and offline require a server rather than opening an HTML file directly.

# Editorial photographs

The existing editorial reading layout keeps the story headline, source, publication date, and expandable summary. When a photo is independently cleared, a small thumbnail sits beside the headline or the lead's summary. Unmatched or missing photos leave the original text layout intact. No AI photo generation, generic stock images, publisher hotlinks, or third-party image tracking.

## Selection and rights

`config/editorial_photos.json` is an explicit, reviewed catalogue. Each asset includes its original file page, author, specific license, date, localized alt text, stored filename and dimensions. The deployed photo is visibly labelled as an archive photo with its year; the caption links to the local, bilingual credits page, which links to the original file and license. Images are resized, re-encoded, and stripped of camera GPS/EXIF, without retouching or cropping the photograph. The CC BY-SA asset remains under its image-specific license; the site's code is separate. No creator endorsement is implied.

Exact assignments require the reviewed story URL **and** headline. Durable automatic rules cover narrow named institutions only (IMF / ECB) in economy/world categories. They do not use semantic guesswork, RSS thumbnails, or news event matching. Sensitive stories (violence, casualty, accusations, arrests) are excluded from automatic rules. A context photograph never claims to show the current event. The reviewed older SpaceX photograph explicitly says 2024 IFT-5; the 2010 public-event portrait is used only with the exact matched article, not automatically for deaths or other stories.

An RSS media URL alone is not a license. For example, [BBC terms](https://downloads.bbc.co.uk/usingthebbc/bbc_terms_of_use_19September2022english.pdf#page=20), [Anadolu Ajansı's republication warning](https://www.aa.com.tr/tr/p/yasal-uyari), [Dünya Gazetesi](https://www.dunya.com/p/kunye) and [Al Jazeera terms](https://www.aljazeera.com/terms-and-conditions/) restrict reuse of material. No publisher images from these feeds have been added. Individual Commons file pages were checked for the licenses shown in the catalog; personality and other non-copyright rights are separate.

## Add an approved photo

1. Verify the actual pictured subject, date, individual file's rights and creator. Never infer rights from being present in a feed or result snippet. Check other rights and editorial appropriateness.
2. Download the file once; use a small optimized version of the same photograph in `docs/assets/editorial-photos/`. Preserve the original composition; strip metadata that does not need to reach readers.
3. Add the file and full attribution data in the catalog. For an individual or an event, add the exact original article URL and its exact headline. A reusable institution rule requires editorial review and clearly archival context. Leave unmatched articles text-only.
4. Run the snapshot generator and tests. The existing daily pipeline preserves the committed assets and regenerates photo credits and archive pages. Optional photo precaching never blocks service worker installation. New photos load same-origin and cache on first view; the four small initial photos are optionally precached for offline reading.
5. Check a mobile and desktop screenshot, valid attribution links, absence of external image requests, all existing story links and zero placeholder space when a photo is absent.

The catalog intentionally does not promise an image on every story or an automatically fetched image for every day. New asset rights and contextual relevance must be reviewed.

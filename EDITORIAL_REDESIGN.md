# Editorial redesign decision record (22 December 2026)

## Product and scope

AI Haber is an automatically compiled bilingual news edition, not a SaaS landing page. A reader should be able to recognize the edition, scan the important headlines, read an actual summary and reach the original news source. The website and email use the same newspaper-like visual language, without inventing reporting, photos, engagement figures or endorsements.

## Reference decisions

- [The Guardian world news](https://www.theguardian.com/world/all) (current indexed public page, 22 Dec 2026): date-grouped edition hierarchy, individual headlines and source/time relationships. Transfer the news-first structure, not their branding, photos or page composition. We inspected content structure, not motion or a pixel-for-pixel visual audit.
- [Axios AM, 1 Dec 2026](https://www.axios.com/newsletters/axios-am-236c5b59-dd1f-4f2b-bd6c-febead1ec2b3) (public newsletter content): an important story first, scannable discrete editorial units and original source actions. Transfer information order, not Axios branding, emoji headings or proprietary phrasing.
- Counterexample: the actual prior AI Haber email on a narrow dark mobile client. Seven columns forced “102” and Turkish words into vertical fragments, while a duplicate banner displaced actual news. The same issue was reproduced in a narrow simulated provider frame, not inferred from the code alone.

## Art direction

An independent publication, with a heavy serif masthead, restrained warm paper and brick-red typography, thin double-rule masthead and flat category rails, readable article type, and a single lead surface. The headline itself is the primary link; the article summary and original sources are the proof. No decorative graphics, repeated CTA buttons, statistics cards or marketing tagline. The newsletter is one presentation-table column with inline base styling; dark mode enhancement is optional. Buttondown retains its own provider header and unsubscribe footer.

## Paired critique and revision

Same 22 Dec 2026 edition, 102 stories: 75 Turkish, 27 English. Compared the v075 website and old email with the same underlying items. The first v2 render still left too much empty space inside the stretched desktop headline panel; the mobile headline began around y267. Revised the card to natural height, reduced the side digest from four to three unique stories (the fourth remains in the category feed), moved source metadata immediately after the summary, and tightened the masthead, controls and headline spacing. At 390px the real headline starts near y244 instead of y422 in v075, and another actual headline is visible before the bottom navigation. Mobile lead summary is a native disclosure, closed initially; it is open initially on desktop. Every headline and source remains reachable.

The original email contained a multicolumn statistic display and repeated CTA. The new single-column version places actual headlines immediately after a short text-only edition identifier. Further iteration removed duplicated date/branding content under the provider chrome and redundant markup while retaining content. Direct headlines are links with a thin underline where supported; the standard inline underline remains the fallback.

## Delivery limits

Responsive browser checks use the actual edition snapshot and a simulated email-provider wrapper. Light/dark browser emulation and style-stripped narrow views are not physical Gmail, Outlook or Apple Mail delivery proof. Gmail may clip long messages around 102 KB including provider-added tracking and wrappers; 87,617 bytes of extracted HTML for this edition leaves margin, but does not guarantee clipping immunity for this or future editions. No provider settings, sending, live website deployment or release changes are made by this branch.

Sources: [Gmail CSS support](https://developers.google.com/workspace/gmail/design/css), [Buttondown email design](https://docs.buttondown.com/designing-your-email), [Gmail clipping](https://mailchimp.com/help/gmail-is-clipping-my-email).

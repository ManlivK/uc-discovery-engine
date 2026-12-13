# AI Evidence Log: UC Repeat-Booking Discovery Engine

_Generated from the engine database. Customer text appears only in redacted form._

## How this log answers the brief

### a) Sources and volume

| Source | Method | AI labeller | Dates analysed | Collected | Read by AI | Analysed |
|---|---|---|---|---|---|---|
| Google Play | Play scraper, India store | Haiku | 2025-12-02 to 2026-12-01 | 16,244 | 2,500 | 2,500 |
| YouTube | YouTube API, region India | Haiku + Sonnet | 2023-12-16 to 2026-12-01 | 4,391 | 806 | 758 |
| App Store | Apple RSS feed, India store | Haiku | 2026-02-22 to 2026-11-30 | 599 | 429 | 339 |
| Reddit | hand-picked, manual import | Sonnet | 2023-12-08 to 2026-06-02 | 64 | 58 | 42 |
| Trustpilot | manual import | Sonnet | 2026-09-30 to 2026-12-01 | 15 | 14 | 14 |
| **Total** | | | | **21,313** | **3,807** | **3,653** |

Method: collect (India only) → remove duplicates → AI keeps relevant customer text → AI labels it against a fixed codebook (read by AI) → items inside each source's time window are analysed. Most of the drop is short reviews (under 8 words), used only for the star mix.

### b) Golden set

20 items labelled blind by me. **Overall agreement 73% (131 of 180 decisions).** Best: service category 90%, redo/warranty flag 90% (κ ≈ 0: almost no items are redos, see section 6). Worst: reasons for not coming back 45% (whole list had to match). Main failure types:

- **Over-tagging:** 'pro behaviour' tagged when the company cancelled for lack of maids.
- **Too-wide definition read literally:** a billing dispute flagged as a redo visit.
- **Inconsistent:** two similar happy one-off jobs got different 'reasons to book again'.
- **No code fits:** a request for a service not offered fell into 'other'.
- In several disagreements the AI was right and I had over-inferred (a recommendation read as a rebooking).

### c) Three AI outputs I rejected or corrected

**1. Hinglish themes grouped by language, not meaning**
- *AI did:* clustered Hinglish reviews together whatever their reason (one 'cancellations' theme was mostly unrelated Hinglish complaints).
- *I changed:* re-clustered on each review's English labelling explanation.
- *Why:* themes must group reasons, not languages.

**2. Our own YouTube search queries inflated topics**
- *AI did:* counted comments found by our topic searches towards that topic.
- *I changed:* excluded them from that theme's reach: DIY AC cleaning 6.9% → 0.9%, water purifier 11.2% → 3.1%.
- *Why:* we chose the search terms, so they don't show how common a reason is.

**3. 96 creator replies counted as customers**
- *AI did:* classified replies written by the video's own channel as customer voice.
- *I changed:* matched hashed authors to each video's channel, excluded them, re-ran all statistics.
- *Why:* a creator replying on their own video is not a customer.

### d) Totals

**82 corrections logged** (all in section 5). **Total AI cost $7.20** (59 recorded AI runs).

<!-- pagebreak -->


## Key figures (as shown in the app)

- **Reviews in the analysis:** 3,653 (of 3,807 read in detail by the AI; the rest fall outside each source's analysis time window).
- **AI agrees with a person:** 73% (131 of 180 field decisions on 20 hand-labelled reviews; an empty answer and 'none' count as the same).
- **Corrections logged:** 82 (every one is listed in section 5).
- **Total AI cost:** $7.20 ($7.2034 exactly, across 59 recorded AI runs).


## Ranked opportunities and customer-side actions

Share = share of reviews giving a reason (bias-adjusted). Themes whose real fix needs price, discounts or changes to how professionals are paid or managed are listed as not ranked.


**Nothing went wrong, they just didn't come back**

- Fixed packages; a maid or local person covers the rest (1.9%; rank 1): Let customers describe add-on tasks before booking
- Booking off the app (1.6%; rank 2): Match local flexibility on small, quick jobs
- Cleaning the AC themselves (0.9%; rank 3): Offer the parts of the job customers cannot easily do themselves
- Can't choose the professional or the job details (0.7%; rank 4): Let customers request their previous professional, or see who is available, when booking
- Minimum charges make small jobs not worth it (under 0.1%; rank 5): Help customer bundle small jobs into one booking

**Booking or delivery fell through**

- Last-minute cancellations and no-shows (16%; rank 1): Confirm or offer alternatives before any change; never reschedule without customer consent
- The app and booking get in the way (6.3%; rank 2): Fix the specific app/booking friction
- Got less than what was booked (0.8%; rank 3): Make inclusions clearer before booking; confirm at job start.
- Service not offered in their area (2.9%; rank 4): None (coverage decision)

**Something went wrong with the service**

- Unhappy with the Native water purifier (3.1%; rank 1): Honest product specs, proactive installation scheduling and clear warranty steps
- Thinks Urban Company is a scam (2.7%; rank 2): Transparent pricing breakdowns, visible guarantees and fast public resolution of complaints
- Can't reach a human (3.0%; rank 3): A clear 'talk to a person' button after two unhelpful chatbot replies, plus a promised callback time
- Doubted the diagnosis and went to a local technician (1.6%; rank 4): Transparent diagnosis: show the fault with photos/explanation before quoting; easy second-opinion option
- Cleaning done badly, skipped, or charged but not done (6.5%; not ranked (needs price or pay changes)): Partly: set clear expectations and a one-tap redo/complaint path at job completion
- AC repair didn't last (2.9%; not ranked (needs price or pay changes)): Partly: set clear expectations and a one-tap redo/complaint path at job completion
- Used parts in repairs and refused refunds (2.0%; not ranked (needs price or pay changes)): Partly: set clear expectations and a one-tap redo/complaint path at job completion
- Maids doing bad work, stealing or misbehaving (1.8%; not ranked (needs price or pay changes)): Partly: set clear expectations and a one-tap redo/complaint path at job completion
- Professionals pushing for 5-star ratings (1.9%; not ranked (needs price or pay changes)): Partly: live ETA, easy reschedule and instant replacement when a pro is late or no-show
- Poor service and support that doesn't respond (2.0%; not ranked (needs price or pay changes)): Partly: set clear expectations and a one-tap redo/complaint path at job completion
- Painting or carpentry poor or unfinished (0.3%; not ranked (needs price or pay changes)): Partly: set clear expectations and a one-tap redo/complaint path at job completion
- Repairs not fixed, with hidden or inflated charges (0.3%; not ranked (needs price or pay changes)): Partly: set clear expectations and a one-tap redo/complaint path at job completion

**Price**

- Unclear terms or charges (0.4%; rank 1): Itemised, upfront disclosure of rules, exclusions, parts prices and offer terms
- Prices and extra charges feel high compared with locals (5.4%; not ranked (needs price or pay changes)): None without changing prices (value explanation only)
- Prefer cheaper local vendors (1.0%; not ranked (needs price or pay changes)): None without changing prices (value explanation only)
- Unfair payment and cancellation terms (0.7%; not ranked (needs price or pay changes)): Partly: state fees before booking and waive them when UC cancels (the terms themselves are pricing)

## 1. Sources & volume

| source         | method                                                                    | earliest   | latest     |   items stored |   label eligible |   after dedupe |   after relevance |   dropped irrelevant |   dropped non india |   speaker customer |   label sample |   labelled | label model       |
|:---------------|:--------------------------------------------------------------------------|:-----------|:-----------|---------------:|-----------------:|---------------:|------------------:|---------------------:|--------------------:|-------------------:|---------------:|-----------:|:------------------|
| play           | google-play-scraper (country=in)                                          | 2025-12-01 | 2026-12-01 |          16244 |             5000 |           4999 |              4897 |                   89 |                  13 |               4930 |           2500 |       2500 | claude-haiku-5-5  |
| youtube        | YouTube Data API v3 (regionCode=IN)                                       | 2019-09-22 | 2026-12-02 |           4391 |             2140 |           2100 |              1168 |                  737 |                  22 |                943 |            905 |        905 | claude-haiku-5-5  |
| appstore       | Apple public RSS JSON (storefront=in)                                     | 2017-12-21 | 2026-11-30 |            599 |              436 |            435 |               430 |                    5 |                   0 |                433 |            429 |        429 | claude-haiku-5-5  |
| reddit         | manual_import (my_manual_data.csv)                                        | 2023-12-02 | 2026-06-02 |             64 |               61 |             61 |                61 |                    0 |                   0 |                 58 |             58 |         58 | claude-sonnet-5-5 |
| company_report | pdf upload (URBANCO_17102026193006_Urban_Company_Transcript_16102026.pdf) | 2026-10-16 | 2026-10-16 |             52 |                0 |              0 |                 0 |                    0 |                   0 |                  0 |              0 |          0 |                   |
| trustpilot     | manual_import (my_manual_data.csv)                                        | 2026-09-30 | 2026-12-01 |             15 |               15 |             14 |                14 |                    0 |                   0 |                 14 |             14 |         14 | claude-sonnet-5-5 |

- **reddit**: Dates were approximated from Reddit relative timestamps (e.g. '3y ago') as of 2 Dec 2026, so many fall on the 2nd of a month. Kept as given (owner decision 2026-12-03); rows outside the 36-month window stay historical (17 rows dated 2023-12-02).

- **youtube**: Limitation: non-brand YouTube yielded only 262 customer comments after the relevance-v4 filter (most non-brand comments are creator chatter or how-to reactions). Silent-churn evidence from this source is thin; it is supplemented by non-brand Reddit and should be validated in primary research.

## 1b. Data audits (no LLM)

- **Creator replies:** 972 YouTube comments were written by the channel that owns the video (author hash = hash of the video's channel ID). 529 were stored as items, 102 had been classified as customer voice and 96 were in the analysis. All are now excluded (drop_reason = 'creator_reply'); statistics and rankings were re-run.
- **Promotional comments** (rule: links, phone numbers or handles (already redacted), subscribe/my channel, contact/call/DM us, promo/coupon/referral code, link in bio, follow me, book now): 101 among relevant items, 66 in the analysis (appstore 1, play 16, youtube_brand 43, youtube_non_brand 6). Counted, not excluded.

## 2. Measured bias

Public Play histogram is 86.3% 5-star and 2.8% 1-star (2,153,918 ratings), but the substantive (8+ word) review sample is 58.6% 1-star and 27.3% 5-star (n=5,000). Written reviews over-represent unhappy customers; Milestone 6 reweights results to the public histogram.

## 3. Labelling model comparison (Milestone 4 review)

On the same 52 stratified items, Sonnet 5.5 assigned 10 not-experience non-repeat codes that Haiku 5.5 missed; Haiku assigned 0 that Sonnet missed. Agreement: valence 94%, repeat_signal 83%, non_repeat_drivers 69% (exact set). Under the fixed API budget, Sonnet labels Reddit + Trustpilot and Haiku labels Play (sample), App Store and YouTube. The size of Haiku's under-count was then measured on 202 items (section 4: model calibration).

## 4. Model calibration: Haiku 5.5 vs Sonnet 5.5 on the same items

Sample (fixed seed, 202 items): A_happy_no_repeat 42, B_play_4_5_star 100, C_youtube_non_brand 60. Sonnet labels stored separately (run_tag calib_v1); the counted label (items.label_model) stays Haiku's. Not-experience codes = the codebook's `not_experience` group.

### Agreement

| group | n | valence | repeat_signal |
|---|---|---|---|
| appstore | 5 | 80% | 100% |
| play | 123 | 91% | 87% |
| youtube_brand | 12 | 75% | 83% |
| youtube_non_brand | 62 | 90% | 97% |
| ALL | 202 | 90% | 90% |

### Not-experience codes: Haiku vs Sonnet on the same items

| group | code | n | Haiku k (rate) | Sonnet k (rate) | under-count factor (Sonnet/Haiku) |
|---|---|---|---|---|---|
| ALL | ANY_not_experience | 202 | 53 (26.2%) | 63 (31.2%) | 1.19x |
| ALL | diy | 202 | 16 (7.9%) | 20 (9.9%) | 1.25x |
| ALL | service_not_available_in_city | 202 | 11 (5.4%) | 11 (5.4%) | 1.00x |
| ALL | app_or_booking_friction | 202 | 8 (4.0%) | 8 (4.0%) | 1.00x |
| ALL | rigid_scope_vs_flexible_local | 202 | 4 (2.0%) | 6 (3.0%) | 1.50x |
| ALL | slot_or_availability_issue | 202 | 5 (2.5%) | 5 (2.5%) | 1.00x |
| ALL | unaware_uc_offers_that_category | 202 | 1 (0.5%) | 4 (2.0%) | 4.00x |
| ALL | need_is_infrequent_or_seasonal | 202 | 2 (1.0%) | 3 (1.5%) | 1.50x |
| ALL | unclear_when_service_is_due | 202 | 2 (1.0%) | 3 (1.5%) | 1.50x |
| ALL | contacted_same_pro_directly | 202 | 1 (0.5%) | 2 (1.0%) | 2.00x |
| ALL | has_regular_help_or_own_vendor | 202 | 2 (1.0%) | 2 (1.0%) | 1.00x |
| ALL | small_job_below_minimum | 202 | 2 (1.0%) | 2 (1.0%) | 1.00x |
| ALL | wants_same_or_chosen_professional | 202 | 1 (0.5%) | 2 (1.0%) | 2.00x |
| ALL | went_to_local_provider | 202 | 1 (0.5%) | 1 (0.5%) | 1.00x |
| ALL | category_narrowing | 202 | 1 (0.5%) | 0 (0.0%) | 0.00x |
| appstore | ANY_not_experience | 5 | 2 (40.0%) | 4 (80.0%) | 2.00x |
| appstore | app_or_booking_friction | 5 | 1 (20.0%) | 1 (20.0%) | 1.00x |
| appstore | rigid_scope_vs_flexible_local | 5 | 0 (0.0%) | 1 (20.0%) | n/a (Haiku 0) |
| appstore | service_not_available_in_city | 5 | 1 (20.0%) | 1 (20.0%) | 1.00x |
| appstore | unaware_uc_offers_that_category | 5 | 0 (0.0%) | 1 (20.0%) | n/a (Haiku 0) |
| play | ANY_not_experience | 123 | 26 (21.1%) | 29 (23.6%) | 1.12x |
| play | service_not_available_in_city | 123 | 8 (6.5%) | 8 (6.5%) | 1.00x |
| play | app_or_booking_friction | 123 | 6 (4.9%) | 6 (4.9%) | 1.00x |
| play | rigid_scope_vs_flexible_local | 123 | 4 (3.3%) | 5 (4.1%) | 1.25x |
| play | slot_or_availability_issue | 123 | 5 (4.1%) | 5 (4.1%) | 1.00x |
| play | unaware_uc_offers_that_category | 123 | 1 (0.8%) | 3 (2.4%) | 3.00x |
| play | small_job_below_minimum | 123 | 2 (1.6%) | 2 (1.6%) | 1.00x |
| play | wants_same_or_chosen_professional | 123 | 0 (0.0%) | 2 (1.6%) | n/a (Haiku 0) |
| play | contacted_same_pro_directly | 123 | 0 (0.0%) | 1 (0.8%) | n/a (Haiku 0) |
| play | has_regular_help_or_own_vendor | 123 | 2 (1.6%) | 1 (0.8%) | 0.50x |
| play | need_is_infrequent_or_seasonal | 123 | 0 (0.0%) | 1 (0.8%) | n/a (Haiku 0) |
| play | category_narrowing | 123 | 1 (0.8%) | 0 (0.0%) | 0.00x |
| youtube_brand | ANY_not_experience | 12 | 6 (50.0%) | 3 (25.0%) | 0.50x |
| youtube_brand | app_or_booking_friction | 12 | 1 (8.3%) | 1 (8.3%) | 1.00x |
| youtube_brand | contacted_same_pro_directly | 12 | 1 (8.3%) | 1 (8.3%) | 1.00x |
| youtube_brand | service_not_available_in_city | 12 | 1 (8.3%) | 1 (8.3%) | 1.00x |
| youtube_brand | need_is_infrequent_or_seasonal | 12 | 1 (8.3%) | 0 (0.0%) | 0.00x |
| youtube_brand | unclear_when_service_is_due | 12 | 2 (16.7%) | 0 (0.0%) | 0.00x |
| youtube_brand | wants_same_or_chosen_professional | 12 | 1 (8.3%) | 0 (0.0%) | 0.00x |
| youtube_non_brand | ANY_not_experience | 62 | 19 (30.6%) | 27 (43.5%) | 1.42x |
| youtube_non_brand | diy | 62 | 16 (25.8%) | 20 (32.3%) | 1.25x |
| youtube_non_brand | unclear_when_service_is_due | 62 | 0 (0.0%) | 3 (4.8%) | n/a (Haiku 0) |
| youtube_non_brand | need_is_infrequent_or_seasonal | 62 | 1 (1.6%) | 2 (3.2%) | 2.00x |
| youtube_non_brand | has_regular_help_or_own_vendor | 62 | 0 (0.0%) | 1 (1.6%) | n/a (Haiku 0) |
| youtube_non_brand | service_not_available_in_city | 62 | 1 (1.6%) | 1 (1.6%) | 1.00x |
| youtube_non_brand | went_to_local_provider | 62 | 1 (1.6%) | 1 (1.6%) | 1.00x |

### Adjusted estimates (ESTIMATE: raw Haiku rate x calibration factor)

Calibration items are not a random sample of each source (Play: 4-5★ and happy-but-no-repeat only), so the factor assumes the same under-count across star levels; codes with very small calibration counts have wide uncertainty. Raw Haiku numbers stay the reported figures; adjusted ones are shown beside them.

| group | code | full sample n | raw Haiku k (rate) | calibration n (Haiku k / Sonnet k) | factor | adjusted rate (estimate) |
|---|---|---|---|---|---|---|
| play | app_or_booking_friction | 2500 | 370 (14.8%) | 123 (6 / 6) | 1.00x | 14.8% |
| play | category_narrowing | 2500 | 2 (0.1%) | 123 (1 / 0) | 0.00x | 0.0% |
| play | contacted_same_pro_directly | 2500 | 2 (0.1%) | 123 (0 / 1) | n/a (Haiku 0) | n/a |
| play | has_regular_help_or_own_vendor | 2500 | 2 (0.1%) | 123 (2 / 1) | 0.50x | 0.0% |
| play | need_is_infrequent_or_seasonal | 2500 | 0 (0.0%) | 123 (0 / 1) | n/a (Haiku 0) | n/a |
| play | rigid_scope_vs_flexible_local | 2500 | 43 (1.7%) | 123 (4 / 5) | 1.25x | 2.1% |
| play | service_not_available_in_city | 2500 | 62 (2.5%) | 123 (8 / 8) | 1.00x | 2.5% |
| play | slot_or_availability_issue | 2500 | 163 (6.5%) | 123 (5 / 5) | 1.00x | 6.5% |
| play | small_job_below_minimum | 2500 | 12 (0.5%) | 123 (2 / 2) | 1.00x | 0.5% |
| play | unaware_uc_offers_that_category | 2500 | 3 (0.1%) | 123 (1 / 3) | 3.00x | 0.4% |
| play | wants_same_or_chosen_professional | 2500 | 14 (0.6%) | 123 (0 / 2) | n/a (Haiku 0) | n/a |
| play | ANY_not_experience | 2500 | 649 (26.0%) | 123 (26 / 29) | 1.12x | 29.0% |
| youtube_non_brand | diy | 256 | 70 (27.3%) | 62 (16 / 20) | 1.25x | 34.2% |
| youtube_non_brand | has_regular_help_or_own_vendor | 256 | 0 (0.0%) | 62 (0 / 1) | n/a (Haiku 0) | n/a |
| youtube_non_brand | need_is_infrequent_or_seasonal | 256 | 3 (1.2%) | 62 (1 / 2) | 2.00x | 2.3% |
| youtube_non_brand | service_not_available_in_city | 256 | 3 (1.2%) | 62 (1 / 1) | 1.00x | 1.2% |
| youtube_non_brand | unclear_when_service_is_due | 256 | 3 (1.2%) | 62 (0 / 3) | n/a (Haiku 0) | n/a |
| youtube_non_brand | went_to_local_provider | 256 | 2 (0.8%) | 62 (1 / 1) | 1.00x | 0.8% |
| youtube_non_brand | ANY_not_experience | 256 | 82 (32.0%) | 62 (19 / 27) | 1.42x | 45.5% |

## 4b. Non-repeat driver groups, per source

Share of labelled items (current period, counted label) with at least one code in each group. **Raw** numbers are the reported figures. For Haiku-labelled sources, the **calibrated estimate** multiplies the raw rate by the Sonnet/Haiku ratio for that group measured on the same calibration items (calibration n shown); factors from fewer than 30 calibration items are marked ⚠ (unreliable). App Store calibration had only 5 items, so no estimate is given. Reddit and Trustpilot are Sonnet-labelled (no adjustment).

| source | labelled by | group | n | raw k (rate) | calibration n | factor | calibrated estimate |
|---|---|---|---|---|---|---|---|
| play | claude-haiku-5-5 | experience_failure | 2500 | 1326 (53.0%) | 123 | 1.00x | 53.0% |
| play | claude-haiku-5-5 | fulfilment_failure | 2500 | 546 (21.8%) | 123 | 1.06x | 23.1% |
| play | claude-haiku-5-5 | nothing_went_wrong | 2500 | 130 (5.2%) | 123 | 1.33x | 6.9% |
| play | claude-haiku-5-5 | price | 2500 | 456 (18.2%) | 123 | 0.89x | 16.2% |
| play | claude-haiku-5-5 | other | 2500 | 114 (4.6%) | 123 | 0.67x | 3.0% |
| play | claude-haiku-5-5 | nothing_went_wrong (positive/neutral/mixed only) | 841 | 24 (2.9%) | 120 | 1.33x | 3.8% |
| appstore | claude-haiku-5-5 | experience_failure | 339 | 189 (55.8%) | 5 | 1.00x ⚠ | 55.8% ⚠ |
| appstore | claude-haiku-5-5 | fulfilment_failure | 339 | 84 (24.8%) | 5 | 1.00x ⚠ | 24.8% ⚠ |
| appstore | claude-haiku-5-5 | nothing_went_wrong | 339 | 14 (4.1%) | 5 | n/a (Haiku 0 in calibration) |  |
| appstore | claude-haiku-5-5 | price | 339 | 59 (17.4%) | 5 | n/a (Haiku 0 in calibration) |  |
| appstore | claude-haiku-5-5 | other | 339 | 13 (3.8%) | 5 | 0.00x ⚠ | 0.0% ⚠ |
| appstore | claude-haiku-5-5 | nothing_went_wrong (positive/neutral/mixed only) | 118 | 1 (0.8%) | 5 | n/a (Haiku 0 in calibration) |  |
| youtube_brand | claude-haiku-5-5 | experience_failure | 597 | 204 (34.2%) | 12 | 0.50x ⚠ | 17.1% ⚠ |
| youtube_brand | claude-haiku-5-5 | fulfilment_failure | 597 | 34 (5.7%) | 12 | 1.00x ⚠ | 5.7% ⚠ |
| youtube_brand | claude-haiku-5-5 | nothing_went_wrong | 597 | 26 (4.4%) | 12 | 0.25x ⚠ | 1.1% ⚠ |
| youtube_brand | claude-haiku-5-5 | price | 597 | 53 (8.9%) | 12 | 0.00x ⚠ | 0.0% ⚠ |
| youtube_brand | claude-haiku-5-5 | other | 597 | 43 (7.2%) | 12 | 0.67x ⚠ | 4.8% ⚠ |
| youtube_brand | claude-haiku-5-5 | nothing_went_wrong (positive/neutral/mixed only) | 98 | 4 (4.1%) | 12 | 0.25x ⚠ | 1.0% ⚠ |
| youtube_non_brand | claude-haiku-5-5, claude-sonnet-5-5 | experience_failure | 257 | 17 (6.6%) | 62 | 1.00x | 6.6% |
| youtube_non_brand | claude-haiku-5-5, claude-sonnet-5-5 | fulfilment_failure | 257 | 3 (1.2%) | 62 | 1.00x | 1.2% |
| youtube_non_brand | claude-haiku-5-5, claude-sonnet-5-5 | nothing_went_wrong | 257 | 81 (31.5%) | 62 | 1.44x | 45.5% |
| youtube_non_brand | claude-haiku-5-5, claude-sonnet-5-5 | price | 257 | 10 (3.9%) | 62 | 1.00x | 3.9% |
| youtube_non_brand | claude-haiku-5-5, claude-sonnet-5-5 | other | 257 | 5 (1.9%) | 62 | 0.00x | 0.0% |
| youtube_non_brand | claude-haiku-5-5, claude-sonnet-5-5 | nothing_went_wrong (positive/neutral/mixed only) | 17 | 3 (17.6%) | 6 | 1.50x ⚠ | 26.5% ⚠ |
| reddit | claude-sonnet-5-5 | experience_failure | 42 | 19 (45.2%) |  |  |  |
| reddit | claude-sonnet-5-5 | fulfilment_failure | 42 | 4 (9.5%) |  |  |  |
| reddit | claude-sonnet-5-5 | nothing_went_wrong | 42 | 15 (35.7%) |  |  |  |
| reddit | claude-sonnet-5-5 | price | 42 | 5 (11.9%) |  |  |  |
| reddit | claude-sonnet-5-5 | other | 42 | 1 (2.4%) |  |  |  |
| reddit | claude-sonnet-5-5 | nothing_went_wrong (positive/neutral/mixed only) | 15 | 6 (40.0%) |  |  |  |
| trustpilot | claude-sonnet-5-5 | experience_failure | 14 | 14 (100.0%) |  |  |  |
| trustpilot | claude-sonnet-5-5 | fulfilment_failure | 14 | 1 (7.1%) |  |  |  |
| trustpilot | claude-sonnet-5-5 | nothing_went_wrong | 14 | 4 (28.6%) |  |  |  |
| trustpilot | claude-sonnet-5-5 | price | 14 | 1 (7.1%) |  |  |  |
| trustpilot | claude-sonnet-5-5 | other | 14 | 0 (0.0%) |  |  |  |
| trustpilot | claude-sonnet-5-5 | nothing_went_wrong (positive/neutral/mixed only) | 0 | - |  |  |  |
| ALL | mixed | experience_failure | 3749 | 1769 (47.2%) |  |  |  |
| ALL | mixed | fulfilment_failure | 3749 | 672 (17.9%) |  |  |  |
| ALL | mixed | nothing_went_wrong | 3749 | 270 (7.2%) |  |  |  |
| ALL | mixed | price | 3749 | 584 (15.6%) |  |  |  |
| ALL | mixed | other | 3749 | 176 (4.7%) |  |  |  |
| ALL | mixed | nothing_went_wrong (positive/neutral/mixed only) | 1089 | 38 (3.5%) |  |  |  |

## 4c. Bias handling (Milestone 6)

- **Play reweighting**: the labelled Play sample (n=2,500) is raked to the public star histogram (2,153,918 ratings, all-time) and to the monthly volume of the Play labelling pool. Effective n 823; weights 0.04–4.37. Raw and reweighted rates are both reported.
- **App Store**: no public histogram (only the average); raw only, flagged (owner decision).
- **Haiku calibration**: factors (Sonnet/Haiku) shown beside raw rates as notes; never applied to scores.
- **Source balance** (owner rule, M6b): reach = sqrt(n reason items)-weighted mean of per-source rates over play, appstore, youtube_brand, youtube_non_brand, reddit, trustpilot; pooled and simple average shown beside it. Breadth label cross_source (≥ 3 member items in each of ≥ 3 of 5 sources; owner rule M6c) or source_specific (half weight in evidence confidence). Scores within 5% are reported as statistical ties. Leave-one-source-out: robust = top 3 in ≥ 4 of 5 runs.
- **Query-design bias**: items collected by a search query that targets a theme's own topic are excluded from that theme's scored reach (reported with and without; themes whose rank depends on them are flagged).
- **Stance**: neutral = non-brand YouTube, Reddit, 4-5★; complaint = Trustpilot, 1-2★.
- **Small cells**: n < 10 suppressed; 95% Wilson intervals (Kish effective n for weighted rates).

| stars | sample n | sample share | public share | mean weight |
|---|---|---|---|---|
| 1★ | 1467 | 58.7% | 2.8% | 0.05 |
| 2★ | 137 | 5.5% | 0.4% | 0.07 |
| 3★ | 100 | 4.0% | 1.1% | 0.28 |
| 4★ | 128 | 5.1% | 9.3% | 1.83 |
| 5★ | 668 | 26.7% | 86.3% | 3.23 |

| month | sample n | pool n | target share | weighted share |
|---|---|---|---|---|
| 2025-12 | 209 | 391 | 8.1% | 8.1% |
| 2026-01 | 209 | 398 | 8.2% | 8.2% |
| 2026-02 | 209 | 399 | 8.3% | 8.3% |
| 2026-03 | 209 | 399 | 8.3% | 8.3% |
| 2026-04 | 208 | 410 | 8.5% | 8.5% |
| 2026-05 | 208 | 408 | 8.4% | 8.4% |
| 2026-06 | 208 | 407 | 8.4% | 8.4% |
| 2026-07 | 208 | 411 | 8.5% | 8.5% |
| 2026-08 | 208 | 408 | 8.4% | 8.4% |
| 2026-09 | 208 | 394 | 8.2% | 8.2% |
| 2026-10 | 208 | 402 | 8.3% | 8.3% |
| 2026-11 | 207 | 404 | 8.4% | 8.4% |
| 2026-12 | 1 | 1 | 0.0% | 0.0% |

Play driver groups, raw → reweighted: experience_failure 53.0% → 7.3% (n=2500); nothing_went_wrong 5.2% → 2.1% (n=2500); price 18.2% → 4.1% (n=2500); fulfilment_failure 21.8% → 6.2% (n=2500); out_of_scope 0.0% → 0.0% (n=2500); other 4.6% → 1.2% (n=2500)

Balanced vs pooled top-5: nothing_went_wrong ⚠ order differs; fulfilment_failure same; experience_failure ⚠ order differs; price same

## 5. Corrections log

82 corrections in total (the app's ‘How we know it's right’ page shows the same count).

- **2026-12-02 · pipeline_bug_pdf_extraction** (`engine/collectors/pdf_reports.py`)  
  AI/pipeline output: PDF text extraction dropped private-use font glyphs for brackets and dashes: "₹(144) Cr" read as "₹144 Cr" (a loss read as a positive figure), "9–10%" read as "910%".  
  Change: Glyph translation table added (PUA_MAP: ( ) ~ : + - –); unknown glyphs are now reported on import; both Q2 FY27 PDFs re-imported (52 chunks replaced); all 40 extracted company facts re-checked verbatim against the corrected text (40/40 verified).  
  Impact: Without the fix, losses (e.g. InstaHelp ₹(174) Cr, loss per order ₹(346)→₹(279)) and ranges (9–10%, 6–10x, ₹7,000–12,000 Cr) would have been misreported.
- **2026-12-02 · wrong_label_relevance** (`relevance-v1 -> relevance-v2`)  
  AI/pipeline output: relevance-v1 judged Reddit comments without their thread, so short replies were dropped as irrelevant (e.g. 'UC is a scam especially in my case').  
  Change: relevance-v2 sends the root thread title with every reply ('Thread title (this item is a reply in that thread): ...').  
  Impact: Reddit replies dropped as irrelevant: 4 of 46 (v1) -> 0 of 46 (v2). All 4 now kept.
- **2026-12-02 · wrong_label_speaker** (`relevance-v1 -> relevance-v2`)  
  AI/pipeline output: relevance-v1 labelled people advising from their own experience of getting home services done (e.g. 'ask your neighbours for their regular handymen') as speaker=other, which would exclude them from customer-voice analysis.  
  Change: relevance-v2 defines speaker=customer to include anyone describing or advising from their own experience of getting home services done, and anyone doing the task themselves (DIY).  
  Impact: Reddit+Trustpilot (75 rows): speaker=other 9 -> 7; other->customer 6, customer->other 3. All 275 re-checked items: customer 189 -> 204, other 75 -> 62; other->customer 23, customer->other 8 (some customer->other flips look like regressions: see the v2 review).
- **2026-12-02 · wrong_label_speaker** (`relevance-v2 -> relevance-v3`)  
  AI/pipeline output: relevance-v2 over-corrected speaker: 8 items moved customer -> other, mostly wrong: prospective users asking about a service ('is it trustable? women safety?', 'do they clean the outdoor unit?'), app-store reviewers (Hindi Play review of the app; Native warranty praise) and product owners/provider critics.  
  Change: relevance-v3: explicit ordered speaker rules (uc_official; service_professional incl. job seekers; customer = current OR prospective users asking/reviewing/comparing, all app-store reviewers unless they say they are a professional/partner/job seeker, advice from own experience, DIY; other); is_diy only when doing the job instead of hiring anyone.  
  Impact: 275 items v2 -> v3: customer 204 -> 218, other 62 -> 41, service_professional 9 -> 14, uc_official 0 -> 2. 7 of the 8 v2 customer->other regressions fixed (still wrong: 'This level is good tooo.. wo technician hi set krte hai'). v3 introduced 4 new clear errors (DIY commenter -> other; 2 DIY how-to comments dropped as irrelevant; 'It was an amazing experience with UrbanClap... costed me Rs.2100' -> other), above the owner's limit of 2: full run held for review.
- **2026-12-02 · wrong_label_relevance_speaker** (`relevance-v3 (new errors)`)  
  AI/pipeline output: relevance-v3 introduced 4 new errors vs v2 on the 275-item pilot: (1) a DIY commenter ('...khud se bhi kiya ja sakta hai') labelled speaker=other although is_diy=true; (2) a DIY how-to question ('how to get the bottom bracket off, how to remove the cover...') dropped as irrelevant because it also criticised the video; (3) a DIY wall-cleaning comment ('I have flat/matte paint...') dropped as irrelevant; (4) a first-person customer account ('It was an amazing experience with UrbanClap... costed me Rs.2100') labelled other. Also: a booking ('We booked toilet cleaning') flagged is_diy.  
  Change: relevance-v4 prompt: how-to-video comments asking a step or describing own attempt = DIY + relevant; first-person service accounts = customer; app reviewers who clearly write as workers = service_professional. Code rules: is_diy forces speaker=customer; is_diy cleared when text mentions a booking.  
  Impact: v3 exceeded the owner's limit of 2 new errors (4), so the full run was held and v4 was built.
- **2026-12-02 · prompt_freeze** (`relevance-v4 (frozen)`)  
  AI/pipeline output: relevance-v4 on the same 275 items vs v3: kept 242 -> 245; customer 218 -> 230; other 41 -> 30; service_professional 14 -> 13; uc_official 2; is_diy 12 -> 16. Fixed all 4 v3 errors, the v3 booking-as-DIY error, the 2 worker-written Play reviews (-> service_professional) and the last v2 regression. New clear errors: 2 ('Love the detail, hard work... Well done sir!' kept; 'where do you get the time for this' kept as DIY). Borderline: 3 (blanket-laundry how-to kept as DIY; 'step by step sikha do' on an earn-money video -> customer; a partner-churn IPO prediction dropped).  
  Change: Frozen as the final relevance prompt (owner stopping rule: <= 2 new errors; v4 also has fewer total wrong labels than v3).  
  Impact: Full run of the remaining substantive items with relevance-v4.
- **2026-12-03 · wrong_label_relevance** (`be08650516686cbf8af260d61685c8b5`)  
  AI/pipeline output: relevance-v4 dropped a YouTube comment as 'engagement-bait promotional' although it describes a UC deep-cleaning job ('Urban Company's [PRO_NAME] & team left us IMPRESSED... make our home Diwali-ready').  
  Change: Re-admitted (drop_reason cleared). Spot-check #15 ('good job Ms [NAME] Nice Job') stays dropped.  
  Impact: 1 item returns to the customer pool.
- **2026-12-03 · pipeline_bug_timestamps** (`runs, llm_cache`)  
  AI/pipeline output: RunLogger and the LLM cache wrote timezone-aware UTC times; DuckDB stored them converted to the session time zone (Asia/Calcutta, +5:30), unlike the rest of the database (naive UTC).  
  Change: Writers now store naive UTC; existing rows shifted by -5:30 (20 runs rows and all llm_cache rows).  
  Impact: Run timestamps and the guard cutoff are now on the same UTC basis.
- **2026-12-03 · ambiguous_entity** (`d60c95e81e334fe82fc6aeece69f48e4`)  
  AI/pipeline output: Both Haiku 5.5 and Sonnet 5.5 labelled 'i took service from Urban pest control' (r/hyderabad) as a UC pest-control booking.  
  Change: Flagged as possibly a different company ('Urban Pest Control'); the labeller cannot resolve entity identity from the text.  
  Impact: Documented labeller failure only. The item is in the Milestone 4 review set (excluded_from_golden), so it is NOT a golden-set candidate; treat it as uncertain UC evidence.
- **2026-12-03 · pipeline_bug_language_clusters** (`themes-v1 A00, C02`)  
  AI/pipeline output: Clustering on evidence quotes grouped items by LANGUAGE: A00 (275 items) was 205/275 romanized Hinglish with unrelated reasons ('Online accha Fome milta hai', 'koi Aya hi nahi', '8000 rs chori kiye') yet was named 'Repeated pro rescheduling...'; C02 was 30/37 Hinglish. C00 mixed 'no single-bathroom option' complaints with DIY cleaning tips.  
  Change: themes-v2 re-clusters all three passes on each item's English labelling rationale (same seeds and parameters); verbatim quotes are still used for naming, display and citations.  
  Impact: themes-v1 superseded by themes-v2; before/after comparison reported.
- **2026-12-03 · theme_accept** (`A02`)  
  AI/pipeline output: proposed theme 'Bookings cancelled or rescheduled at last minute without notice'  
  Change: accepted  
  Impact: theme status updated
- **2026-12-03 · theme_merge** (`B06`)  
  AI/pipeline output: proposed theme 'Pro cancellations and intrusive service policies'  
  Change: merged into A02  
  Impact: theme status updated
- **2026-12-03 · theme_accept** (`A15`)  
  AI/pipeline output: proposed theme 'Perceived as a scam or cheating company'  
  Change: accepted  
  Impact: theme status updated
- **2026-12-03 · theme_merge** (`B00`)  
  AI/pipeline output: proposed theme 'Generic distrust: calling UC fraud, warning others off'  
  Change: merged into A15  
  Impact: theme status updated
- **2026-12-03 · theme_merge** (`B03`)  
  AI/pipeline output: proposed theme 'Customers call UC a scam or fraud'  
  Change: merged into A15  
  Impact: theme status updated
- **2026-12-03 · theme_accept** (`A23`)  
  AI/pipeline output: proposed theme 'Charged upfront or extra without service delivered'  
  Change: accepted  
  Impact: theme status updated
- **2026-12-03 · theme_merge** (`B04`)  
  AI/pipeline output: proposed theme 'Paid money but promised service or benefit not delivered'  
  Change: merged into A23  
  Impact: theme status updated
- **2026-12-03 · theme_accept** (`B07`)  
  AI/pipeline output: proposed theme 'False billing, extra charges and partner-side grievances'  
  Change: accepted  
  Impact: theme status updated
- **2026-12-03 · theme_reject** (`B02`)  
  AI/pipeline output: proposed theme 'Vague general condemnation and undisclosed terms'  
  Change: rejected  
  Impact: theme status updated
- **2026-12-03 · theme_reject** (`A21`)  
  AI/pipeline output: proposed theme 'Unspecified poor service with no concrete reason'  
  Change: rejected  
  Impact: theme status updated
- **2026-12-03 · pipeline_bug_catch_all_cluster** (`themes-v2 v2:A00`)  
  AI/pipeline output: themes-v2 Pass A produced a 977-item catch-all (37% of the pass) named 'Last-minute cancellations...' although only 17% of its quotes mentioned a cancellation; members mixed punctuality 40%, app friction 31%, chatbot support 28%, refunds 24%, price 24%. Keywords were polluted by rationale boilerplate.  
  Change: themes-v3: rationale boilerplate ('The reviewer says...') and code names stripped before embedding; keyword stop-list added; themes > 25% of their pass leaf-split once. All passes re-run and re-named; theme set frozen (no further re-clustering).  
  Impact: Largest v3 themes: A 13%, B 24.9%, C 24.6% of their pass; no leaf-split was needed after stripping.
- **2026-12-03 · codebook_change** (`codebook-v2`)  
  AI/pipeline output: paid_but_not_delivered was proposed as experience_failure; Pass B themes v2:B01 and v2:B02 proposed new codes.  
  Change: paid_but_not_delivered -> fulfilment_failure; accepted product_purchase_dissatisfaction (experience_failure, UC Native as a product) and instahelp_promise_unmet (fulfilment_failure); distrust_or_scam_perception confirmed experience_failure.  
  Impact: codebook-v2 now has 6 new codes (labels still label-v1).
- **2026-12-03 · theme_rename** (`v3:C00`)  
  AI/pipeline output: proposed theme 'DIY AC cleaning instead of booking'  
  Change: renamed to 'DIY AC cleaning instead of booking' (accepted)  
  Impact: theme status updated
- **2026-12-03 · theme_reject** (`v3:A07`)  
  AI/pipeline output: proposed theme 'Self-cleaning AC and appliances via DIY videos'  
  Change: rejected  
  Impact: theme status updated
- **2026-12-03 · theme_rename** (`v3:C01`)  
  AI/pipeline output: proposed theme 'Doubted UC diagnosis → switched to local technician'  
  Change: renamed to 'Doubted UC diagnosis → switched to local technician' (accepted)  
  Impact: theme status updated
- **2026-12-03 · theme_rename** (`v3:C02`)  
  AI/pipeline output: proposed theme 'Rigid service scope; maid or local covers the gap'  
  Change: renamed to 'Rigid service scope; maid or local covers the gap' (accepted)  
  Impact: theme status updated
- **2026-12-03 · theme_merge** (`v3:C05`)  
  AI/pipeline output: proposed theme 'Bathroom cleaning scope too rigid; maid covers it'  
  Change: merged into v3:C02  
  Impact: theme status updated
- **2026-12-03 · theme_rename** (`v3:C03`)  
  AI/pipeline output: proposed theme 'Off-app: known providers, or pros asking for direct booking'  
  Change: renamed to 'Off-app: known providers, or pros asking for direct booking' (accepted)  
  Impact: theme status updated
- **2026-12-03 · theme_accept** (`v3:C04`)  
  AI/pipeline output: proposed theme 'Prefer cheaper local vendors over UC'  
  Change: accepted  
  Impact: theme status updated
- **2026-12-03 · theme_rename** (`v3:C06`)  
  AI/pipeline output: proposed theme 'Can't choose the professional or the scope'  
  Change: renamed to 'Can't choose the professional or the scope' (accepted)  
  Impact: theme status updated
- **2026-12-03 · theme_rename** (`v3:C07`)  
  AI/pipeline output: proposed theme 'Minimum fees make small jobs not worth booking'  
  Change: renamed to 'Minimum fees make small jobs not worth booking' (accepted)  
  Impact: theme status updated
- **2026-12-03 · clustering_error** (`1646123ba4f5e48d633451045cd49ae6`)  
  AI/pipeline output: Clustered into v3:C00 (DIY AC cleaning) because its rationale mentions cleaning.  
  Change: Moved to v3:C03 (off-app / direct booking) and tagged as H3 evidence (same pro off-app).  
  Impact: Known clustering error; C00 -1, C03 +1, H3 +1 evidence item.
- **2026-12-03 · theme_rename** (`v3:A09`)  
  AI/pipeline output: proposed theme 'Cannot reach a human; stuck in AI bot loops'  
  Change: renamed to 'Can't reach a human: bot loops, no helpline' (accepted)  
  Impact: theme status updated
- **2026-12-03 · theme_merge** (`v3:A12`)  
  AI/pipeline output: proposed theme 'Cannot reach UC support or a human'  
  Change: merged into v3:A09  
  Impact: theme status updated
- **2026-12-03 · theme_merge** (`v3:A18`)  
  AI/pipeline output: proposed theme 'Cannot reach a human; AI chatbot support loops'  
  Change: merged into v3:A09  
  Impact: theme status updated
- **2026-12-03 · theme_code** (`v3:A09`)  
  AI/pipeline output: theme 'Can't reach a human: bot loops, no helpline' driver_group=experience_failure code=None  
  Change: assigned code=support_unreachable_or_chat_loop driver_group=experience_failure  
  Impact: theme mapped to codebook
- **2026-12-03 · theme_rename** (`v3:A00`)  
  AI/pipeline output: proposed theme 'Last-minute cancellations or no-shows without notice'  
  Change: renamed to 'Last-minute cancellations and no-shows' (accepted)  
  Impact: theme status updated
- **2026-12-03 · theme_merge** (`v3:A06`)  
  AI/pipeline output: proposed theme 'Last-minute cancellations by UC without notice'  
  Change: merged into v3:A00  
  Impact: theme status updated
- **2026-12-03 · theme_merge** (`v3:A13`)  
  AI/pipeline output: proposed theme 'Maid or partner late, no-show, or booking cancelled last minute'  
  Change: merged into v3:A00  
  Impact: theme status updated
- **2026-12-03 · theme_code** (`v3:A00`)  
  AI/pipeline output: theme 'Last-minute cancellations and no-shows' driver_group=fulfilment_failure code=None  
  Change: assigned code=last_minute_cancel_or_reschedule_without_notice driver_group=fulfilment_failure  
  Impact: theme mapped to codebook
- **2026-12-03 · theme_rename** (`v3:A10`)  
  AI/pipeline output: proposed theme 'UC seen as a scam or fraud company'  
  Change: renamed to 'Distrust: UC seen as a scam or fraud' (accepted)  
  Impact: theme status updated
- **2026-12-03 · theme_merge** (`v3:B00`)  
  AI/pipeline output: proposed theme 'Public reviews venting distrust and lack of support'  
  Change: merged into v3:A10  
  Impact: theme status updated
- **2026-12-03 · theme_merge** (`v3:B03`)  
  AI/pipeline output: proposed theme 'Generic fraud and scam accusations against UC'  
  Change: merged into v3:A10  
  Impact: theme status updated
- **2026-12-03 · theme_merge** (`v3:B06`)  
  AI/pipeline output: proposed theme 'UC seen as profit-first, exploiting customers and partners'  
  Change: merged into v3:A10  
  Impact: theme status updated
- **2026-12-03 · theme_code** (`v3:A10`)  
  AI/pipeline output: theme 'Distrust: UC seen as a scam or fraud' driver_group=experience_failure code=None  
  Change: assigned code=distrust_or_scam_perception driver_group=experience_failure  
  Impact: theme mapped to codebook
- **2026-12-03 · theme_rename** (`v3:A01`)  
  AI/pipeline output: proposed theme 'Native water purifier after-sales and support failure'  
  Change: renamed to 'Native product dissatisfaction (water purifier)' (accepted)  
  Impact: theme status updated
- **2026-12-03 · theme_merge** (`v3:B02`)  
  AI/pipeline output: proposed theme 'Native water purifier performance and delivery complaints'  
  Change: merged into v3:A01  
  Impact: theme status updated
- **2026-12-03 · theme_code** (`v3:A01`)  
  AI/pipeline output: theme 'Native product dissatisfaction (water purifier)' driver_group=experience_failure code=None  
  Change: assigned code=product_purchase_dissatisfaction driver_group=experience_failure  
  Impact: theme mapped to codebook
- **2026-12-03 · theme_reject** (`v3:A11`)  
  AI/pipeline output: proposed theme 'Mixed service failures across pros, price and support'  
  Change: rejected  
  Impact: theme status updated
- **2026-12-03 · theme_reject** (`v3:A17`)  
  AI/pipeline output: proposed theme 'Late, rude or cancelled pros and poor support'  
  Change: rejected  
  Impact: theme status updated
- **2026-12-03 · theme_accept** (`v3:B01`)  
  AI/pipeline output: proposed theme 'Booked scope differs from what was delivered'  
  Change: accepted  
  Impact: theme status updated
- **2026-12-03 · theme_code** (`v3:B01`)  
  AI/pipeline output: theme 'Booked scope differs from what was delivered' driver_group=fulfilment_failure code=None  
  Change: assigned code=service_scope_misrepresented driver_group=fulfilment_failure  
  Impact: theme mapped to codebook
- **2026-12-03 · theme_accept** (`v3:B04`)  
  AI/pipeline output: proposed theme 'Unfair payment and cancellation terms, for customers and pros'  
  Change: accepted  
  Impact: theme status updated
- **2026-12-03 · theme_code** (`v3:B04`)  
  AI/pipeline output: theme 'Unfair payment and cancellation terms, for customers and pros' driver_group=new code=None  
  Change: assigned code=unfair_payment_or_cancellation_terms driver_group=price  
  Impact: theme mapped to codebook
- **2026-12-03 · theme_rename** (`v3:B07`)  
  AI/pipeline output: proposed theme 'Undisclosed platform rules and misleading promotions'  
  Change: renamed to 'Opaque terms or charges' (accepted)  
  Impact: theme status updated
- **2026-12-03 · theme_merge** (`v3:B08`)  
  AI/pipeline output: proposed theme 'Unclear exclusions, parts markup, middleman distrust'  
  Change: merged into v3:B07  
  Impact: theme status updated
- **2026-12-03 · theme_code** (`v3:B07`)  
  AI/pipeline output: theme 'Opaque terms or charges' driver_group=new code=None  
  Change: assigned code=opaque_terms_or_charges driver_group=price  
  Impact: theme mapped to codebook
- **2026-12-03 · theme_accept** (`v3:B05`)  
  AI/pipeline output: proposed theme 'Deterred by viral video; privacy and staff concerns'  
  Change: accepted  
  Impact: theme status updated
- **2026-12-03 · theme_code** (`v3:B05`)  
  AI/pipeline output: theme 'Deterred by viral video; privacy and staff concerns' driver_group=new code=None  
  Change: assigned code=deterred_by_public_video_or_reputation driver_group=out_of_scope  
  Impact: theme mapped to codebook
- **2026-12-04 · theme_accept** (`v3:A02`)  
  AI/pipeline output: proposed theme 'App and booking flow friction blocks rebooking'  
  Change: accepted  
  Impact: theme status updated
- **2026-12-04 · theme_accept** (`v3:A03`)  
  AI/pipeline output: proposed theme 'AC repair failed to hold after the visit'  
  Change: accepted  
  Impact: theme status updated
- **2026-12-04 · theme_accept** (`v3:A04`)  
  AI/pipeline output: proposed theme 'Cleaning done poorly, skipped, or billed without delivery'  
  Change: accepted  
  Impact: theme status updated
- **2026-12-04 · theme_accept** (`v3:A05`)  
  AI/pipeline output: proposed theme 'Prices and hidden charges feel high versus local providers'  
  Change: accepted  
  Impact: theme status updated
- **2026-12-04 · theme_accept** (`v3:A08`)  
  AI/pipeline output: proposed theme 'Poor service quality and unresponsive customer care'  
  Change: accepted  
  Impact: theme status updated
- **2026-12-04 · theme_accept** (`v3:A14`)  
  AI/pipeline output: proposed theme 'Painting and carpentry work poor or left incomplete'  
  Change: accepted  
  Impact: theme status updated
- **2026-12-04 · theme_accept** (`v3:A15`)  
  AI/pipeline output: proposed theme 'Service not offered in my city or area'  
  Change: accepted  
  Impact: theme status updated
- **2026-12-04 · theme_accept** (`v3:A16`)  
  AI/pipeline output: proposed theme 'Appliance repair with used parts and refused refunds'  
  Change: accepted  
  Impact: theme status updated
- **2026-12-04 · theme_accept** (`v3:A19`)  
  AI/pipeline output: proposed theme 'Maid bad work, theft and conduct failures'  
  Change: accepted  
  Impact: theme status updated
- **2026-12-04 · theme_accept** (`v3:A20`)  
  AI/pipeline output: proposed theme 'Unfixed repairs with hidden or inflated charges'  
  Change: accepted  
  Impact: theme status updated
- **2026-12-04 · theme_accept** (`v3:A21`)  
  AI/pipeline output: proposed theme 'Professionals pressure customers for 5-star ratings'  
  Change: accepted  
  Impact: theme status updated
- **2026-12-04 · process** (`289fa63`)  
  AI/pipeline output: Milestone 5 review commit 289fa63 was made while 2 tests failed: the shell chain checked the exit code of `tail`, not of pytest.  
  Change: Pinned tests fixed in 725de7e; commits are now gated on pytest's own exit code (0).  
  Impact: No data or results affected; process fix for every later milestone.
- **2026-12-04 · codebook** (`unfair_payment_or_cancellation_terms`)  
  AI/pipeline output: constraint_flag=true proposed (fees/terms are pricing); lever 'partial only: state fees upfront and waive them when UC cancels'.  
  Change: Owner confirmed constraint_flag=true. opaque_terms_or_charges stays unflagged (disclosure).  
  Impact: Theme v3:B04 is scored 0 and listed with the price/constraint themes.
- **2026-12-04 · theme_code** (`v3:C01`)  
  AI/pipeline output: theme 'Doubted UC diagnosis → switched to local technician' driver_group=experience_failure code=None  
  Change: assigned code=distrust_or_scam_perception driver_group=experience_failure  
  Impact: theme mapped to codebook
- **2026-12-04 · theme_code** (`v3:C01`)  
  AI/pipeline output: C01 'Doubted UC diagnosis -> switched to local technician' was mapped by rule to its closest experience code quality_issue (constraint-flagged), so it scored 0.  
  Change: Re-mapped to distrust_or_scam_perception (not flagged) with a theme-specific lever: transparent diagnosis: show the fault with photos/explanation before quoting; easy second-opinion option  
  Impact: C01 enters the experience_failure ranking. A21 stays flagged.
- **2026-12-04 · bias** (`query_design_bias`)  
  AI/pipeline output: M6 ranking counted every YouTube/Reddit item, including items collected by our own topic-specific search queries (e.g. 144 of A01's YouTube members came from 'urban company water purifier native review'; 66 of C00's from AC/cleaning queries).  
  Change: Reach used in the score now excludes items whose query directly targets the theme's topic (query keywords vs theme label + member categories); reach with and without is reported and themes whose rank depends on query-targeted items are flagged query_driven.  
  Impact: C00 and A01 lost their #1 positions' basis; see re-ranked results.
- **2026-12-04 · method** (`reach_combining_rule`)  
  AI/pipeline output: M6 source-balanced reach = simple mean of per-source rates (sources with n >= 30), which let a theme strong in one source dominate (C00 62% in non-brand YouTube).  
  Change: Reach = sqrt(n reason items)-weighted mean over Play, App Store, YouTube brand, YouTube non-brand, Reddit (+ Trustpilot when n >= 10); breadth label cross_source (>= 2% reach in >= 3 of 5 sources) or source_specific (0.5 weight in evidence confidence); leave-one-source-out robustness (top 3 in >= 4 of 5 runs).  
  Impact: Rankings recomputed; pooled and simple average still shown beside.
- **2026-12-04 · method** (`breadth_rule`)  
  AI/pipeline output: M6b breadth: cross_source = reach >= 2% in >= 3 of 5 sources. With Reddit n=31 a single item is 3.2%, while Play needs 50+ items to reach 2%, so the rule favoured small sources.  
  Change: cross_source = >= 3 member items in each of >= 3 of the 5 sources; dominant source = the source with the most member items. Adjacent scores within 5% are reported as statistical ties (A10 vs A09).  
  Impact: Breadth labels and rankings recomputed; 26 themes changed (see M6c diff).
- **2026-12-04 · process** (`discovery_quote_check`)  
  AI/pipeline output: The first quote check flagged 2 sentences in Q6/Q8 that quoted label or theme names ("nothing went wrong", "can't reach a human"), not customers, and rebuilt answers sentence by sentence (broken bullets).  
  Change: Quoted phrases in sentences without citations may match the evidence given to the model (tables, theme labels, codes); failing sentences are cut from the original text so formatting is kept. The two false hallucination entries were removed.  
  Impact: Q6 and Q8 answers restored; report re-run from cache at no cost.
- **2026-12-08 · privacy** (`pii.redact_names / golden f566b6e5`)  
  AI/pipeline output: Golden item 20 (f566b6e5) still showed three personal names (now redacted). The relevance model had detected the names, but returned them capitalised; redact_names matched case-sensitively (as returned + capitalised form only), so lower-case names in the text survived. Short reviews never go to the model, so names there were only caught by regex patterns.  
  Change: redact_names now also matches lower- and upper-case forms (except names that are everyday words, e.g. [names]). New corpus-wide pass (python -m engine.preprocess --rescan-names): every professional/customer name detected anywhere is redacted case-insensitively in all customer text (stoplist: everyday words the model mistook for names (e.g. family words, common first names used as words), and bare surnames; company reports excluded). Applied to items.text_clean and to stored label quotes/rationales: 71 items changed (Play 44, YouTube 22, App Store 5) and 17 label rows. Tests added.  
  Impact: No numbers change (labels, themes, scores untouched; only names replaced by [NAME]/[PRO_NAME]). text_raw still holds originals and is never read by the app; it must be dropped before deployment (Milestone 9).
- **2026-12-08 · method** (`validation.agreement multi-select`)  
  AI/pipeline output: Agreement treated the AI's ['none'] and the owner's empty selection [] as different answers in multi-select fields, counting 3 false disagreements (all in alternatives_mentioned).  
  Change: ['none'] and [] are now identical (norm_multi drops 'none') before exact agreement, Jaccard and precision/recall, in both the golden-set agreement and self-consistency comparison. alternatives_mentioned exact agreement 65% -> 80%, mean Jaccard 0.65 -> 0.80; disagreements 52 -> 49. Other fields unchanged.  
  Impact: Golden-set accuracy only (a note, not in scores). Stored self-consistency figures were computed with the strict rule and cannot be recomputed without new LLM calls (per-item runs not stored); they may slightly understate stability for multi-select fields.
- **2026-12-08 · method** (`v3:C06 / v3:A09 levers`)  
  AI/pipeline output: C06 'Can't choose the professional or the scope' reused C02's action ('let customers describe add-on tasks before booking'); A09's action read 'guaranteed escalation to a human after N bot turns'.  
  Change: C06 lever override: 'let customers request their previous professional, or see who is available, when booking'. Codebook lever for support_unreachable_or_chat_loop: 'a clear talk-to-a-person button after two unhelpful chatbot replies, plus a promised callback time'.  
  Impact: Wording only; scores unchanged.
- **2026-12-08 · bias** (`youtube creator replies`)  
  AI/pipeline output: 972 YouTube comments were written by the video's own channel; 102 had been classified as customer voice and 96 were in the analysis (73 brand videos, 23 non-brand).  
  Change: Detected by hashing each video's channel ID with the same salted author hash and comparing; matching items marked drop_reason='creator_reply' (python -m engine.audit --apply) and excluded from every customer count; statistics and rankings re-run without LLM calls.  
  Impact: Theme shares and rankings recomputed; changes reported in the UI-polish summary. Stored long Q&A answers predate the exclusion and are marked as such.

## 6. Golden set & agreement

20 items labelled blind by the owner (truth) vs the counted AI label (claude-haiku-5-5 15, claude-sonnet-5-5 5). With n = 20, kappa and per-label figures are indicative only. Golden-set accuracy is reported as a note; it does not enter the opportunity scores (owner decision).

| field | type | agreement | Cohen's κ | mean Jaccard |
|---|---|---|---|---|
| is_uc_customer_experience | bool | 85% | 0.63 | |
| service_category | single | 90% | 0.89 | |
| experience_valence | single | 70% | 0.61 | |
| repeat_signal | single | 60% | 0.40 | |
| is_redo_or_warranty_or_followup | bool | 90% | -0.05 | |
| need_mode | single | 65% | 0.44 | |
| non_repeat_drivers | multi-label | 45% exact | | 0.51 |
| repeat_drivers | multi-label | 70% exact | | 0.78 |
| alternatives_mentioned | multi-label | 80% exact | | 0.80 |

**Why the redo/warranty flag has 90% agreement but κ ≈ 0 (κ = -0.05):** almost no items are redos. The person marked 1 of 20 items as a redo, warranty or follow-up visit and the AI marked 1, agreeing on 0. With a base rate this low, two labellers who both answer 'no' almost every time agree 90.5% of the time by chance alone, so the 90% shows no skill beyond chance. Kappa is unstable at this base rate: one item changing its answer can swing it between about 0 and 1. Read this field from the two disagreements (section 6c: the definition is too wide), not from κ.

**Confusion matrix: experience_valence** (rows = owner, columns = AI)

| owner \ AI | mixed | negative | neutral | not_applicable | positive |
|---|---|---|---|---|---|
| mixed | 2 | 0 | 0 | 1 | 1 |
| negative | 2 | 4 | 0 | 0 | 0 |
| neutral | 0 | 1 | 1 | 0 | 0 |
| not_applicable | 0 | 0 | 0 | 3 | 0 |
| positive | 1 | 0 | 0 | 0 | 4 |

**Confusion matrix: repeat_signal** (rows = owner, columns = AI)

| owner \ AI | did_not_repeat | one_time_need | repeated | switched_to_alternative | unknown | will_not_repeat | will_repeat |
|---|---|---|---|---|---|---|---|
| unknown | 0 | 0 | 0 | 1 | 8 | 1 | 0 |
| will_not_repeat | 1 | 0 | 0 | 0 | 1 | 3 | 0 |
| will_repeat | 0 | 1 | 1 | 0 | 2 | 0 | 1 |

**Per-label precision / recall (non_repeat_drivers; labels with support or AI use):**

| code | owner count | AI count | precision | recall |
|---|---|---|---|---|
| support_unreachable_or_chat_loop | 3 | 1 | 1.00 | 0.33 |
| price_perceived_high | 2 | 2 | 0.50 | 0.50 |
| category_narrowing | 1 | 1 | 0.00 | 0.00 |
| diy | 1 | 0 | - | 0.00 |
| post_service_failure_or_after_sales | 1 | 0 | - | 0.00 |
| pro_behaviour_or_punctuality | 1 | 2 | 0.00 | 0.00 |
| quality_issue | 1 | 2 | 0.00 | 0.00 |
| slot_or_availability_issue | 1 | 1 | 1.00 | 1.00 |
| support_or_refund_pain | 1 | 2 | 0.50 | 1.00 |
| app_or_booking_friction | 0 | 1 | 0.00 | - |
| failed_cross_category_trial | 0 | 1 | 0.00 | - |
| festive_or_peak_unavailability | 0 | 1 | 0.00 | - |
| other_emergent | 0 | 1 | 0.00 | - |
| rigid_scope_vs_flexible_local | 0 | 1 | 0.00 | - |
| went_to_local_provider | 0 | 2 | 0.00 | - |

**Every disagreement (49):**

- `ac43961a` (play, claude-haiku-5-5) **is_uc_customer_experience**: AI `True` vs owner `False`. Why the AI failed: Unclear. They didn't complete a booking, but they did use the UC app and tried to reach support. That counts as an experience with UC, so the AI's "True" is fair.  
  > certain options in required services are not available to book ..and the agents are not available to talk and clear the doubts ..so I had to employ outside urban company to deep clean my commercial sh
- `a3c61f53` (youtube, claude-haiku-5-5) **is_uc_customer_experience**: AI `False` vs owner `True`. Why the AI failed: AI right. The commenter is scolding the creator and shares no experience of their own. I labelled from the video title, not the comment.  
  > Kisi kw bare me esa mat bolo sab karva ti bhi ho or galat bho bolti ho
- `704ef1d7` (reddit, claude-sonnet-5-5) **is_uc_customer_experience**: AI `False` vs owner `True`. Why the AI failed: Ambiguous: the comparison implies familiarity with UC, but no UC experience is described (the experience described is with Snabbit). AI stricter.  
  > Urban company is miles ahead. snaabbit has zero verification for their employees. Most snaabbit employees are thieves. You get no support from customer service
- `810aa0ca` (reddit, claude-sonnet-5-5) **service_category**: AI `carpentry` vs owner `unknown`. Why the AI failed: Missed selecting the caegory  
  > That's what they're known for. Massages. The other services leave a lot to be desired. My singular non-massage order was for a carpenter who turned out to be useless.
- `704ef1d7` (reddit, claude-sonnet-5-5) **service_category**: AI `regular_cleaning` vs owner `unknown`. Why the AI failed: Context gap: the AI saw the thread title ("…for house cleaning"); the labelling page didn't show it to me. Given the thread, regular_cleaning is right.  
  > Urban company is miles ahead. snaabbit has zero verification for their employees. Most snaabbit employees are thieves. You get no support from customer service
- `3e39691b` (appstore, claude-haiku-5-5) **experience_valence**: AI `positive` vs owner `mixed`. Why the AI failed: AI right: strongly positive ("changed my life", "very professional"); the eyebrow point is a feature request, not a negative experience.  
  > Urban Clap has literally changed my life. It has almost every service we would need! The employees are very professional too. Just one quick query, my husband does his eyebrows and service for men’s e
- `ac43961a` (play, claude-haiku-5-5) **experience_valence**: AI `mixed` vs owner `negative`. Why the AI failed: Unclear. The text is all complaints, but they gave 4 stars, so "mixed" also makes sense.  
  > certain options in required services are not available to book ..and the agents are not available to talk and clear the doubts ..so I had to employ outside urban company to deep clean my commercial sh
- `d5be0ea5` (play, claude-haiku-5-5) **experience_valence**: AI `negative` vs owner `neutral`. Why the AI failed: i selected neutral instead of negative by mistake  
  > Alert 🚨 don't download this app is totali froud ye log paise lelete hai our buking kensal karte hai
- `3e329089` (appstore, claude-haiku-5-5) **experience_valence**: AI `mixed` vs owner `negative`. Why the AI failed: Ambiguous: praises the cleaning ("services are good") but condemns the Eid cancellation; AI's "mixed" is more precise, mine reflects the overall tone.  
  > I am an old customer of urban been using it for almost a year and a half..the cleaning services are good but lately what they did on eid holidays was truly unprofessional and unacceptable.. i had a 12
- `a3c61f53` (youtube, claude-haiku-5-5) **experience_valence**: AI `not_applicable` vs owner `mixed`. Why the AI failed: AI right. The crying was the creator's, mentioned in the video title. The commenter describes no experience, so "not applicable" fits.  
  > Kisi kw bare me esa mat bolo sab karva ti bhi ho or galat bho bolti ho
- `704ef1d7` (reddit, claude-sonnet-5-5) **experience_valence**: AI `mixed` vs owner `positive`. Why the AI failed: Ambiguous: positive about UC, negative about Snabbit; "mixed" fits the whole comment, "positive" fits UC.  
  > Urban company is miles ahead. snaabbit has zero verification for their employees. Most snaabbit employees are thieves. You get no support from customer service
- `0893eb3a` (appstore, claude-haiku-5-5) **repeat_signal**: AI `one_time_need` vs owner `will_repeat`. Why the AI failed: I assumed he'll repeat (another category); the text doesn't say it, so this is an inference. 'unknown' may be most accurate; the AI's 'one_time_need' is also an inference  
  > My laptop was not broken from 3 years I did not had time to fix it but today UC people came home and fixed it 🥹
- `2aca374d` (play, claude-haiku-5-5) **repeat_signal**: AI `unknown` vs owner `will_repeat`. Why the AI failed: Ambiguous/I over-inferred: "highly recommended" is a recommendation, not a stated rebooking. AI's "unknown" is stricter  
  > Excellent washing machine service! The technician arrived on time, quickly identified the issue, and repaired the machine professionally. The service was fast, reasonably priced, and the machine is wo
- `1f01fb47` (play, claude-haiku-5-5) **repeat_signal**: AI `unknown` vs owner `will_not_repeat`. Why the AI failed: No explicit statement about rebooking; my label is inferred from anger. AI's "unknown" is more faithful (I over-inferred)  
  > current time 12days complete still do not responding service service are pause last 12 day's i am suffering for drinking water wrost urban service 👎🤮
- `ac43961a` (play, claude-haiku-5-5) **repeat_signal**: AI `switched_to_alternative` vs owner `unknown`. Why the AI failed: AI is right. They say they hired someone outside UC for the job, so they switched.  
  > certain options in required services are not available to book ..and the agents are not available to talk and clear the doubts ..so I had to employ outside urban company to deep clean my commercial sh
- `bc900359` (play, claude-haiku-5-5) **repeat_signal**: AI `will_not_repeat` vs owner `unknown`. Why the AI failed: I'm right here. They complain about price but never say they won't book again. The AI guessed.  
  > It's too expensive. For very minor services, UC is charging an unreasonable amount. E. g, why there's a different charge for replacing a 6A electrical switch vs 16A electrical switch? But they charge 
- `f566b6e5` (youtube, claude-haiku-5-5) **repeat_signal**: AI `repeated` vs owner `will_repeat`. Why the AI failed: AI is right. They say they already booked her again ("maine usko repeat kiya"), so "repeated" (past) fits better than "will repeat".  
  > Ek insta help achi kaam karti thi to mein usko repeat kiya [PRO_NAME] [PRO_NAME] [PRO_NAME] usko brainwashed karke usko bhi slow kaam karwaya
- `3e329089` (appstore, claude-haiku-5-5) **repeat_signal**: AI `did_not_repeat` vs owner `will_not_repeat`. Why the AI failed: Both correct: she already cancelled remaining bookings (did_not_repeat) and implies she won't return (will_not_repeat). Codebook overlap, not an AI error.  
  > I am an old customer of urban been using it for almost a year and a half..the cleaning services are good but lately what they did on eid holidays was truly unprofessional and unacceptable.. i had a 12
- `810aa0ca` (reddit, claude-sonnet-5-5) **repeat_signal**: AI `unknown` vs owner `will_repeat`. Why the AI failed: Ambiguous: implies continued massage use but doesn't state it; by the stricter rule "unknown" fits. AI stricter.  
  > That's what they're known for. Massages. The other services leave a lot to be desired. My singular non-massage order was for a carpenter who turned out to be useless.
- `1f01fb47` (play, claude-haiku-5-5) **is_redo_or_warranty_or_followup**: AI `False` vs owner `True`. Why the AI failed: Ambiguous: sounds like a pending after-sales/complaint request (would be a follow-up), but the text doesn't confirm a revisit.  
  > current time 12days complete still do not responding service service are pause last 12 day's i am suffering for drinking water wrost urban service 👎🤮
- `7d5d312c` (trustpilot, claude-sonnet-5-5) **is_redo_or_warranty_or_followup**: AI `True` vs owner `False`. Why the AI failed: Ambiguous: the codebook definition includes "refund disputes", so AI applied it literally, but no redo/warranty visit happened; the 2026 booking is a genuine repeat (2023 → 2026). Definition should exclude billing disputes with no revisit.  
  > Urban Company is engaging in fraudulent practices! My bill amount was ₹364, but I was charged ₹464. When I questioned the additional ₹100, I was told that it had been charged as a cancellation fee for
- `3e39691b` (appstore, claude-haiku-5-5) **need_mode**: AI `unknown` vs owner `planned_or_recurring`. Why the AI failed: Ambiguous: grooming is recurring by nature (my inference), but no specific need is described; AI's "unknown" is stricter.  
  > Urban Clap has literally changed my life. It has almost every service we would need! The employees are very professional too. Just one quick query, my husband does his eyebrows and service for men’s e
- `1f01fb47` (play, claude-haiku-5-5) **need_mode**: AI `reactive_breakdown` vs owner `planned_or_recurring`. Why the AI failed: AI wrong: no professional mentioned; the issue is after-sales/support not responding for 12 days. Best fit: post_service_failure_or_after_sales + support_unreachable. My quality_issue is weak.  
  > current time 12days complete still do not responding service service are pause last 12 day's i am suffering for drinking water wrost urban service 👎🤮
- `ac43961a` (play, claude-haiku-5-5) **need_mode**: AI `unknown` vs owner `planned_or_recurring`. Why the AI failed: Unclear. A deep clean of a shop is usually planned, but the text doesn't say so.  
  > certain options in required services are not available to book ..and the agents are not available to talk and clear the doubts ..so I had to employ outside urban company to deep clean my commercial sh
- `bc900359` (play, claude-haiku-5-5) **need_mode**: AI `unknown` vs owner `reactive_breakdown`. Why the AI failed: Unclear. Replacing a switch is normally a repair, but they mention it as an example, not clearly as their own booking.  
  > It's too expensive. For very minor services, UC is charging an unreasonable amount. E. g, why there's a different charge for replacing a 6A electrical switch vs 16A electrical switch? But they charge 
- `f566b6e5` (youtube, claude-haiku-5-5) **need_mode**: AI `planned_or_recurring` vs owner `unknown`. Why the AI failed: AI is reasonable. Booking the same InstaHelp worker again suggests a recurring need. Not stated directly, though.  
  > Ek insta help achi kaam karti thi to mein usko repeat kiya [PRO_NAME] [PRO_NAME] [PRO_NAME] usko brainwashed karke usko bhi slow kaam karwaya
- `37eb3ce5` (youtube, claude-haiku-5-5) **need_mode**: AI `unknown` vs owner `planned_or_recurring`. Why the AI failed: Ambiguous: the video is about Diwali (planned) cleaning, but the comment describes no personal need; AI's "unknown" is defensible  
  > No, it's always better to wash mats separately to maintain hygiene and avoid damage to your clothes. and after cleaning the mats, clean the washing machine as well and that's what i showed in the vide
- `8897bce9` (reddit, claude-sonnet-5-5) **need_mode**: AI `unknown` vs owner `planned_or_recurring`. Why the AI failed: The person is planning the cleaning ahead of time; nothing broke. The AI chose 'unknown' to be safe. They're booking for their elderly parents and won't be there themselves. This form has no option for that.  
  > Hello! I was hoping to get my parents' apartment cleaned by Urban Company. They both are senior citizens, and I won't be present. Any idea how the service of Urban Company is in Pune.
- `3e39691b` (appstore, claude-haiku-5-5) **non_repeat_drivers**: AI `['other_emergent']` vs owner `[]`. Why the AI failed: Not a non-repeat reason (she's happy), but AI caught an unmet need: men's eyebrows not offered. The codebook has no "requested service not offered" code, so other_emergent was the only option. Codebook gap.  
  > Urban Clap has literally changed my life. It has almost every service we would need! The employees are very professional too. Just one quick query, my husband does his eyebrows and service for men’s e
- `1f01fb47` (play, claude-haiku-5-5) **non_repeat_drivers**: AI `['pro_behaviour_or_punctuality']` vs owner `['post_service_failure_or_after_sales', 'quality_issue', 'support_unreachable_or_chat_loop']`. Why the AI failed: _no note_  
  > current time 12days complete still do not responding service service are pause last 12 day's i am suffering for drinking water wrost urban service 👎🤮
- `ac43961a` (play, claude-haiku-5-5) **non_repeat_drivers**: AI `['rigid_scope_vs_flexible_local', 'support_unreachable_or_chat_loop', 'went_to_local_provider']` vs owner `['category_narrowing', 'support_unreachable_or_chat_loop']`. Why the AI failed: AI is closer. The problem is that options they needed weren't available to book, and nobody answered their questions. They didn't use UC only for one category, so "category narrowing" doesn't fit. The best label would be "requested service not offered", which the form doesn't have  
  > certain options in required services are not available to book ..and the agents are not available to talk and clear the doubts ..so I had to employ outside urban company to deep clean my commercial sh
- `d5be0ea5` (play, claude-haiku-5-5) **non_repeat_drivers**: AI `['app_or_booking_friction', 'support_or_refund_pain']` vs owner `['price_perceived_high', 'support_unreachable_or_chat_loop']`. Why the AI failed: AI is closer. They paid and the booking was cancelled; it's not about the price being high, and support isn't mentioned. Best fit would be the newer "paid but not delivered" / "last-minute cancellation" and "seen as a scam" codes, which this form doesn't have.  
  > Alert 🚨 don't download this app is totali froud ye log paise lelete hai our buking kensal karte hai
- `d42b94c0` (youtube, claude-haiku-5-5) **non_repeat_drivers**: AI `[]` vs owner `['diy']`. Why the AI failed: AI is right. This person isn't a UC customer, so there's no "reason for not rebooking". The DIY idea is already captured under alternatives.  
  > Mam,plz give some remedy for lizards😊💕🌸Like any repellent spray/diy solutions...Do you also find lizards at ur house decorative corners or inside ur ceilings?
- `f566b6e5` (youtube, claude-haiku-5-5) **non_repeat_drivers**: AI `['quality_issue']` vs owner `[]`. Why the AI failed: AI is reasonable. They say the worker later started working slowly, which is a quality drop.  
  > Ek insta help achi kaam karti thi to mein usko repeat kiya [PRO_NAME] [PRO_NAME] [PRO_NAME] usko brainwashed karke usko bhi slow kaam karwaya
- `3e329089` (appstore, claude-haiku-5-5) **non_repeat_drivers**: AI `['festive_or_peak_unavailability']` vs owner `['pro_behaviour_or_punctuality']`. Why the AI failed: AI right: UC cancelled same-day because maids were on Eid holiday, so not pro behaviour. Best fit: festive_or_peak_unavailability + (v2) last_minute_cancel_or_reschedule_without_notice.  
  > I am an old customer of urban been using it for almost a year and a half..the cleaning services are good but lately what they did on eid holidays was truly unprofessional and unacceptable.. i had a 12
- `572bdcdc` (youtube, claude-haiku-5-5) **non_repeat_drivers**: AI `['went_to_local_provider']` vs owner `[]`. Why the AI failed: Debatable: not a UC customer, so no UC non-repeat reason applies; the local provider belongs in alternatives only. AI double-coded it. Also: likely a promotional/astroturf comment (named business "Clarks Plumbing"), possibly non-India; the upstream filter should have excluded it.  
  > It’s always better to get plumbing problems checked before they turn into something bigger. We contacted Clarks Plumbing when we needed help, and the experience was pretty smooth.
- `810aa0ca` (reddit, claude-sonnet-5-5) **non_repeat_drivers**: AI `['category_narrowing', 'failed_cross_category_trial', 'quality_issue']` vs owner `[]`. Why the AI failed: AI right, I missed it: "known for massages… other services leave a lot to be desired" = category_narrowing; the one carpenter order failed = failed_cross_category_trial  
  > That's what they're known for. Massages. The other services leave a lot to be desired. My singular non-massage order was for a carpenter who turned out to be useless.
- `7d5d312c` (trustpilot, claude-sonnet-5-5) **non_repeat_drivers**: AI `['price_perceived_high', 'support_or_refund_pain']` vs owner `['support_or_refund_pain']`. Why the AI failed: AI misfit: not "price too high"; it's an unexplained 2023 cancellation fee added to a 2026 bill, a billing/terms issue (v2 unfair_payment_or_cancellation_terms / opaque_terms_or_charges). support_or_refund_pain fits.  
  > Urban Company is engaging in fraudulent practices! My bill amount was ₹364, but I was charged ₹464. When I questioned the additional ₹100, I was told that it had been charged as a cancellation fee for
- `77fc5e7f` (trustpilot, claude-sonnet-5-5) **non_repeat_drivers**: AI `['pro_behaviour_or_punctuality', 'slot_or_availability_issue']` vs owner `['slot_or_availability_issue']`. Why the AI failed: AI over-tagged: no professional behaved badly. The booking was cancelled (emergency / no maids available), so slot_or_availability fits, not punctuality. Both of us missed "preferred maid" → wants_same_or_chosen_professional, plus last-minute cancellation .  
  > Worst experience with UC helper (maids) I booked for 10 days earlier, First they show preferred maid later they cancel due to emergency and I faced the trouble, simply u say no maids available, then w
- `0893eb3a` (appstore, claude-haiku-5-5) **repeat_drivers**: AI `['convenience_or_speed']` vs owner `['consistent_quality', 'convenience_or_speed']`. Why the AI failed: I added consistent_quality for good work, but it's a single job, so 'consistent' isn't shown. The AI's label is defensible  
  > My laptop was not broken from 3 years I did not had time to fix it but today UC people came home and fixed it 🥹
- `3e39691b` (appstore, claude-haiku-5-5) **repeat_drivers**: AI `['one_app_many_categories']` vs owner `['convenience_or_speed', 'one_app_many_categories']`. Why the AI failed: AI tighter: "almost every service we need" = one_app_many_categories; convenience is implied, not stated (my addition).  
  > Urban Clap has literally changed my life. It has almost every service we would need! The employees are very professional too. Just one quick query, my husband does his eyebrows and service for men’s e
- `2aca374d` (play, claude-haiku-5-5) **repeat_drivers**: AI `[]` vs owner `['consistent_quality', 'convenience_or_speed', 'good_support_or_warranty_resolution', 'trusted_or_same_pro']`. Why the AI failed: AI inconsistent: tagged convenience_or_speed on a similar single happy job (item 1) but nothing here. Text praises punctuality, speed and fair price → convenience_or_speed, transparent_upfront_price fit; my consistent_quality is a stretch for one job  
  > Excellent washing machine service! The technician arrived on time, quickly identified the issue, and repaired the machine professionally. The service was fast, reasonably priced, and the machine is wo
- `e1a1828f` (play, claude-haiku-5-5) **repeat_drivers**: AI `['consistent_quality', 'convenience_or_speed', 'safety_hygiene_trust']` vs owner `['consistent_quality', 'convenience_or_speed', 'trusted_or_same_pro']`. Why the AI failed: AI is closer. The review praises safety and cleanliness ("safe, clean"), which matches safety_hygiene_trust. It doesn't mention booking the same professional again, so my trusted_or_same_pro isn't supported.  
  > Best Salon App! "Ghar baithe itni perfect salon service milna is great! Salon jaane ka jhanjhat hi khatam ho gaya. Safe, clean aur super convenient service hai. Mujhe toh bohot achha laga! Staff ka be
- `f566b6e5` (youtube, claude-haiku-5-5) **repeat_drivers**: AI `['trusted_or_same_pro']` vs owner `['consistent_quality', 'convenience_or_speed']`. Why the AI failed: AI is right. They rebooked that specific worker because she was good, which is exactly "same trusted professional". Convenience isn't mentioned.  
  > Ek insta help achi kaam karti thi to mein usko repeat kiya [PRO_NAME] [PRO_NAME] [PRO_NAME] usko brainwashed karke usko bhi slow kaam karwaya
- `810aa0ca` (reddit, claude-sonnet-5-5) **repeat_drivers**: AI `[]` vs owner `['trusted_or_same_pro']`. Why the AI failed: I over-inferred: no same/trusted professional mentioned. AI right.  
  > That's what they're known for. Massages. The other services leave a lot to be desired. My singular non-massage order was for a carpenter who turned out to be useless.
- `ac43961a` (play, claude-haiku-5-5) **alternatives_mentioned**: AI `['local_vendor']` vs owner `[]`. Why the AI failed: AI is right. They hired someone outside UC.  
  > certain options in required services are not available to book ..and the agents are not available to talk and clear the doubts ..so I had to employ outside urban company to deep clean my commercial sh
- `37eb3ce5` (youtube, claude-haiku-5-5) **alternatives_mentioned**: AI `['diy']` vs owner `[]`. Why the AI failed: Speaker is the video creator ("what I showed in the video"), not a customer. The item should have been excluded by the speaker filter (upstream error). 'diy' fits the content loosely.  
  > No, it's always better to wash mats separately to maintain hygiene and avoid damage to your clothes. and after cleaning the mats, clean the washing machine as well and that's what i showed in the vide
- `572bdcdc` (youtube, claude-haiku-5-5) **alternatives_mentioned**: AI `['local_vendor']` vs owner `[]`. Why the AI failed: AI right: a local plumbing business is named. I missed it.  
  > It’s always better to get plumbing problems checked before they turn into something bigger. We contacted Clarks Plumbing when we needed help, and the experience was pretty smooth.
- `704ef1d7` (reddit, claude-sonnet-5-5) **alternatives_mentioned**: AI `['competitor_app']` vs owner `[]`. Why the AI failed: AI right: Snabbit is a competitor app mentioned (negatively, but mentioned)  
  > Urban company is miles ahead. snaabbit has zero verification for their employees. Most snaabbit employees are thieves. You get no support from customer service

### Agreement before / after treating [] and ['none'] as the same answer

| field | exact before | exact after | mean Jaccard before | mean Jaccard after |
|---|---|---|---|---|
| non_repeat_drivers | 45% | 45% | 0.51 | 0.51 |
| repeat_drivers | 70% | 70% | 0.78 | 0.78 |
| alternatives_mentioned | 65% | 80% | 0.65 | 0.80 |

Disagreements: 52 before, 49 after.


## 6b. Where the engine failed

18 recorded failures: owner-confirmed AI label errors from the golden set, and pipeline or AI-output problems from the corrections log.

- **Golden set (AI label) · need_mode** (`1f01fb47`): AI wrong: no professional mentioned; the issue is after-sales/support not responding for 12 days. Best fit: post_service_failure_or_after_sales + support_unreachable. My quality_issue is weak.  
  Status: Logged; added to the notes in the AI Evidence Log where relevant
- **Golden set (AI label) · repeat_drivers** (`2aca374d`): AI inconsistent: tagged convenience_or_speed on a similar single happy job (item 1) but nothing here. Text praises punctuality, speed and fair price → convenience_or_speed, transparent_upfront_price fit; my consistent_quality is a stretch for one job  
  Status: Logged; added to the notes in the AI Evidence Log where relevant
- **Golden set (AI label) · service_category** (`704ef1d7`): Context gap: the AI saw the thread title ("…for house cleaning"); the labelling page didn't show it to me. Given the thread, regular_cleaning is right.  
  Status: Logged; added to the notes in the AI Evidence Log where relevant
- **Golden set (AI label) · non_repeat_drivers** (`77fc5e7f`): AI over-tagged: no professional behaved badly. The booking was cancelled (emergency / no maids available), so slot_or_availability fits, not punctuality. Both of us missed "preferred maid" → wants_same_or_chosen_professional, plus last-minute cancellation .  
  Status: Logged; added to the notes in the AI Evidence Log where relevant
- **Golden set (AI label) · non_repeat_drivers** (`7d5d312c`): AI misfit: not "price too high"; it's an unexplained 2023 cancellation fee added to a 2026 bill, a billing/terms issue (v2 unfair_payment_or_cancellation_terms / opaque_terms_or_charges). support_or_refund_pain fits.  
  Status: Logged; added to the notes in the AI Evidence Log where relevant
- **Pipeline / AI output · pipeline_bug_pdf_extraction** (`engine/collectors/pdf_reports.py`): PDF text extraction dropped private-use font glyphs for brackets and dashes: "₹(144) Cr" read as "₹144 Cr" (a loss read as a positive figure), "9–10%" read as "910%".  
  Status: Fixed: Glyph translation table added (PUA_MAP: ( ) ~ : + - –); unknown glyphs are now reported on import; both Q2 FY27 PDFs re-imported (52 chunks replaced); all 40 extracted company facts re-checked verbatim against the corrected text (40/40 verified).
- **Pipeline / AI output · wrong_label_relevance** (`relevance-v1 -> relevance-v2`): relevance-v1 judged Reddit comments without their thread, so short replies were dropped as irrelevant (e.g. 'UC is a scam especially in my case').  
  Status: Fixed: relevance-v2 sends the root thread title with every reply ('Thread title (this item is a reply in that thread): ...').
- **Pipeline / AI output · wrong_label_speaker** (`relevance-v1 -> relevance-v2`): relevance-v1 labelled people advising from their own experience of getting home services done (e.g. 'ask your neighbours for their regular handymen') as speaker=other, which would exclude them from customer-voice analysis.  
  Status: Fixed: relevance-v2 defines speaker=customer to include anyone describing or advising from their own experience of getting home services done, and anyone doing the task themselves (DIY).
- **Pipeline / AI output · wrong_label_speaker** (`relevance-v2 -> relevance-v3`): relevance-v2 over-corrected speaker: 8 items moved customer -> other, mostly wrong: prospective users asking about a service ('is it trustable? women safety?', 'do they clean the outdoor unit?'), app-store reviewers (Hindi Play review of the app; Native warranty praise) and product owners/provider critics.  
  Status: Fixed: relevance-v3: explicit ordered speaker rules (uc_official; service_professional incl. job seekers; customer = current OR prospective users asking/reviewing/comparing, all app-store reviewers unless they say they are a professional/partner/job seeker, advice from own experience, DIY; other); is_diy only when doing the job instead of hiring anyone.
- **Pipeline / AI output · wrong_label_relevance_speaker** (`relevance-v3 (new errors)`): relevance-v3 introduced 4 new errors vs v2 on the 275-item pilot: (1) a DIY commenter ('...khud se bhi kiya ja sakta hai') labelled speaker=other although is_diy=true; (2) a DIY how-to question ('how to get the bottom bracket off, how to remove the cover...') dropped as irrelevant because it also criticised the video; (3) a DIY wall-cleaning comment ('I have flat/matte paint...') dropped as irrelevant; (4) a first-person customer account ('It was an amazing experience with UrbanClap... costed me Rs.2100') labelled other. Also: a booking ('We booked toilet cleaning') flagged is_diy.  
  Status: Fixed: relevance-v4 prompt: how-to-video comments asking a step or describing own attempt = DIY + relevant; first-person service accounts = customer; app reviewers who clearly write as workers = service_professional. Code rules: is_diy forces speaker=customer; is_diy cleared when text mentions a booking.
- **Pipeline / AI output · wrong_label_relevance** (`be08650516686cbf8af260d61685c8b5`): relevance-v4 dropped a YouTube comment as 'engagement-bait promotional' although it describes a UC deep-cleaning job ('Urban Company's [PRO_NAME] & team left us IMPRESSED... make our home Diwali-ready').  
  Status: Fixed: Re-admitted (drop_reason cleared). Spot-check #15 ('good job Ms [NAME] Nice Job') stays dropped.
- **Pipeline / AI output · pipeline_bug_timestamps** (`runs, llm_cache`): RunLogger and the LLM cache wrote timezone-aware UTC times; DuckDB stored them converted to the session time zone (Asia/Calcutta, +5:30), unlike the rest of the database (naive UTC).  
  Status: Fixed: Writers now store naive UTC; existing rows shifted by -5:30 (20 runs rows and all llm_cache rows).
- **Pipeline / AI output · ambiguous_entity** (`d60c95e81e334fe82fc6aeece69f48e4`): Both Haiku 5.5 and Sonnet 5.5 labelled 'i took service from Urban pest control' (r/hyderabad) as a UC pest-control booking.  
  Status: Fixed: Flagged as possibly a different company ('Urban Pest Control'); the labeller cannot resolve entity identity from the text.
- **Pipeline / AI output · pipeline_bug_language_clusters** (`themes-v1 A00, C02`): Clustering on evidence quotes grouped items by LANGUAGE: A00 (275 items) was 205/275 romanized Hinglish with unrelated reasons ('Online accha Fome milta hai', 'koi Aya hi nahi', '8000 rs chori kiye') yet was named 'Repeated pro rescheduling...'; C02 was 30/37 Hinglish. C00 mixed 'no single-bathroom option' complaints with DIY cleaning tips.  
  Status: Fixed: themes-v2 re-clusters all three passes on each item's English labelling rationale (same seeds and parameters); verbatim quotes are still used for naming, display and citations.
- **Pipeline / AI output · pipeline_bug_catch_all_cluster** (`themes-v2 v2:A00`): themes-v2 Pass A produced a 977-item catch-all (37% of the pass) named 'Last-minute cancellations...' although only 17% of its quotes mentioned a cancellation; members mixed punctuality 40%, app friction 31%, chatbot support 28%, refunds 24%, price 24%. Keywords were polluted by rationale boilerplate.  
  Status: Fixed: themes-v3: rationale boilerplate ('The reviewer says...') and code names stripped before embedding; keyword stop-list added; themes > 25% of their pass leaf-split once. All passes re-run and re-named; theme set frozen (no further re-clustering).
- **Pipeline / AI output · bias** (`query_design_bias`): M6 ranking counted every YouTube/Reddit item, including items collected by our own topic-specific search queries (e.g. 144 of A01's YouTube members came from 'urban company water purifier native review'; 66 of C00's from AC/cleaning queries).  
  Status: Fixed: Reach used in the score now excludes items whose query directly targets the theme's topic (query keywords vs theme label + member categories); reach with and without is reported and themes whose rank depends on query-targeted items are flagged query_driven.
- **Pipeline / AI output · privacy** (`pii.redact_names / golden f566b6e5`): Golden item 20 (f566b6e5) still showed three personal names (now redacted). The relevance model had detected the names, but returned them capitalised; redact_names matched case-sensitively (as returned + capitalised form only), so lower-case names in the text survived. Short reviews never go to the model, so names there were only caught by regex patterns.  
  Status: Fixed: redact_names now also matches lower- and upper-case forms (except names that are everyday words, e.g. [names]). New corpus-wide pass (python -m engine.preprocess --rescan-names): every professional/customer name detected anywhere is redacted case-insensitively in all customer text (stoplist: everyday words the model mistook for names (e.g. family words, common first names used as words), and bare surnames; company reports excluded). Applied to items.text_clean and to stored label quotes/rationales: 71 items changed (Play 44, YouTube 22, App Store 5) and 17 label rows. Tests added.
- **Pipeline / AI output · bias** (`youtube creator replies`): 972 YouTube comments were written by the video's own channel; 102 had been classified as customer voice and 96 were in the analysis (73 brand videos, 23 non-brand).  
  Status: Fixed: Detected by hashing each video's channel ID with the same salted author hash and comparing; matching items marked drop_reason='creator_reply' (python -m engine.audit --apply) and excluded from every customer count; statistics and rankings re-run without LLM calls.

## 6c. Codebook notes from the golden-set review

- **Redo flag definition is too wide.** The definition of is_redo_or_warranty_or_followup includes ‘refund disputes’, so the AI flagged a genuine 2026 repeat booking (with an old 2023 cancellation fee on the bill) as a redo (golden item 7d5d312c). The flag should mean only a redo, warranty or follow-up visit.
- **Missing code: requested_service_not_offered.** A happy customer asked for a service Urban Company doesn't offer (men's eyebrows, golden item 3e39691b). No code fits, so it fell into other_emergent. A ‘requested service not offered’ code would capture this unmet need.
- **pro_behaviour_or_punctuality is over-tagged.** The AI used it for cancellations where no professional behaved badly (UC cancelled because no maids were available; golden items 77fc5e7f, 3e329089). Those belong to slot/peak unavailability or last-minute cancellation.
- **‘Highly recommended’ is handled inconsistently.** Golden item 3 (2aca374d, ‘highly recommended’) got repeat signal ‘unknown’ from the AI, while golden item 19 (e1a1828f, a similar happy recommendation) got ‘will repeat’. A recommendation is not a stated rebooking; the rule should be written into the codebook so both are ‘unknown’ unless rebooking is stated.
- **The title can mislead the human labeller.** In a3c61f53 the owner labelled from the video title (the creator crying), not the comment; in 704ef1d7 the owner never saw the Reddit thread title the AI saw. The labelling page now shows the thread title, and labellers are reminded to label the comment, not the title.

## 7. Self-consistency

50 items (stratified by source, not golden or few-shot items) labelled twice by claude-haiku-5-5: run B: few-shot order shuffled (seed 7) and item order shuffled; both runs uncached, current prompt label-v2. **All 9 fields identical in 46% of items.** Stability per field below. 'Drift vs stored' compares run A with the stored label-v1 labels made by the same model (n=39): it mixes prompt-version change with run-to-run variation, so it is shown separately. Cost $0.0582.

| field | stable A vs B | drift vs stored |
|---|---|---|
| is_uc_customer_experience | 100% | 100% |
| service_category | 90% | 92% |
| experience_valence | 98% | 92% |
| repeat_signal | 92% | 90% |
| is_redo_or_warranty_or_followup | 100% | 95% |
| need_mode | 94% | 95% |
| non_repeat_drivers | 60% | 62% |
| repeat_drivers | 94% | 95% |
| alternatives_mentioned | 94% | 85% |

Multi-label fields count as stable only when the whole code set is identical (strict).

## 8. Known limitations

- **Complaint-heavy Play sample:** the 2,500 labelled Play reviews have an effective n of 823 after reweighting to the public star histogram (weights 0.04-4.37).
- **App Store** has no public star histogram, so it stays raw (not reweighted).
- **Search-query design:** YouTube and Reddit items partly come from our own topic-targeted queries; 4 theme(s) are flagged query-driven, and their scored reach excludes those items.
- **Small hand-picked sources:** Reddit 42 items (hand-picked, brand-heavy), Trustpilot 14 items.
- **Model under-count:** Haiku labels 98% of items and under-counts 'nothing went wrong' reasons versus Sonnet (calibration, section 4); raw numbers are reported, calibrated estimates are notes only.
- **Label versions:** stored labels use the label-v1 prompt; codebook-v2 codes exist only through owner-reviewed themes until items are re-labelled.
- **Cadence evidence is sparse:** 55 stated cadence phrases across all categories; verdicts are indicative.
- **N4 (recognising the need and its timing)** has the highest leverage weight but only 8 supporting items: public text barely shows it (primary research needed).
- **Segments:** city tier, household type and acquisition channel are unknown for most items.
- **Golden set:** 20 of 20 items owner-labelled; agreement statistics on n <= 20 are indicative.
- **Weights are assumptions:** metric leverage and score weights are owner-approved starting points (editable), not measurements.

# Build Prompt: Urban Company Repeat-Booking AI Discovery Engine

> Paste everything below into Cursor / Claude Code / any AI coding agent. Fill in the items marked `<<FILL>>` (or let the agent ask you for them).

---

## 0. Role and how to work

You are a senior full-stack + applied-ML engineer. Build, end to end, a deployable **AI Discovery Engine** for a Product Management case study. Work in milestones (Section 15). After each milestone: run it, show me the output, and tell me what you need from me (API keys, IDs, files). **Do not invent app IDs, URLs, numbers or quotes.** If something is unknown, make it a config value and ask me. Prefer simple, robust, free-tier tools. Write clean, modular Python with type hints, a README, and tests for the core logic.

---

## 1. Context (why this exists)

I am a PM on the Consumer Growth team at **Urban Company (UC)**, India's home-services marketplace (cleaning, AC/appliance repair, plumbing/electrical/carpentry, salon & spa, pest control, painting, water purifiers, etc.).

**Business metric to improve:** share of customers who complete another booking within **90 days** of a completed booking.

Metric definition (encode this in docs and in the metric-decomposition logic):
- Pick a month. Every customer whose **first completed booking in that month** was in a **core category** is counted once; that is their **anchor booking**.
- **InstaHelp (quick-service housekeeping) is excluded** as an anchor.
- The customer "books another service" if they **complete any later booking, in any category, within 90 days** of the anchor.
- **Redos, warranty claims, and refunded bookings do NOT count** as a repeat.
- Context: UC says roughly 84% of its net transaction value comes from repeat customers.

**Solution constraints the engine must respect when ranking opportunities:** no discounts, coupons, memberships, pricing changes, or changes to what service professionals earn or how they are managed. Opportunities must be addressable **from the customer's side**. The engine must flag (and demote) any opportunity whose fix would violate these constraints.

**The core research goal:** discover *why customers do or do not book again, even when nothing went wrong with the booking*. The engine must go beyond sentiment analysis and "bad experience" summaries.

---

## 2. Questions the engine must answer (with evidence and citations)

1. What do customers expect once a booking is complete?
2. How do they decide that a home service is needed, and when (planned / reactive / avoided)?
3. Who or what do they turn to when they need the same kind of service again, or a different one?
4. How do customers describe, in their own words, why they did or did not book again?
5. What do they do outside the app (local providers, neighbours, family, society/WhatsApp groups, the same professional contacted directly, their maid/driver, building maintenance, Justdial, etc.)?
6. What separates customers who return from those who do not, in their own accounts?
7. How do these patterns differ by **service category, city, household type, and how the customer first found UC** (acquisition channel)?
8. What unmet needs emerge consistently across conversations?

Every answer must cite item IDs and short verbatim snippets (under 25 words) from the corpus.

---

## 3. Hard compliance rules

- Use **only publicly accessible sources I am permitted to access**. **Never scrape logged-in Urban Company pages, the UC app, or UC's private APIs.**
- Respect each site's Terms of Service and robots.txt. Where a site's ToS disallows automated collection (e.g., Trustpilot, X/Twitter, some complaint forums), **do not scrape it**; provide a **manual import path** (CSV / paste / JSON) instead.
- Prefer official APIs (YouTube Data API, Reddit API via PRAW).
- **PII:** redact phone numbers, emails, street addresses, order IDs, and personal names in text before storage/analysis. Never display usernames; store a salted hash of the author for de-duplication only.
- Rate-limit all collectors; cache raw responses; make every collector idempotent.

---

## 4. Tech stack (use unless you have a strong reason not to)

- **Python 3.11**, `uv` or `pip` + `requirements.txt`
- **Storage:** DuckDB (single file `data/engine.duckdb`) + Parquet exports
- **LLM layer:** a thin provider-agnostic adapter supporting **Anthropic (Claude)** and **OpenAI**, selected via env vars:
  - `LLM_PROVIDER`, `LLM_MODEL_FAST` (cheap model for per-item classification), `LLM_MODEL_SMART` (stronger model for synthesis/cluster labelling). Ask me which model names to use; do not hardcode.
  - Structured outputs validated with **Pydantic**; retry on invalid JSON; temperature 0 for classification.
  - Response cache keyed by `hash(model + prompt_version + item_text)` so re-runs are free.
  - Token/cost logging per run.
- **Embeddings:** `sentence-transformers` with a multilingual model (e.g., `paraphrase-multilingual-MiniLM-L12-v2`) because the corpus contains Hinglish/Hindi.
- **Clustering:** BERTopic (or UMAP + HDBSCAN) for inductive theme discovery.
- **UI + public test link:** **Streamlit**, deployable to Streamlit Community Cloud or Hugging Face Spaces.
- **Charts:** Plotly (colour-blind-safe palette, e.g., Okabe-Ito; never rely on red/green alone).
- **Secrets:** `.env` locally, platform secrets in deployment. Never commit keys.

---

## 5. Data sources and collectors

Build one collector module per source under `engine/collectors/`. Each outputs records in the **unified schema** (Section 6). Target volumes are guidance; make them configurable.

| Source | Method | Target volume | Notes |
|---|---|---|---|
| Google Play reviews | `google-play-scraper` (public reviews) | 3,000–6,000 | Package id `<<FILL: verify, likely com.urbanclap.urbanclap>>`, country `in`, lang `en` (+ `hi` if available). Capture star rating, date, thumbs-up count, app version. Also capture the app's overall **star histogram** (needed for bias reweighting). |
| Apple App Store reviews | Apple public RSS JSON: `https://itunes.apple.com/in/rss/customerreviews/page={1..10}/id={APP_ID}/sortby=mostrecent/json` | up to ~500 | `<<FILL: UC iOS app id>>`. Capture overall rating distribution if available. |
| Reddit | Official API via **PRAW** (my own script-app credentials) | 500–1,500 posts + top comments | Subreddits (configurable): r/india, r/bangalore, r/mumbai, r/delhi, r/pune, r/hyderabad, r/chennai, r/gurgaon, r/noida, r/kolkata, r/IndianHomeImprovement (verify existence). **Two query sets:** (a) brand queries: "urban company", "urbanclap", "UC app"; (b) **category-need queries without the brand**: "AC service", "deep cleaning", "plumber", "electrician", "pest control", "maid", "salon at home", "how do you find a plumber", "reliable electrician", "home services app". Set (b) is critical for the silent-churn analysis (Section 8). |
| YouTube comments | **YouTube Data API v3** (`search.list` + `commentThreads.list`) | 1,000–3,000 comments | Queries: "urban company review", "urban company deep cleaning", "urban company AC service", "urban company salon at home", "home deep cleaning India", "AC service at home India". Store video title/channel as context. |
| Complaint & review sites (Trustpilot, MouthShut, ConsumerComplaints.in, Voxya, etc.) | **Manual import only** (CSV/paste) unless ToS explicitly allows automated access | 100–400 | Provide a CSV template and a paste box in the UI. |
| Social media (X, Instagram, LinkedIn, Facebook groups) | **Manual import only** | as available | Same CSV template. |
| UC shareholder letters, annual report, earnings-call transcripts | **PDF upload** (I download them from UC's investor relations page) | all available (≈4–10 docs) | Parse with `pypdf`/`pdfplumber`, chunk by section. These are **company-lens documents, not customer voice**: analyse them separately to extract retention/repeat/cohort metrics, category mix, stated strategy, and management's explanations. Always label them as company-reported. |
| Other public conversations (Quora, blogs, news comments) | Manual import | optional | |

**Time windows (configurable in config):**
- App-store reviews (Play + App Store): last **12 months**.
- Reddit brand posts, YouTube comments, complaint sites, social posts: last **24 months**.
- Reddit non-brand need-based queries: last **36 months** (these discussions change slowly and are sparser).
- Shareholder letters and earnings calls: last **2–3 years**.
- Apply both the date window and the volume cap; stop at whichever is hit first.
- **Sample Play Store reviews evenly across months** (not just the newest N), so every season (summer AC, festive deep cleaning, monsoon pest control) is represented.
- Tag every item with a `period` field: `current` (inside the windows above) or `historical` (older, optional small sample from 2022–2024). All theme prevalence, opportunity scores and Q&A answers use `current` only by default; `historical` is used only in a trend view comparing the two periods.
- Record the actual date range per source in the volume ledger.

Collector requirements: incremental runs, raw JSON saved under `data/raw/{source}/{date}/`, logs of counts collected / deduped / filtered, CLI entrypoint `python -m engine.collect --source play --limit 5000`.

---

## 6. Unified schema

Table `items`:
```
item_id (stable hash), source, source_type ('customer_voice' | 'company_report'),
url (if public), author_hash, created_at, collected_at,
rating (nullable), helpful_count (nullable), app_version (nullable),
title, text_raw, text_clean (PII-redacted), language, parent_id (for comments), period ('current' | 'historical'),
query_used, brand_mentioned (bool), city_hint (from subreddit/query, nullable)
```
Table `labels` (one row per item per prompt_version): all fields from Section 7, plus `model`, `prompt_version`, `confidence`, `labelled_at`.
Tables `themes`, `item_themes`, `golden_set`, `human_labels`, `corrections_log`, `runs` (cost, counts, timings).

---

## 7. Per-item AI analysis (deductive codebook)

### 7a. Pre-processing
1. Normalise whitespace/emojis, detect language (handle Hinglish), PII redaction (regex + optional LLM pass).
2. Exact + near-duplicate removal (MinHash or embedding cosine > 0.95).
3. Cheap keyword pre-filter, then an LLM **relevance** check: is this about getting home services done in India (UC or otherwise)? Keep non-UC home-service discussions; they matter.

### 7b. Structured extraction (one LLM call per item, JSON validated by Pydantic)
Put the codebook in `engine/codebook.yaml` so I can edit it; version the prompt (`prompt_version`). Include 6–10 few-shot examples covering English, Hinglish, positive-but-no-repeat, and non-UC discussions.

Fields:
- `relevant` (bool), `is_uc_customer_experience` (bool), `is_about_alternative_provider` (bool)
- `service_category`: deep_cleaning | regular_cleaning_or_instahelp | ac_appliance_repair | plumbing | electrical | carpentry | salon_women | salon_spa_men | pest_control | painting | water_purifier | other | unknown
- `city`: name or unknown; `city_tier`: metro | tier2 | unknown
- `household_type` (multi-label, from explicit cues only): family_with_kids | working_couple | single_or_flatmates | elderly_parents | new_to_city_or_new_home | tenant | owner | has_regular_domestic_help | unknown
- `acquisition_channel`: search | social_ad | friend_or_family_referral | app_store | offline_or_word_of_mouth | corporate_or_society_tieup | unknown
- `journey_stage` (multi-label): need_trigger | search_and_choice | booking | service_delivery | post_service | next_need
- `need_mode`: planned_or_recurring | reactive_breakdown | deferred_or_avoided | unknown
- `experience_valence`: positive | neutral | negative | mixed | not_applicable
- `repeat_signal`: repeated | will_repeat | did_not_repeat | will_not_repeat | switched_to_alternative | one_time_need | unknown
- `repeat_drivers` (multi-label, why they came back) and `non_repeat_drivers` (multi-label, why not). Starting codebook, which must be extensible:
  - *Experience-driven:* quality_issue, pro_behaviour_or_punctuality, damage_or_safety, support_or_refund_pain, price_perceived_high
  - *Not-experience-driven (prioritise these):* need_is_infrequent_or_seasonal, did_not_think_of_uc_for_next_need, unaware_uc_offers_that_category, has_regular_help_or_own_vendor, went_to_local_provider, contacted_same_pro_directly, society_or_neighbour_recommendation, building_maintenance_handles_it, diy, slot_or_availability_issue, app_or_booking_friction, trust_in_new_pro_each_time (wants the same pro), no_reminder_or_prompt, unclear_when_service_is_due, uc_seen_as_premium_or_special_occasion_only, other_emergent
- `alternatives_mentioned` (list): local_vendor, same_pro_direct, neighbour_or_society_group, family_or_friend, maid_or_driver, building_maintenance, justdial_or_listing, competitor_app (name), diy, none
- `post_service_expectations` (list, free-form, normalised): e.g., follow_up_call, warranty_clarity, care_tips, reminder_for_next_service, same_pro_next_time, invoice_or_record
- `metric_node` (multi-label; see Section 9)
- `evidence_quote`: verbatim span from `text_clean`, max 25 words
- `confidence`: 0–1; `rationale`: one sentence

Validation step: **programmatically verify `evidence_quote` is a substring of `text_clean`** (fuzzy ≥ 0.9). If not, re-ask once, then flag the label as `quote_unverified`.

---

## 8. Bias handling (must be explicit in code, UI, and exported report)

### 8a. Negativity bias (unhappy people post more)
- **Post-stratification reweighting** of app-store reviews: weight each review so the sample's star distribution matches the app's **overall public star histogram**. Report every theme prevalence **both raw and reweighted**.
- **Source stratification:** show prevalence separately for complaint-driven sources (complaint sites, 1–2★ reviews) vs neutral sources (brand-less Reddit need threads, YouTube how-to comments, 4–5★ reviews).
- **"Happy but didn't return" slice:** a dedicated view of items with positive/neutral valence AND a non-repeat or one-time signal. This is the key slice for "nothing went wrong" root causes.
- Weight down very short reviews ("good", "bad") for theme quantification; keep them for valence counts only.

### 8b. Silent churners (people who never came back leave no trace)
- Build a **non-brand corpus** (Reddit/YouTube need-based queries where UC is not the subject) to learn how households handle repeat and new needs *in general*: who they call, how they plan, what they distrust. Treat this as a proxy for lapsed/never-returned users.
- Mine "used it once" / "only for Diwali cleaning" / "now I call the same guy directly" style mentions (`one_time_need`, `contacted_same_pro_directly`, `switched_to_alternative`).
- Extract company-reported retention/cohort figures from shareholder letters and earnings calls (company lens) to size the silent group.
- Auto-generate an **"Evidence gaps & hypotheses for interviews"** list: themes with weak or biased public evidence that must be validated in primary research, each with 2–3 suggested open-ended interview questions (non-leading).
- Each insight carries a `bias_risk` (low/med/high) and `evidence_strength` (count of items, number of distinct sources, share from neutral sources).

---

## 9. Metric decomposition mapping

Encode this funnel in `engine/metric_tree.yaml` and tag each item/theme to the nodes it affects:

```
90-day repeat rate =
  N1 Eligible anchor (core category, completed, not InstaHelp)
  × N2 Anchor resolved cleanly (no redo / warranty / refund outcome)
  × N3 A new need arises within 90 days (same or different category; category cadence/seasonality)
  × N4 Customer recognises the need and its timing (planned vs reactive vs deferred)
  × N5 UC is recalled / considered for that need (top-of-mind, cross-category awareness)
  × N6 UC is chosen over alternatives (local vendor, same pro direct, society group, own help, DIY)
  × N7 The booking is completed (slot availability, app friction, cancellation)
```
For each node store: `customer_side_controllable` (yes / partial / no), and `constraint_flag` if the obvious fix needs pricing, discounts, memberships, or pro earnings/management changes.

Also produce a **category cadence table** from the corpus (how often people say they need each category: e.g., AC pre-summer, deep clean before festivals or moving, salon every 3–6 weeks) to show which categories can plausibly repeat within 90 days and which need cross-category repeat.

---

## 10. Inductive theme discovery and opportunity scoring

### 10a. Inductive themes
1. Embed all relevant customer-voice items; run BERTopic/HDBSCAN.
2. For each cluster, the SMART model writes a label, a 2-line description, the closest codebook codes, and whether it is **new** (not covered by the codebook). New themes go to a review queue in the UI where I can **accept, merge, rename, or reject** them (each action written to `corrections_log`).
3. Accepted new themes are added to the codebook (bump `prompt_version`) and items are re-labelled.

### 10b. Quantification
For every theme compute: raw count, reweighted prevalence, share of non-repeat signals, distinct sources, share from neutral sources, trend by month, and breakdowns by **category, city/tier, household type, acquisition channel**. Include statistical caution: show counts with 95% Wilson intervals and hide cells with n < 10.

### 10c. Opportunity score
For each theme/opportunity area:
```
score = reach (reweighted prevalence among non-repeat or at-risk signals)
      × metric_leverage (how far up the funnel N3–N7, set in metric_tree.yaml, editable)
      × controllability (1 / 0.5 / 0 from customer side)
      × evidence_confidence (f(distinct sources, neutral share, golden-set accuracy for that field))
      × (0 if constraint_flag else 1)
```
Make every weight editable in the UI with sliders and show sensitivity (does the ranking change when weights move ±20%?). Output an **opportunity matrix** (reach vs controllability, bubble size = evidence strength) and a ranked table with top supporting quotes.

---

## 11. Insight synthesis, Q&A and "Ask the corpus"

- **Discovery report generator:** for each of the 8 questions in Section 2, retrieve the relevant labelled items + theme stats and have the SMART model write a grounded answer (≤200 words) with item-ID citations, differences by segment, confidence, and bias caveats. **Every quote in the output is verified against the corpus**; unverifiable claims are stripped and logged.
- **Ask the corpus (RAG chat):** mentors can type any question; the system retrieves items (hybrid: embeddings + keyword + filters) and answers with citations. Show retrieved items under the answer.
- **Live classifier demo:** a text box where anyone can paste a new review/post and see the full structured extraction and theme assignment. This proves the workflow works on fresh input.

---

## 12. Validation: golden set, agreement, corrections (feeds the AI Evidence Log)

- **Golden set builder:** stratified sample of **20 items** (mix of sources, valence, categories, repeat signals; include at least 5 Hinglish and 5 "happy but didn't return" items). UI page where I label each item **blind** (AI labels hidden until I submit).
- **Agreement report:** per field: percentage agreement; Cohen's kappa for single-label fields; Jaccard / per-label precision-recall for multi-label fields; confusion matrix; list of every disagreement with the AI's label, my label, the text, and a free-text "why the AI failed" note.
- **Self-consistency check:** re-run the classifier on 50 items with a different seed/ordering and report the stability rate.
- **Corrections log:** UI form + table to record each place I rejected or corrected AI output (theme merges, wrong labels, hallucinated claims, wrong cluster names) with *what AI said / what I changed / why / impact on conclusions*.
- **Source & volume ledger:** auto-generated table: source, method, date range, items collected, after dedupe, after relevance filter, labelled.
- **Export button:** generates `exports/ai_evidence_log.md` (and `.docx` if easy) containing: sources & volume, golden set with agreement stats and failures, corrections log, bias-handling method, known limitations. I will paste this into a shared document.

---

## 13. Streamlit app (the public "test the workflow" link)

Pages:
1. **Overview**: what the engine does, architecture diagram (Mermaid), metric definition, source & volume ledger, last run date.
2. **Pipeline**: run/re-run stages (admin-only, behind a password from secrets), upload CSV/PDF, paste text; progress + logs + cost.
3. **Themes Explorer**: filters (source, category, city, household, channel, valence, repeat signal, date); raw vs reweighted toggle; drill down to quotes.
4. **Repeat vs Non-repeat**: side-by-side comparison of drivers, alternatives, need modes and expectations; "happy but didn't return" slice.
5. **Metric Tree**: funnel N1–N7 with themes mapped to each node, controllability and constraint flags.
6. **Opportunity Matrix**: scoring with editable weights + sensitivity.
7. **Discovery Q&A**: the 8 questions, answered with citations.
8. **Ask the Corpus**: RAG chat + live classifier demo.
9. **Bias Report**: reweighting method, raw vs weighted deltas, neutral vs complaint source comparison, evidence gaps and interview hypotheses.
10. **Validation**: golden-set labelling, agreement stats, self-consistency, corrections log, export.
11. **Exports**: CSV/Parquet of labelled data, PNG charts for my deck (16:9, large fonts ≥ 14pt equivalent, colour-blind-safe), evidence log markdown.

Public-mode rules: the deployed app runs on **precomputed data committed to the repo** (Parquet/DuckDB), so visitors never trigger scraping. Visitor LLM calls (Ask the Corpus, live classifier) are rate-limited (e.g., 20 per session) and use the FAST model. Admin features are password-protected.

---

## 14. Repo structure

```
uc-discovery-engine/
  app/                 # Streamlit pages
  engine/
    collectors/        # play.py, appstore.py, reddit.py, youtube.py, manual_import.py, pdf_reports.py
    preprocess.py      # clean, PII redaction, dedupe, language, relevance
    llm.py             # provider adapter, caching, cost logging
    label.py           # per-item structured extraction
    themes.py          # embeddings, clustering, cluster labelling
    bias.py            # reweighting, stratification, gaps
    metrics.py         # prevalence, intervals, breakdowns, opportunity score
    synthesis.py       # Q&A report, RAG, quote verification
    validation.py      # golden set, agreement, consistency
    export.py          # evidence log, charts, data
    codebook.yaml
    metric_tree.yaml
    prompts/           # versioned prompt templates
  data/ (raw/, processed/, engine.duckdb)   # raw/ gitignored; processed demo data committed
  templates/manual_import_template.csv
  tests/
  .env.example
  requirements.txt
  README.md            # setup, run, deploy, architecture, limitations
```

---

## 15. Build milestones (do them in order, show output after each)

1. **Skeleton:** repo, config, LLM adapter with caching, DuckDB schema, Streamlit shell with Overview page.
2. **Collectors:** Play Store + App Store first, then YouTube, Reddit, manual import, PDF reports. Show the volume ledger.
3. **Preprocess:** cleaning, PII redaction (with unit tests), dedupe, relevance filter.
4. **Labelling:** codebook + few-shot prompt + Pydantic validation + quote verification. Run on 50 items, show me the results, and wait for my feedback on the codebook before labelling everything.
5. **Themes:** clustering + cluster labels + review queue.
6. **Bias + metrics + opportunity scoring.**
7. **Synthesis:** 8-question report, RAG chat, live classifier.
8. **Validation:** golden set UI, agreement report, consistency check, corrections log, evidence-log export.
9. **Deploy:** Streamlit Community Cloud or Hugging Face Spaces with precomputed data; give me the public URL and a deploy checklist.
10. **Deck assets:** a one-slide architecture diagram (PNG, 16:9, colour-blind-safe, large fonts) showing Sources → Collect → Clean/Redact → Label (codebook) + Cluster (emergent) → Bias correction → Metric-tree mapping → Opportunity scoring → Grounded insights → Human validation loop; plus the 4–5 most decision-relevant charts.

---

## 16. Acceptance criteria

- Running `make all` (or a documented sequence) rebuilds the dataset and outputs from scratch with my keys.
- The public app loads in under 10 seconds on precomputed data, without keys for browsing.
- Every insight shown has citations whose quotes are verified substrings of the corpus.
- Raw vs reweighted prevalence is shown for every theme.
- Breakdowns by category, city, household type and acquisition channel exist, with small-n suppression.
- The opportunity ranking excludes or flags constraint-violating ideas.
- Golden-set agreement and the corrections log export cleanly to markdown.
- No PII or usernames are visible anywhere in the UI or exports.
- No logged-in UC pages or app endpoints are accessed anywhere in the code.

---

## 17. Things to ask me for before you need them

- LLM provider, model names and API key
- YouTube Data API key
- Reddit script-app client ID/secret and user agent
- Verified Google Play package name and iOS app ID for Urban Company
- UC shareholder letters / earnings-call transcript PDFs
- Any manually collected CSVs (Trustpilot, complaint forums, social posts)
- Preferred deployment target (Streamlit Cloud or HF Spaces)

Start with Milestone 1 now.

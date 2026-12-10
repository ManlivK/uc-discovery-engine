# UC Repeat-Booking AI Discovery Engine

Finds out why Urban Company customers do or do not book again within 90 days, using public customer
conversations, an editable codebook, emergent themes, bias correction, a metric tree and opportunity
scoring. The full spec is in [BUILD_PROMPT.md](BUILD_PROMPT.md).

**Status:** Milestone 3 (preprocessing) done: cleaning, PII redaction, de-duplication, relevance / India / speaker
filter (relevance-v4, frozen). Company-reported facts extracted from UC investor PDFs.

## Setup (Windows / PowerShell)

```powershell
python -m pip install --user uv
python -m uv venv --python 3.11 .venv          # .python-version pins 3.11
python -m uv pip install --python .venv\Scripts\python.exe -r requirements.txt
copy .env.example .env                          # then fill in values (never commit .env)
.venv\Scripts\python -m engine.db init          # create data/engine.duckdb
```

## Run

```powershell
.venv\Scripts\python -m pytest                  # tests (no keys or network needed)
.venv\Scripts\python -m streamlit run app/Home.py
```

## Collect data (India only)

```powershell
.venv\Scripts\python -m engine.collect --source play        # Google Play, country=in, en + hi
.venv\Scripts\python -m engine.collect --source appstore    # Apple RSS, "in" storefront
.venv\Scripts\python -m engine.collect --source youtube     # needs YOUTUBE_API_KEY
.venv\Scripts\python -m engine.collect --source all         # the three above
.venv\Scripts\python -m engine.collect --source manual --file templates/my_manual_data.csv
.venv\Scripts\python -m engine.collect --source pdf --file letter.pdf --doc-date 2025-05-20
.venv\Scripts\python -m engine.collect --ledger
```

How collection works:
- **Raw responses** are cached under `data/raw/{source}/{date}/`, so a re-run on the same day makes no network calls.
- **Author names are replaced** by a salted hash before anything is cached or stored.
- **Inserts are idempotent:** running a collector again adds no duplicates.
- **Play:** pages newest-first until the 12-month window or 30,000 reviews per language. Short reviews (under 8 words) are
  all kept, for star and valence counts only. Up to 5,000 substantive reviews are sampled evenly by month, at random
  within each month. The seed is fixed, so the sample is reproducible.
- **App Store:** two RSS sort orders. `mostrecent` reaches about 6 weeks back (`sample_method=most_recent`).
  `mosthelpful` items are tagged `sample_method=most_helpful` and are **not** a random sample.
- **YouTube:** each query in `config.yaml` has an explicit `query_set`. `non_brand` queries feed the silent-churn corpus.
- **Reddit, Trustpilot and MouthShut** are imported by hand through `templates/manual_import_template.csv`, because the
  Reddit API and these sites' ToS rule out automated collection. Rows with source `EXAMPLE` are always skipped.
- **Time windows:**

  | Window | Sources |
  |---|---|
  | 12 months | Play Store |
  | 36 months | Reddit (brand and non-brand), YouTube, complaint sites |

  Rows older than their source's window are **kept** and tagged `period=historical`.
- **Age bands:** every item gets `age_band` (`0-12m`, `12-24m`, `24-36m`, `36m+`), its age at collection time,
  so themes can be compared across bands in the trend view.
- **Measured bias:** the ledger prints the Play negativity-bias note, computed from stored data, for the Evidence Log.

## Preprocess (Milestone 3)

```powershell
.venv\Scripts\python -m engine.preprocess                 # everything pending (incremental)
.venv\Scripts\python -m engine.preprocess --no-llm        # deterministic stage only
.venv\Scripts\python -m engine.preprocess --pilot         # LLM stage on the stratified pilot only
.venv\Scripts\python -m engine.preprocess --source reddit,trustpilot
.venv\Scripts\python -m engine.preprocess --recheck relevance-v3   # re-run items last checked with an older prompt
.venv\Scripts\python -m engine.company_facts              # verify + store company-reported facts from data/reports/
```

- **Incremental:** both stages store a version per item. A later import is processed alone, and checked for
  duplicates against what is already stored.
- **Stage 1 (no LLM):**
  - Normalises text and detects the language (en / hinglish / hi / other Indian scripts).
  - Regex PII redaction: `[PHONE] [EMAIL] [URL] [HANDLE] [ADDRESS] [ORDER_ID]`.
  - Exact and MinHash near-duplicate removal (Jaccard ≥ 0.9) on substantive items. Short reviews are never de-duplicated.
- **Stage 2 (fast model, substantive items, prompt `relevance-v4`, frozen):**
  - Marks each item relevant or not. Relevant includes the app, booking, payment, refunds, support, UC Native products and DIY.
  - Classifies the country context. An item is dropped as non-India only with a verbatim quote as evidence.
  - Classifies the speaker as `customer`, `service_professional`, `uc_official` or `other`, and flags `is_diy`.
  - Returns person names with a role: professionals become `[PRO_NAME]`, everyone else `[NAME]`.
  - Code rules then apply: `is_diy` forces customer, and `is_diy` is cleared when the text mentions a booking.
  - Every verdict is kept in `relevance_history`.
- **Customer-voice analysis later uses** `drop_reason IS NULL AND speaker = 'customer' AND period = 'current'`.
- **Company reports** stay separate:
  - PDF chunks are stored as `source_type = company_report` and never enter labelling.
  - `company_facts` holds verbatim-verified quotes with page numbers.
  - Owner-supplied secondary figures are stored as `third_party_secondary`.
- **Audit trail:** fixes to AI or pipeline output are recorded in `corrections_log` (Evidence Log).

## Labelling (Milestone 4)

```powershell
.venv\Scripts\python -m engine.label --review --models fast,smart   # 52-item stratified review on both models
.venv\Scripts\python -m engine.label_review --models claude-haiku-5-5,claude-sonnet-5-5   # -> exports/label_review_review_52.md
.venv\Scripts\python -m engine.label --plan                         # labelling plan + cost estimate (no calls)
.venv\Scripts\python -m engine.label --full                         # run it (refuses if the estimate exceeds the limit)
```

- **Codebook:** `engine/codebook.yaml` is editable. Each code has metric nodes, customer-side controllability, a
  customer-side lever and a constraint flag. `engine/metric_tree.yaml` holds N1–N7. Node, lever and flag mappings are
  joined at analysis time, so editing them needs no re-labelling.
- **Prompt:** the codebook definitions plus 8 real few-shot items (`engine/label_fewshots.yaml`). Few-shot and review
  items are recorded in `excluded_from_golden`.
- **Validation:**
  - Each label is checked against the codebook values.
  - The evidence quote must match the item text with fuzzy similarity ≥ 0.9 and be ≤ 25 words. The model is asked
    once more, after which the label is flagged `quote_unverified`.
  - Redo, warranty and follow-up visits never count as a repeat.
- **Budget-limited strategy (owner, 2026-12-04):**
  - Sonnet 5.5 labels Reddit and Trustpilot.
  - Haiku 5.5 labels a Play sample of 2,500 (evenly by month, random within month, fixed seed), all App Store and all
    YouTube.
  - `items.label_sample` and `items.label_model` mark what was labelled and which model's label is primary. Unlabelled
    Play items still count for star and valence totals.
- **Prompt caching:** the system prompt carries a `cache_control` breakpoint. Verify it with the API's
  `cache_creation_input_tokens` and `cache_read_input_tokens` usage fields.
- **Budget guard:** `config.yaml` `budget`. The adapter refuses any call that would push spend recorded in `runs`
  (since `count_spend_since`) plus in-process spend past `project_limit_usd`. Unpriced models are refused.

## Opportunities and bias handling (Milestone 6)

```powershell
.venv\Scripts\python -m engine.opportunity              # bias handling, metric tree, scoring -> exports/opportunities_m6.md
.venv\Scripts\python -m engine.opportunity --questions  # + evidence-gap interview questions (one Sonnet call, cap $0.30)
.venv\Scripts\python -m engine.evidence_log             # adds section 4c (bias handling)
```

- **Unit:** the owner-reviewed themes-v3. Each theme maps to one codebook code, which supplies the lever,
  controllability, constraint flag and metric nodes.
- **Bias handling:**
  - Play is raked to the public star histogram and the real monthly volume; raw and reweighted rates are both kept.
  - App Store stays raw (no public histogram).
  - Haiku calibration factors are shown as notes, never applied.
  - Cells with n < 10 are suppressed; rates carry 95% Wilson intervals.
- **Score:** reach × leverage × controllability × evidence confidence × (0 if constraint-flagged).
  - Reach is source-balanced (mean of per-source rates, sources with n ≥ 30); pooled is shown beside it.
  - Weights live in `engine/metric_tree.yaml` (editable assumptions) and as sliders on the Opportunity Matrix page.
  - Rankings are separate for nothing_went_wrong, fulfilment_failure and experience_failure; price and
    constraint-flagged themes are listed separately; out-of-scope themes are never ranked.
- **Stored for the app:** tables `theme_stats` and `opportunities`, and `source_meta` (source `m6`). The app reads
  these only.

## Synthesis: report, Ask the corpus, live classifier (Milestone 7)

```powershell
.venv\Scripts\python -m engine.synthesis --plan      # evidence sizes + token estimate (no calls)
.venv\Scripts\python -m engine.synthesis --report    # 8 cited answers (SMART) -> exports/discovery_report.md
```

- **8-question report:**
  - Code retrieves the evidence for each question and writes the bias caveats.
  - The SMART model writes ≤ 200 words with `[item-id]` citations.
  - Every quote is checked against the cited item. A failing sentence is removed and logged in `corrections_log`.
- **Ask the corpus (Discovery page 8):**
  1. Haiku turns the question into keywords, codes and filters.
  2. BM25 keyword search runs over each item's text, English rationale, evidence quote, codes and theme labels.
  3. Haiku writes a cited answer, checked the same way as the report.

  There is no embedding runtime in the app.
- **Live classifier:** the labelling prompt, run on pasted text after PII redaction. Themes are assigned through codes.
- **Public mode:**
  - 20 LLM actions per session, and a total visitor spend cap (`public_mode.max_spend_usd`, $1.40) kept in
    `public_mode.usage_db`.
  - Visitor text is never stored: `use_cache=False` skips both cache reads and cache writes.
  - On hosts that reset their files the ledger resets too, so set a monthly limit in the Anthropic console as well.

## Validation and Evidence Log (Milestone 8)

```powershell
.venv\Scripts\python -m engine.validation --golden-sample   # 20-item golden set (never from excluded_from_golden)
.venv\Scripts\python -m engine.validation --consistency     # 2 x 50 FAST runs: few-shot + item order shuffled, uncached
.venv\Scripts\python -m engine.validation --agreement       # owner (truth) vs counted AI label
.venv\Scripts\python -m engine.evidence_log                 # exports/ai_evidence_log.md + .docx
```

- **Golden set:** label the 20 items blind on the Validation page (admin). The AI label is shown only after you
  submit, and each disagreement gets a "why the AI failed" note.
- **Agreement:** per-field % agreement and Cohen's κ for single-label fields; exact match, Jaccard and per-label
  precision/recall for multi-label fields; confusion matrices; every disagreement. With n ≤ 20 these are indicative,
  and they are shown as notes only, not used in scores.
- **Self-consistency:** stability between two uncached runs of the current prompt. Drift from the stored label-v1
  labels is reported separately.
- **Corrections log:** a form plus a table on the Validation page. The Exports page generates the Evidence Log
  (.md + .docx).

## Visitor UI (plain English)

Every name a visitor sees comes from `display_name` / `plain_description` in `engine/codebook.yaml` and
`engine/metric_tree.yaml`. In the codebook, codes carry these fields directly, and a `display:` block covers fields,
values, driver groups, sources and themes. In the metric tree, the steps carry them. Prompts never read these fields,
so the labelling prompt hash is unchanged. Charts read stored tables only.

```powershell
# Name re-scan (no LLM): redacts names case-insensitively, plus names known from other items, in text and stored quotes
.venv\Scripts\python -m engine.preprocess --rescan-names [--dry-run]
# Dev-only screenshot and jargon check of every public page (needs pip install playwright and a local Chrome)
.venv\Scripts\python scripts\ui_check.py
```

## Configuration

| Where | What |
|---|---|
| `.env` | Secrets and model choice: `LLM_PROVIDER`, `LLM_MODEL_FAST`, `LLM_MODEL_SMART`, API keys, `ADMIN_PASSWORD`, `AUTHOR_HASH_SALT` |
| `config.yaml` | Non-secret settings: time windows, volume caps, app IDs, subreddits, queries, token prices |

Model names and per-token prices are never hardcoded. Cost shows as *unknown* for any model missing from
`llm.prices_per_million_tokens`. Any single prompt over `llm.warn_prompt_tokens` (50K) raises a warning and is
noted on the run. Haiku 5.5 bills 5x for prompts over 100K tokens.

## Architecture (so far)

- `engine/config.py` loads `config.yaml` and the environment. Secrets are hidden from `repr`.
- `engine/db.py` holds the DuckDB schema: `items`, `labels`, `themes`, `item_themes`, `golden_set`,
  `human_labels`, `corrections_log`, `runs`, `llm_cache`.
- `engine/llm.py` is the Anthropic/OpenAI adapter. `complete_json()` validates output against a Pydantic schema, retries
  on invalid JSON, and caches responses in DuckDB under `sha256(model | task | prompt_version | item_text)`.
  `RunLogger` writes tokens and cost per stage to `runs`.
- `app/` is the Streamlit app. `app/Home.py` is the router (`st.navigation`): page names, shared sidebar filters,
  glossary and admin sign-in. Pages live in `app/views/`. `app/ui.py` holds the shared plain-English names, Okabe-Ito
  colours, chart style, quote panels and filters. The Pipeline page is listed only after admin sign-in.

### Note on temperature
The spec asks for temperature 0 for classification. Current Claude models reject sampling parameters, so
`llm.classification_temperature` defaults to `null` (not sent). Repeatability instead comes from the
response cache and the self-consistency check (Milestone 8).

## Compliance

Only public sources are used. No logged-in UC pages, the UC app, or UC private APIs are accessed. Sources whose
ToS forbid scraping are imported manually. PII is redacted before analysis (Milestone 3).

# Sources and References

Every external reference used to ground business definitions, market context and
methodology. Where a source was consulted for context but could not be accessed,
that is recorded explicitly — **no citations, titles, statistics or market
figures are invented**.

## Regulatory / institutional sources

### 1. RBI Master Circular — Prudential norms on Income Recognition, Asset Classification and Provisioning pertaining to Advances

- **Institution:** Reserve Bank of India
- **Date / version:** April 02, 2024 (RBI/2024-25/12; DOR.STR.REC.8/21.04.048/2024-25)
- **URL:** https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=12657&Mode=0
- **Supports:** overdue definitions; term-loan NPA classification; asset
  classification (standard / substandard / doubtful); the more-than-90-day
  overdue convention used as the **GNPA proxy** in this project.
- **Type:** regulatory definition.
- **Access:** retrieved successfully (HTML captured at build time).

### 2. SIDBI MSME Pulse (July 2026 edition)

- **Institution:** Small Industries Development Bank of India
- **Date / version:** July 2026
- **URL:** https://www.sidbi.in/en/msme-pulse
- **Supports:** Indian MSME credit-market context — borrower exposure
  categories, lending patterns, emerging delinquency patterns, and
  segment-level portfolio monitoring (used as *context* for the synthetic
  portfolio design, never as observed borrower records).
- **Type:** business context / market assumption.
- **Access:** retrieved successfully.

### 3. TransUnion CIBIL MSME Pulse (July 2026 edition)

- **Institution:** TransUnion CIBIL
- **Date / version:** July 2026
- **URL:** https://www.transunioncibil.com/lp/msme-pulse-jul-2026
- **Supports:** MSME credit behaviour, enterprise-vs-individual borrower
  differences, segment-level delinquency (intended as context).
- **Type:** business context.
- **Access:** **NOT accessible at build time** — the page returned an HTTP 403
  (Cloudflare security block). No content from this source was used or quoted;
  the SIDBI MSME Pulse was used as the primary MSME context instead.

### 4. Rederive (open-source methodology)

- **Author / repository:** EricJujianZou/rederive
- **URL:** https://github.com/EricJujianZou/rederive
- **Supports:** the Socratic interview-preparation methodology used to build the
  engineering interview guide (`docs/MSME_Credit_Risk_Engineering_Interview_Guide.docx`)
  and the private learning record (`.rederive/`).
- **Type:** methodology.
- **Access:** retrieved successfully (repository README).

## Academic / methodological references (standard, uncontroversial)

These are widely documented standard techniques used throughout the project; no
specific paper is cited because none was consulted directly:

- **Weight of Evidence (WoE) and Information Value (IV)** — standard
  credit-scorecard binning (Siddiqi, *Credit Risk Scorecards*, Wiley, is the
  canonical reference; consulted conceptually, not quoted).
- **Logistic regression for credit scoring** — standard.
- **ROC-AUC, Gini, Kolmogorov–Smirnov** — standard discrimination metrics.
- **Population Stability Index (PSI)** — standard scorecard monitoring.
- **SHAP** — Lundberg & Lee (2017), *A Unified Approach to Interpreting Model
  Predictions*.

## Source integrity

- **Published external evidence** — the RBI/SIDBI sources above.
- **Project assumptions** — trajectory shares, stress-process parameters,
  priority thresholds (all in `src/config.py` and documented).
- **Synthetic observations** — the generated datasets.
- **Model-generated predictions** — scorecard/challenger probabilities.

The synthetic datasets contain **no** real industry statistics presented as if
they were observed borrower records.

"""Build docs/MSME_Credit_Risk_Engineering_Interview_Guide.docx.

A repository-specific engineering & credit-risk interview-preparation handbook,
grounded in the actual project (file paths, functions, metrics). Uses the
Socratic "rederive" teaching philosophy. All references resolve to real files.
"""
from __future__ import annotations

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

NAVY = RGBColor(0x0E, 0x22, 0x39)
TEAL = RGBColor(0x1F, 0x7A, 0x6F)
GRAY = RGBColor(0x6B, 0x72, 0x80)

OUT = "docs/MSME_Credit_Risk_Engineering_Interview_Guide.docx"


def _style(doc: Document) -> None:
    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(10.5)
    for name, size, color in [("Heading 1", 17, NAVY), ("Heading 2", 13, NAVY),
                              ("Heading 3", 11.5, TEAL)]:
        st = doc.styles[name]
        st.font.name = "Calibri"
        st.font.size = Pt(size)
        st.font.color.rgb = color
        st.font.bold = True


def _page_number_footer(doc: Document) -> None:
    footer = doc.sections[0].footer
    para = footer.paragraphs[0]
    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = para.add_run("MSME Credit Risk & Collections Intelligence  ·  ")
    run.font.size = Pt(8)
    run.font.color.rgb = GRAY
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), "PAGE")
    para._p.append(fld)


def h1(doc, text):
    return doc.add_heading(text, level=1)


def h2(doc, text):
    return doc.add_heading(text, level=2)


def h3(doc, text):
    return doc.add_heading(text, level=3)


def p(doc, text, bold=False, italic=False, size=None):
    para = doc.add_paragraph()
    run = para.add_run(text)
    run.bold = bold
    run.italic = italic
    if size:
        run.font.size = Pt(size)
    return para


def bullet(doc, text, level=0):
    return doc.add_paragraph(text, style="List Bullet" if level == 0 else "List Bullet 2")


def code(doc, text):
    para = doc.add_paragraph()
    run = para.add_run(text)
    run.font.name = "Consolas"
    run.font.size = Pt(9.5)
    run.font.color.rgb = RGBColor(0x33, 0x33, 0x33)
    return para


def table(doc, header, rows, widths=None):
    t = doc.add_table(rows=1, cols=len(header))
    t.style = "Light Grid Accent 1"
    hdr = t.rows[0].cells
    for i, htext in enumerate(header):
        hdr[i].text = htext
        for run in hdr[i].paragraphs[0].runs:
            run.bold = True
    for row in rows:
        cells = t.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = str(val)
    return t


def build() -> None:
    doc = Document()
    _style(doc)
    _page_number_footer(doc)

    # ---- title page ---------------------------------------------------------
    doc.add_paragraph()
    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = title.add_run("MSME Credit Risk & Collections\nIntelligence Platform")
    r.bold = True
    r.font.size = Pt(26)
    r.font.color.rgb = NAVY
    sub = doc.add_paragraph()
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    rs = sub.add_run("Engineering & Credit-Risk Interview Preparation Handbook")
    rs.font.size = Pt(14)
    rs.font.color.rgb = TEAL
    note = doc.add_paragraph()
    note.alignment = WD_ALIGN_PARAGRAPH.CENTER
    rn = note.add_run("Grounded in the actual repository · Socratic (Rederive) methodology")
    rn.font.size = Pt(10.5)
    rn.font.color.rgb = GRAY
    doc.add_page_break()

    # ---- contents -----------------------------------------------------------
    h1(doc, "Contents")
    sections = [
        "1. Project overview and business problem",
        "2. System architecture overview",
        "3. End-to-end data flow",
        "4. Important architectural decisions",
        "5. Credit-risk and lending fundamentals",
        "6. Statistical modelling fundamentals",
        "7. WoE / IV and scorecard methodology",
        "8. Logistic regression and challenger models",
        "9. Model validation and statistical metrics",
        "10. SHAP and PSI",
        "11. SQL and relational database design",
        "12. Collections prioritization logic",
        "13. Financial metric calculations",
        "14. Streamlit architecture and dashboard design",
        "15. Testing and data quality",
        "16. Limitations and possible improvements",
        "17. Technical interview questions",
        "18. Business and credit-risk interview questions",
        "19. Difficult follow-up questions",
        "20. A 2-minute interview answer",
        "Glossary of banking and technical terms",
    ]
    for s in sections:
        p(doc, s)
    doc.add_page_break()

    # ---- 1 ---------------------------------------------------------------
    h1(doc, "1. Project overview and business problem")
    p(doc, "An Indian MSME lender wants to spot borrowers showing early signs of "
           "repayment stress before accounts deteriorate into serious delinquency, "
           "and to direct its collections team at the accounts that matter most.")
    p(doc, "The product serves three users:", bold=True)
    bullet(doc, "Credit Risk Analyst — monitor portfolio health and explain risk.")
    bullet(doc, "Collections Manager — prioritize and investigate collection accounts.")
    bullet(doc, "Portfolio Risk Manager — watch deterioration and validate models.")
    p(doc, "Core questions: how healthy is the book and where is stress emerging; "
           "which B1 accounts will roll to B2+ within 30 days and why; which "
           "accounts should collections work first.")
    p(doc, "The platform is a human-supervised decision-support system, built on a "
           "synthetic but behaviourally coherent portfolio. It is not a regulatory "
           "compliance system.", italic=True)

    # ---- 2 ---------------------------------------------------------------
    h1(doc, "2. System architecture overview")
    code(doc, "msme-credit-risk/\n"
              "├── app/            Streamlit dashboard (pages, components, services, styles)\n"
              "├── src/            data_generation · database · data_quality ·\n"
              "│                   feature_engineering · scorecard · models · validation ·\n"
              "│                   explainability · collections · metrics\n"
              "├── sql/            analytical SQL files\n"
              "├── data/           raw / processed / database\n"
              "├── models/         trained artefacts (scorecard, challengers, encoder)\n"
              "├── reports/        IV, coefficients, metrics, SHAP, queue, SQL results\n"
              "├── docs/           documentation\n"
              "├── tests/          pytest suite\n"
              "└── run.py          single entry point")
    p(doc, "Separation of concerns: data generation → storage (SQLite) → feature "
           "engineering → model training → inference → collections prioritization → "
           "dashboard presentation. Nothing is hardcoded into the UI.")

    # ---- 3 ---------------------------------------------------------------
    h1(doc, "3. End-to-end data flow")
    bullet(doc, "generate.py → six CSVs (borrowers, loans, monthly_snapshots, "
                "payment_history, collections_log, economic_indicators).")
    bullet(doc, "loader.py → SQLite (schema.py creates PKs/FKs/indexes).")
    bullet(doc, "build_features.py → point-in-time feature frame (270k rows).")
    bullet(doc, "target.py → primary (B1→B2+) and secondary (B0→B1+) targets + split.")
    bullet(doc, "train.py → WoE scorecard + RF/XGB challengers + PSI; saves artefacts.")
    bullet(doc, "shap_explain.py → global + per-account SHAP.")
    bullet(doc, "prioritization.py → prioritized collection queue.")
    bullet(doc, "streamlit_app.py → 7-page dashboard reading artefacts + DB.")

    # ---- 4 ---------------------------------------------------------------
    h1(doc, "4. Important architectural decisions")
    p(doc, "Fifteen decisions, in build order. (The full map lives in "
           ".rederive/map.md — keep it hidden from the learner until they derive each one.)")
    decisions = [
        ("1. Synthetic longitudinal MSME dataset (not a generic default set)",
         "Delinquency must emerge from a repayment simulation, not be a pre-assigned label.",
         "src/data_generation/repayment_engine.py"),
        ("2. Relational database", "Six related entities with referential integrity.",
         "src/database/schema.py"),
        ("3. SQLite", "Single-machine, no server, reproducible.",
         "src/database/schema.py"),
        ("4. DPD target construction", "target = 1 if next snapshot bucket is B2/B3/B4.",
         "src/feature_engineering/target.py"),
        ("5. Leakage prevention", "Point-in-time features; future info never used.",
         "src/feature_engineering/build_features.py"),
        ("6. Behavioural features", "Borrower's own repayment pattern is the signal.",
         "src/feature_engineering/build_features.py"),
        ("7. WoE and IV", "Interpretable, outlier-robust binning for the scorecard.",
         "src/scorecard/woe.py"),
        ("8. Logistic regression as primary", "Interpretable, stable, regulator-friendly.",
         "src/scorecard/scorecard_model.py"),
        ("9. RF/XGB challengers", "Honest benchmark of the interpretable model.",
         "src/models/challengers.py"),
        ("10. Chronological validation", "Predict the future from the past, not K-fold.",
         "src/config.py (SPLIT_*)"),
        ("11. AUC / Gini / KS", "Threshold-free discrimination metrics.",
         "src/validation/metrics.py"),
        ("12. PSI", "Score-drift monitoring with fixed reference bins.",
         "src/validation/psi.py"),
        ("13. SHAP", "Per-account explanation (decomposition, not causation).",
         "src/explainability/shap_explain.py"),
        ("14. Probability vs priority separation", "Priority = rules over prob + exposure + DPD + promises.",
         "src/collections/prioritization.py"),
        ("15. Streamlit structure", "Cached data service, no retraining on filter change.",
         "app/services/data_service.py"),
    ]
    for name, why, ref in decisions:
        h3(doc, name)
        p(doc, f"Why: {why}", italic=True)
        p(doc, f"Code: {ref}")

    # ---- 5 ---------------------------------------------------------------
    h1(doc, "5. Credit-risk and lending fundamentals")
    h2(doc, "What is DPD?")
    p(doc, "Days Past Due — the number of days the oldest unpaid instalment is "
           "overdue. DPD 0 means current; DPD 15 means the oldest missed payment "
           "was due 15 days ago.")
    h2(doc, "DPD buckets")
    bullet(doc, "B0 = 0 DPD · B1 = 1–30 · B2 = 31–60 · B3 = 61–90 · B4 = 90+.")
    h2(doc, "Roll rate and cure rate")
    p(doc, "Roll rate = share of an opening bucket that reaches a worse bucket next "
           "month. Cure rate = share of B1 accounts that return to B0 next month.")
    h2(doc, "NPA and the GNPA proxy")
    p(doc, "RBI's term-loan convention: interest/instalment overdue > 90 days ⇒ NPA. "
           "This project uses a simplified 90+ DPD GNPA proxy — not a full regulatory "
           "computation.")
    h2(doc, "PAR (Portfolio at Risk)")
    p(doc, "PARx = outstanding principal of accounts with DPD ≥ x ÷ total gross "
           "principal. PAR30/PAR60/PAR90 are the standard exposure-weighted views.")

    # ---- 6 ---------------------------------------------------------------
    h1(doc, "6. Statistical modelling fundamentals")
    bullet(doc, "Logistic regression: P(y=1) = 1 / (1 + e^−logit); logit = β₀ + Σβᵢxᵢ.")
    bullet(doc, "Odds ratio = e^β — the multiplicative change in odds per unit of x.")
    bullet(doc, "ROC-AUC — probability a random positive ranks above a random negative.")
    bullet(doc, "Gini = 2·AUC − 1.")
    bullet(doc, "KS = max |TPR − FPR| — maximum separation of the two distributions.")
    bullet(doc, "Brier score — mean squared error of the probability (calibration).")

    # ---- 7 ---------------------------------------------------------------
    h1(doc, "7. WoE / IV and scorecard methodology")
    p(doc, "Bin each predictor, then per bin: WoE = ln(dist_good / dist_bad). "
           "Higher WoE = safer. IV = Σ (dist_good − dist_bad) · WoE ranks association. "
           "Zero-event/zero-non-event bins are smoothed with +0.5.")
    p(doc, "IV is predictive association, not causality and not a value judgement on "
           "a feature's business usefulness.", italic=True)

    # ---- 8 ---------------------------------------------------------------
    h1(doc, "8. Logistic regression and challenger models")
    p(doc, "Primary model: logistic regression on WoE-transformed features. "
           "Scorecard points: base score 600, base odds 20:1, PDO 20; "
           "score = A − B·logit.")
    p(doc, "Challengers: Random Forest and XGBoost on one-hot features, evaluated on "
           "identical splits. Actual out-of-time results:")
    table(doc,
          ["Model", "ROC-AUC", "Gini", "KS"],
          [["Logistic scorecard", "0.697", "0.394", "0.287"],
           ["Random Forest", "0.721", "0.442", "0.333"],
           ["XGBoost", "0.675", "0.351", "0.246"]])
    p(doc, "Selection: the scorecard is chosen for interpretability/stability "
           "despite the Random Forest's higher AUC.", italic=True)

    # ---- 9 ---------------------------------------------------------------
    h1(doc, "9. Model validation and statistical metrics")
    p(doc, "Chronological split: train ≤ 2024-01-31, validation ≤ 2024-05-31, "
           "test ≤ 2024-09-30. Preprocessing fit on train only; test never tuned.")
    p(doc, "Metrics: ROC-AUC, Gini, KS, precision/recall/F1 (base-rate threshold), "
           "confusion matrix, Brier, calibration, top-decile precision/recall/lift, "
           "cumulative gains. Accuracy is reported but never the headline (imbalance).")

    # ---- 10 --------------------------------------------------------------
    h1(doc, "10. SHAP and PSI")
    p(doc, "SHAP decomposes a prediction into per-feature contributions "
           "(TreeExplainer for XGBoost, LinearExplainer for the scorecard). "
           "It is a decomposition, not causal evidence.")
    p(doc, "PSI = Σ (actual%ᵢ − expected%ᵢ)·ln(actual%ᵢ/expected%ᵢ), with fixed "
           "reference bins. Internal thresholds 0.10 / 0.25 — not regulatory.")

    # ---- 11 --------------------------------------------------------------
    h1(doc, "11. SQL and relational database design")
    p(doc, "Six tables with PKs, FKs and indexes (src/database/schema.py). "
           "Eleven SQL analyses in sql/ (exposure, bucket distribution, PAR trend, "
           "B0→B1 and B1→B2 roll rates, cure, sector/state delinquency, collection "
           "efficiency, PTP, vintage cohort).")

    # ---- 12 --------------------------------------------------------------
    h1(doc, "12. Collections prioritization logic")
    p(doc, "Priority is a business rule over the model output, not the model output. "
           "It is DPD-first and separates the three scoring problems: already-rolled "
           "accounts (B2+) are driven by DPD depth; B1 accounts use the primary "
           "roll probability (bands ≥60% Critical, ≥35% High, ≥15% Medium); B0 "
           "accounts use the secondary early-warning signal and never reach "
           "Critical/High on probability alone. Exposure ≥ ₹15 lakh or ≥2 broken "
           "promises escalate by one level. Recommended actions: manual review / "
           "follow-up / reminder / monitoring.")

    # ---- 13 --------------------------------------------------------------
    h1(doc, "13. Financial metric calculations")
    code(doc, "PARx    = Σ principal(D PD ≥ x) / Σ principal\n"
              "GNPA    = Σ total_outstanding(DPD > 90) / gross advances\n"
              "CollEff = collected(month) / contractual due(month)\n"
              "Roll    = opening bucket → worse bucket / opening bucket")
    p(doc, "All values are computed from the database; none are hardcoded.")

    # ---- 14 --------------------------------------------------------------
    h1(doc, "14. Streamlit architecture and dashboard design")
    p(doc, "Seven pages behind a persistent navy sidebar. A cached data-service "
           "layer (app/services/data_service.py) loads the DB and model artefacts "
           "once; changing a filter never retrains or reloads. Institutional "
           "banking theme in app/styles/theme.py and .streamlit/config.toml.")

    # ---- 15 --------------------------------------------------------------
    h1(doc, "15. Testing and data quality")
    p(doc, "32 pytest tests: data integrity (PK/FK/DPD/status/reproducibility), "
           "hand-calculated financial metrics, leakage checks, chronological split, "
           "WoE refit-protection, AUC/Gini/KS correctness, PSI, and application "
           "checks. Run with python run.py test.")

    # ---- 16 --------------------------------------------------------------
    h1(doc, "16. Limitations and possible improvements")
    bullet(doc, "Synthetic data — performance is not transferable to a real lender.")
    bullet(doc, "No real-lender validation; not a compliance system.")
    bullet(doc, "GNPA proxy is a simplification (90+ DPD).")
    bullet(doc, "Improvements: real-data calibration, drift alerting, MLOps serving, "
                "role-based access, fairness review.")

    # ---- 17-19 -----------------------------------------------------------
    h1(doc, "17. Technical interview questions (three levels)")
    _questions(doc)

    h1(doc, "18. Business and credit-risk interview questions")
    _business_questions(doc)

    h1(doc, "19. Difficult follow-up questions")
    _followups(doc)

    # ---- 20 --------------------------------------------------------------
    h1(doc, "20. A 2-minute interview answer")
    p(doc, "\"I built a credit-risk analytics platform for an Indian MSME lender. "
           "It has three parts. First, a reproducible synthetic portfolio — 15,000 "
           "loans over 18 months — where delinquency is generated by a repayment "
           "simulation, so the data behaves like real accounts. Second, a behavioural "
           "scorecard: I engineer point-in-time features, bin them with Weight of "
           "Evidence, and fit logistic regression to predict whether a B1 account "
           "rolls to B2 or worse within 30 days. I benchmarked it against Random "
           "Forest and XGBoost — the scorecard hit a 0.70 out-of-time AUC versus the "
           "forest's 0.72, and I chose the scorecard for interpretability. Third, a "
           "collections layer: priority is a transparent rule over probability, "
           "exposure, DPD and broken promises — never the raw probability — and it's "
           "all presented in a seven-page Streamlit dashboard. The whole thing is "
           "tested, documented, and runs with a single command.\"")

    # ---- glossary ---------------------------------------------------------
    h1(doc, "Glossary of banking and technical terms")
    _glossary(doc)

    doc.save(OUT)
    print(f"Saved {OUT}")


def _questions(doc):
    groups = [
        ("Fundamentals (Level 1)",
         ["What is DPD and how is it computed?",
          "What is a roll rate? A cure rate?",
          "What does Weight of Evidence mean?",
          "What is Information Value?",
          "What is a primary key? A foreign key?",
          "What is target leakage?",
          "What does AUC measure? What does it miss?",
          "What is the difference between accuracy and Brier score?"]),
        ("Implementation (Level 2)",
         ["How did you calculate DPD from the repayment ledger?",
          "How did you construct the 30-day target and avoid using future data?",
          "How did you compute WoE and choose the bins?",
          "How did you handle missing values and zero-event bins?",
          "How did you implement chronological validation?",
          "Why can the same borrower appear in train and test here?",
          "How does the collections priority engine decide Critical vs High?",
          "How did you implement PSI?"]),
        ("Engineering & judgement (Level 3)",
         ["Why SQLite instead of PostgreSQL?",
          "What would happen if the same borrower's future was in training?",
          "How would you detect data drift in production?",
          "Why might XGBoost have higher AUC but be an inferior operational choice?",
          "What happens if a collection interaction is recorded after the prediction date?",
          "How would you scale this to several million accounts?",
          "How would you monitor model degradation?",
          "What happens when the underlying data generator changes?"]),
    ]
    for title, qs in groups:
        h3(doc, title)
        for q in qs:
            bullet(doc, q)


def _business_questions(doc):
    for q in [
        "Why does a lender care more about a 15-DPD borrower than a 150-DPD one?",
        "Why is exposure as important as probability when prioritizing collections?",
        "What is the business meaning of PAR30 rising while PAR90 is flat?",
        "Why is a roll model different from a default model?",
        "How would you explain a scorecard to a non-technical collections manager?",
        "What would make you distrust a very high AUC on this problem?",
    ]:
        bullet(doc, q)


def _followups(doc):
    for q in [
        "You said the same borrower can appear in train and test. Is that not leakage? "
        "Defend the distinction between temporal and cross-sectional leakage.",
        "Your RF out-performs your scorecard. Why should the bank accept a weaker model?",
        "If PTP fulfilment is only ~7%, is the collections log even useful? What does "
        "a low fulfilment rate tell you about the portfolio?",
        "Your GNPA proxy uses 90+ DPD. What would break if this were a cash-credit "
        "account instead of a term loan?",
        "How do you know the model is learning real signal and not an artefact of the "
        "synthetic generator's random seed?",
    ]:
        bullet(doc, q)


def _glossary(doc):
    terms = [
        ("DPD", "Days past due — days the oldest unpaid instalment is overdue."),
        ("Bucket", "B0–B4 banding of DPD."),
        ("Roll rate", "Share of an opening bucket reaching a worse bucket next month."),
        ("Cure", "Return of a delinquent account to current (B0)."),
        ("NPA", "Non-performing asset; 90+ days overdue (simplified term-loan rule)."),
        ("PAR", "Portfolio at Risk — exposure-weighted delinquency ratio."),
        ("WoE", "Weight of Evidence — ln(dist_good / dist_bad) within a bin."),
        ("IV", "Information Value — weighted divergence ranking of a predictor."),
        ("Scorecard points", "A = 600, B = PDO/ln2, score = A − B·logit."),
        ("AUC", "Area under the ROC curve (ranking discrimination)."),
        ("Gini", "2·AUC − 1."),
        ("KS", "Max separation of cumulative event/non-event distributions."),
        ("Brier", "Mean squared error of predicted probabilities."),
        ("PSI", "Population Stability Index (score-distribution drift)."),
        ("SHAP", "Per-feature decomposition of a prediction."),
        ("FIFO", "First-in-first-out payment allocation to oldest arrears."),
        ("EMI", "Equated monthly instalment."),
        ("PTP", "Promise to pay."),
        ("Leakage", "Using information unavailable at prediction time."),
        ("Out-of-time test", "Evaluation on the latest period never used in training."),
    ]
    table(doc, ["Term", "Definition"], terms)


if __name__ == "__main__":
    build()

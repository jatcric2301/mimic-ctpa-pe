# CTPA reporting audit: RV strain, RV/LV ratio and coronary calcification (MIMIC-IV-Ext-PE)

Analysis code and text-coding rules for two studies of 1,534 CT pulmonary angiography (CTPA) reports
positive for acute pulmonary embolism, drawn from MIMIC-IV-Ext-PE (physician-adjudicated PE labels for CTPA reports in MIMIC-IV-Note v2.2;
examinations 2008–2019):

1. **Documentation of right ventricular strain and the RV/LV ratio in 1,534 CT pulmonary angiography reports of acute pulmonary embolism**
2. **Incidental coronary artery calcification reporting in CTPA reports of acute pulmonary embolism**

The coding rules are described in [`CODEBOOK.md`](CODEBOOK.md).

## Data access (not included)

This repository contains **no patient data or report text**. You need credentialed PhysioNet access to:

- MIMIC-IV-Ext-PE v1.0.0 — https://doi.org/10.13026/5qq1-zv65
- MIMIC-IV v3.1 — https://doi.org/10.13026/kpb9-mt58 (patients and ED/hospital admissions for linkage)
- MIMIC-IV-Note v2.2 — https://doi.org/10.13026/1n74-ne17 (report text)

The scripts expect a study registry with one CTPA report per patient and these columns:
`note_id, subject_id, text, charttime, Type_of_PE, ed_link_status, gender, anchor_age, anchor_year, dod, index_dx_cancer`.
The registry was built by selecting, for each patient, the first dated MIMIC-IV-Ext-PE report labelled
positive for acute PE (label Acute or Subsegmental; Chronic, Equivocal and Negative excluded), linked to MIMIC-IV-Note text, the patients table
and ED/hospital admissions. `.numbers`, `.xlsx`, `.csv` and `.parquet` are accepted.

## Install

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

Tested with Python 3.13, pandas 2.x, statsmodels 0.14.

## Run

```bash
./run_all.sh path/to/registry.numbers
# or step by step:
python scripts/01_code_reports.py path/to/registry.numbers   # -> private/coded.parquet (patient-level, git-ignored)
python scripts/02_analysis_rv.py                             # -> outputs/rv/*.csv
python scripts/03_analysis_cac.py                            # -> outputs/cac/*.csv
python scripts/08_figures_cac.py                             # -> outputs/figures/Figure_1, Figure_2 (.png, .tif)
```

Outputs in `outputs/` are aggregate tables only.

| Script | Produces |
|---|---|
| `02_analysis_rv.py` | Table 1 (cohort), Table 2 (overall RV statement), Table 3 (ratio categories and CT signs), Table 4 (documentation models), echo sensitivity analysis, 30-day mortality (missing-indicator and complete-case) |
| `03_analysis_cac.py` | Table 1 (cohort), Table 2 (CAC status and description, primary and broad definitions), documentation by age band and sex, Table 3 (documentation models, primary and broad) |
| `08_figures_cac.py` | Figure 1 (study flowchart), Figure 2 (documentation by age and sex) |

**Age covariate.** The RV documentation model uses `anchor_age` (default in `02_analysis_rv.py`). The CAC
documentation model uses age at CTPA (`age_at_ctpa`, default in `03_analysis_cac.py`). Mortality models (RV study
only) use `age_at_ctpa`. The CAC manuscript contains no mortality analysis.

**CAC rules.** `ctpa_audit/cac.py` holds the final rules used in the CAC manuscript (explicit-calcification
primary definition, broad sensitivity definition, clause-level negation, standard grades separated from extent
wording, whole-report management search). Running the pipeline on the study registry reproduces the manuscript:
318/1534 reports documenting CAC (broad 334), standard grade 148/318, impression 32/318.

## Validation workflow

```bash
# draw a blinded sample (seeds as in the manuscript) excluding the development sample
python scripts/04_build_validation_workbook.py path/to/registry.numbers \
    --exclude private/development_note_ids.txt --outdir private/validation
# send private/validation/REVIEWER.xlsx to the reviewer; paste their answers into MASTER.xlsx, then:
python scripts/05_validation_agreement.py private/validation/MASTER.xlsx
```

With the manuscript seeds and development-sample exclusion list, step 1 reproduces the published
validation sample exactly. For the CAC sheet, step 2 recomputes the automated codes from the report text with the
final rules.

CAC enriched blinded review:

```bash
python scripts/06_build_enriched_review.py path/to/registry.numbers \
    --exclude private/validation/sample_note_ids.csv --outdir private/enriched
# send private/enriched/FORM_blinded.xlsx to the reviewer (keep KEY.xlsx); when returned:
python scripts/07_enriched_agreement.py private/enriched/FORM_completed.xlsx private/enriched/KEY.xlsx
```

Excluding the 200 reports of the two random validation samples reproduces the published 126-report sample exactly. Workbooks contain report text: keep them in `private/` and share only with
credentialed users.

## Repository layout

```
ctpa_audit/        coding rules and helpers
  rv.py            RV statement, CT signs, RV/LV ratio categories
  cac.py           coronary calcification status, grading, impression, risk wording
  text.py          normalisation, sentence splitting, sections, report-format proxy
  variables.py     covariates and mortality outcomes
  stats.py         Wilson CIs, logistic ORs, kappa with bootstrap CI
scripts/           01–08 pipeline
CODEBOOK.md        full coding rules
private/           git-ignored; patient-level files only
outputs/           aggregate tables
```

## Data protection

Do not commit or upload anything in `private/`, any registry file, workbook or report text. The
`.gitignore` excludes these. MIMIC data may only be processed by online services under PhysioNet's
policy on large language models and online services.

## Use of AI

Claude (Anthropic) was used solely to assist in writing the code used to generate the figures. The authors reviewed and checked the figure-generation code. Reference-standard coding was done manually by a resident physician (J.N.) without AI assistance.

## Citation

Please cite the manuscripts (details to be added on publication), MIMIC-IV-Ext-PE, MIMIC-IV and PhysioNet.

## Licence

Released under the MIT License; see [`LICENSE`](LICENSE). The licence covers the code and documentation only, not MIMIC data.

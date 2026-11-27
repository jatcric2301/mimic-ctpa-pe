# Codebook: RV strain and coronary artery calcification documentation in CTPA reports

All rules are implemented as Python regular expressions in `ctpa_audit/rv.py` and `ctpa_audit/cac.py`.
Unless stated otherwise, rules run case-insensitively on **normalised** report text: line breaks and repeated
spaces are collapsed to single spaces so sentences split across lines are read whole. Sentences are split at
`.` or `;` followed by whitespace.

## 1. Overall RV strain statement (`rv_statement`)

A *qualifying sentence* names right heart, right-sided heart or RV strain, dysfunction or overload
(pattern `STRAIN`). Sentences that only request an assessment (for example the indication, "eval for PE,
right heart strain") are ignored unless they also report a finding.

Each qualifying sentence is classified using the text **before** the strain term:

| Level | Rule | Example |
|---|---|---|
| Absent | A negation (no, without, negative for, not, absent, resolved) anywhere earlier in the sentence | "No right heart strain"; "no septal flattening to suggest right heart strain" |
| Hedged | "no definite / without definite" before the term; **or** a hedge within 90 characters before the term (possible, probable, equivocal, questionable, subtle, suggest-, may, might, could, can be seen, cannot, concern-, worrisome, suspect-, suspicious, likely, difficult); **or** the sentence recommends echocardiography to assess/evaluate/further evaluate strain | "concerning for right heart strain"; "no definite evidence of right heart strain" |
| Present | Any other qualifying sentence | "findings of right heart strain" |

Report level: **present > hedged > absent**. A report with no qualifying sentence is coded **none**
(no explicit overall statement).

*Sensitivity analysis* (`rv_statement_echo_sensitivity`): sentences whose only qualifier is an
echocardiography recommendation are treated as no statement.

`rv_statement_in_impression`: a qualifying strain term appears in the IMPRESSION section.

## 2. RV/LV ratio (`ratio_category`, mutually exclusive)

1. If any sentence contains a ratio term (`RATIO_TERM`: RV/LV, RV:LV, RV-to-LV, right-to-left ventricular
   ratio, "ratio" within 40 characters of "ventric-"), the first number after the ratio term in each such
   sentence is examined (image references such as "(2:72)" are skipped):
   - **threshold**: preceded by greater/less/more than, over, under, above, below, >, <, ≥, ≤, at least,
     or written as a range (e.g. 0.9–1)
   - **exact**: any other number, including "1:1"
   - **named_no_number**: ratio term with no number ("increased RV to LV ratio")
   - If any sentence gives an exact value the report is *exact*; otherwise *threshold* if any threshold.
2. Otherwise **diameters_only**: both an RV and an LV diameter/dimension/measurement in cm or mm.
3. Otherwise **qualitative_only**: RV described as larger than / greater than / equal to the LV.
4. Otherwise **none**.

`ratio_numerical` = exact or threshold.

**Verification.** All reports in categories 1–3 (n = 22) were read in full by a resident physician (J.N.).
All 1,534 reports were also searched for ratio terms near digits, "x:1" notation and RV/LV diameter
measurements; the only additional report found was the diameters_only case.

## 3. Other RV CT signs

| Variable | Rule |
|---|---|
| `sign_rv_size` | "right ventricle"/RV within 60 characters of enlarg-, dilat-, size, prominen-, larger, normal, not enlarged (or the reverse order within 30) |
| `sign_septum` | interventricular/intraventricular septum, or septal flattening/bowing/straightening/deviation/displacement; "septum" not preceded by interlobular or alveolar |
| `sign_ivc_reflux` | reflux within 40 characters of IVC / inferior vena cava / hepatic vein (raw text) |
| `any_ct_sign` | any ratio-related category, RV size, septum or IVC reflux |
| `neither_statement_nor_sign` | `rv_statement == none` and no CT sign |

## 4. Coronary artery calcification (`ctpa_audit/cac.py`, final version)

Revised after external review: the primary endpoint now requires explicit calcification wording, grades are
separated from extent wording, negation is judged per clause, and management wording is also searched across
the whole report.

**Pre-processing.** Line breaks are collapsed and the examination title (which contains "NON-CORONARY") is
removed. Sentences are split at `.` or `;`, before numbered impression items and before upper-case section headings.

**Coronary term.** coronary, LAD, left anterior descending, circumflex, LCx, RCA, left main (not followed by
pulmonary, bronch-, stem, mainstem or lobar).

**Definitions.**

| Definition | CAC sentence contains a coronary term and… | Columns |
|---|---|---|
| Primary | calcification wording: calcification, calcified, calcific, calcium | `cac_*` |
| Broad (sensitivity analysis) | calcification wording, **or** atherosclerosis/atherosclerotic, plaque, "disease" | `cac_broad_*` |

**Status** is judged within the clause that carries the coronary term. Clause boundaries: but, however,
although, whereas, while; semicolons; a comma before no/none/without/not; "and" before "(there is/are) no".

| Level | Rule (within the clause) |
|---|---|
| Uncertain | possible, possibly, questionable, may, equivocal, cannot be excluded, query, suspected, probable |
| Explicitly absent | no, without, none, no significant, not apparent, negative for, absence of; or not/none followed within two words by seen/apparent/identified/present/demonstrated/visualised/evident |
| Present | any other CAC clause |

Report level: present > uncertain > explicitly absent > none. Aortic or valvular calcification alone does not count.

**Description (reports with CAC present; mutually exclusive, in order of precedence).**

| `cac_descriptor` | Words in a present CAC sentence |
|---|---|
| `standard_grade` | minimal or mild, moderate, severe (SCCT/STR and BSCI/BSCCT/BSTI scale; minimal counted as mild; lowest grade recorded in `cac_grade_word`) |
| `other_severity_only` | extensive, dense, heavy, marked, significant, prominent, advanced, substantial |
| `extent_only` | diffuse, scattered, focal, punctate, multifocal, throughout, single-/two-/three-/multivessel |
| `none` | none of the above |

`cac_graded_old_wordlist` reproduces the pre-revision combined word list for comparison only.

**Impression.** `cac_in_impression`: non-negated coronary calcification or coronary disease wording (broad
wording) in the section after "IMPRESSION:"; `cac_in_impression_calc`: calcification wording only.
`cac_has_impression` flags reports with an impression section.

**Management wording.** cardiovascular or cardiac risk, risk factor(s), risk stratification, statin, calcium
score/scoring, Agatston, cardiology/cardiologist, clinical correlation for coronary, primary prevention, further
evaluation of the coronary arteries, outpatient cardiac/coronary evaluation.
- `cac_risk_adjacent`: in the CAC sentence or the next sentence.
- `cac_risk_keyword_anywhere`: anywhere in the report. Every hit is written with context to
  `private/cac_management_hits_to_read.csv` and must be read; the manuscript counts only hits that refer to the
  coronary finding (none did: the 7 hits concerned pulmonary nodule follow-up or other matters).

## 5. Covariates and outcomes (`ctpa_audit/variables.py`)

| Variable | Definition |
|---|---|
| `structured_heading` | report contains the heading "HEART AND VASCULATURE:" (report-format proxy, not confirmed template use) |
| `noncontrast_series` | report text contains W&W/O, WANDW/O, with and without, without and with, non-contrast, unenhanced, prior to and following, or before and after (the) administration/intravenous |
| `subsegmental` | registry label Type_of_PE = Subsegmental (acute PE confined to subsegmental arteries) |
| `ed_linked` | CTPA during a linked ED stay |
| `anchor_age` | MIMIC age in the patient's anchor year (ages > 89 recorded as 91) |
| `age_at_ctpa` | anchor_age + (CTPA report year − anchor_year); age covariate in the CAC analysis |
| `cancer`, `cancer_missing` | registry flag `index_dx_cancer`: any of the following diagnosis codes recorded at the index hospital admission (MIMIC-IV `hosp.diagnoses_icd`) — ICD-9-CM 140–208 (malignant neoplasms) or V10 (personal history of malignant neoplasm); ICD-10-CM C00–C96 (malignant neoplasms) or Z85 (personal history of malignant neoplasm). This definition reproduces the registry flag exactly (500 positive, 801 negative admissions); 130 of the 500 positives had a personal-history code only. Missing for 233 patients without a linked admission, handled with a missing indicator |
| `death_30d`, `death_1y` | MIMIC `dod` between −1 and 30 (or 365) days after the CTPA report timestamp; −1 allowed because `dod` has no time; patients with death recorded > 1 day before the CTPA (`death_before_ctpa`, n = 1) are excluded from mortality models |

## 6. Validation

- Development sample: 150 reports (100 random, 50 enriched for strain statements and CT signs), manually coded by a resident physician (J.N.) blinded to the automated codes; rules were revised after reviewing discrepancies between manual and automated coding.
- Held-out sample: 100 random reports per study, excluding the development sample (seeds 20261123 and 20261124), manually coded by J.N. blinded to the automated codes. A consultant radiologist (V.B.) gave general advice on interpretation queries; J.N. made all final coding decisions. All manual coding was performed by one reviewer, so agreement between human reviewers could not be assessed.
- CAC held-out sample: `05_validation_agreement.py` recomputes the automated CAC codes from the report text with the final rules and compares them with the reviewer's original blinded answers (one discordant report was recoded by the reviewer on unblinded recheck; the manuscript reports the blinded result).
- CAC enriched blinded review: 126 reports excluding both random validation samples, stratified by automated category (`06_build_enriched_review.py`, seed 20261127), coded by J.N. blinded to automated codes and stratum; agreement from `07_enriched_agreement.py`.
- Agreement: percent agreement with Wilson 95% CI; Cohen's kappa with bootstrap 95% CI (2,000 resamples, seed 1).

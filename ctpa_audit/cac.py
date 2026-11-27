"""Coronary artery calcification (CAC) documentation rules (final version, revised after external review).

Primary definition  : explicit calcification wording (calcification, calcified, calcific, calcium) in the same
                      clause or sentence as a coronary term.
Broad definition    : additionally counts coronary atherosclerosis, plaque or "disease" without calcification
                      wording (sensitivity analysis).
Status is judged within the clause that carries the coronary term, so a negation elsewhere in the sentence
("coronary calcification, but no pericardial effusion") is not applied to the coronary finding.
Descriptive wording is split into a standard grade (minimal/mild, moderate, severe), other severity wording
and extent/distribution wording. See CODEBOOK.md section 4.
"""
import re

COR = (r"(?:coronar\w*|\bLAD\b|left anterior descending|circumflex|\bLCx\b|\bRCA\b"
       r"|left main(?!\s*(?:pulmonary|bronch|stem|mainstem|lobar)))")
CALC = r"(?:calcif\w*|calcium|calcific)"
BROAD_EXTRA = r"(?:atheroscleros\w*|atherosclerotic|plaque\w*|disease)"
NEG = r"(?:\bno\b|\bwithout\b|no significant|not apparent|\bnegative for\b|\bnone\b|absence of)"
POSTNEG = r"\b(?:not|none)\s+(?:\w+\s+){0,2}(?:seen|apparent|identified|present|demonstrated|visuali[sz]ed|evident)"
HEDGE = (r"(?:possible|possibly|questionable|\bmay\b|equivocal|cannot be excluded|\bquery\b|suspected|probable"
         r"|\?\s*(?:coronar|calcif))")
CLAUSE_SPLIT = (r",?\s+(?:but|however|although|whereas|while)\b|;|,\s+(?=(?:no|none|without|not)\b)"
                r"|\s+and\s+(?=(?:there (?:is|are) )?no\b)")
GRADE_STD = ("minimal", "mild", "moderate", "severe")          # minimal counted as mild
NONSTD = ("extensive", "dense", "heavy", "marked", "significant", "prominent", "advanced", "substantial")
EXTENT = ("diffuse", "scattered", "three-vessel", "three vessel", "3-vessel", "multivessel", "multi-vessel",
          "two-vessel", "single-vessel", "focal", "multifocal", "throughout", "punctate")
OLD_GRADE_WORDS = ("minimal", "mild", "moderate", "severe", "dense", "extensive", "heavy", "marked", "diffuse",
                   "significant", "scattered", "prominent", "three-vessel", "multivessel")   # pre-revision list
RISK = (r"(?:cardiovascular risk|cardiac risk|risk[- ]factor|risk stratification|statin|calcium scor\w*|agatston"
        r"|cardiology|cardiologist|clinical correlation for coronary|primary prevention"
        r"|further evaluation of (?:the )?coronar\w*|outpatient (?:cardiac|coronary))")

STATUS_LEVELS = ["present", "uncertain", "explicitly_absent", "none"]


def clean(text):
    """Collapse whitespace and remove the examination title (which contains 'NON-CORONARY')."""
    t = re.sub(r"\s*\n\s*", " ", text or "")
    t = re.sub(r"^(?:EXAMINATION|EXAM|EXM)\s*:.*?(?=(?:INDICATION|HISTORY|CLINICAL|TECHNIQUE|COMPARISON)\s*:)", "", t, flags=re.I)
    return re.sub(r"NON-?CORONARY", "", t, flags=re.I)


def sentences(t):
    """Split at '.'/';', before numbered impression items and before upper-case section headings."""
    return [s for s in re.split(r"(?<=[.;])\s+|\s+(?=\d+\.\s{1,3}[A-Z])|\s+(?=[A-Z][A-Z /&]{3,}:)", t) if s.strip()]


def impression_text(t):
    m = re.search(r"IMPRESSION\s*:(.*)$", t, flags=re.I | re.S)
    return m.group(1) if m else ""


def is_cac(s, broad):
    if not re.search(COR, s, re.I):
        return False
    return bool(re.search(CALC, s, re.I) or (broad and re.search(BROAD_EXTRA, s, re.I)))


def classify(sent, broad):
    """Status of one CAC sentence, judged within the clause carrying the coronary term."""
    out = []
    for c in re.split(CLAUSE_SPLIT, sent, flags=re.I):
        if not is_cac(c, broad):
            continue
        if re.search(HEDGE, c, re.I):
            out.append("uncertain")
        elif re.search(NEG, c, re.I) or re.search(POSTNEG, c, re.I):
            out.append("explicitly_absent")
        else:
            out.append("present")
    if not out:  # coronary and calcification terms in different clauses: judge the whole sentence
        out.append("uncertain" if re.search(HEDGE, sent, re.I) else
                   "explicitly_absent" if re.search(NEG, sent, re.I) else "present")
    for level in STATUS_LEVELS:
        if level in out:
            return level


def _has(words, low):
    return any(re.search(r"\b" + re.escape(w) + r"\b", low) for w in words)


def code_report(raw_text, broad=False):
    """Code one report. broad=False gives the primary (explicit calcification) definition."""
    t = clean(raw_text)
    ss = sentences(t)
    idx = [i for i, s in enumerate(ss) if is_cac(s, broad)]
    r = {"status": "none", "reported": False, "grade_std": False, "grade_word": None, "nonstd": False,
         "extent": False, "descriptor": "not_applicable", "graded_old_wordlist": False,
         "in_impression": False, "in_impression_calc": False, "risk_adjacent": False, "risk_keyword_anywhere": False}
    if not idx:
        return r
    flags = [classify(ss[i], broad) for i in idx]
    r["status"] = next(l for l in STATUS_LEVELS if l in flags)
    r["reported"] = r["status"] == "present"
    if not r["reported"]:
        return r
    low = " ".join(ss[i] for i, f in zip(idx, flags) if f == "present").lower()
    std = [w for w in GRADE_STD if re.search(r"\b" + w + r"\b", low)]
    r.update(grade_std=bool(std), grade_word=("mild" if std and std[0] == "minimal" else (std[0] if std else None)),
             nonstd=_has(NONSTD, low), extent=_has(EXTENT, low), graded_old_wordlist=_has(OLD_GRADE_WORDS, low))
    r["descriptor"] = ("standard_grade" if r["grade_std"] else "other_severity_only" if r["nonstd"]
                       else "extent_only" if r["extent"] else "none")
    imp = sentences(impression_text(t))
    r["in_impression"] = any(is_cac(s, True) and classify(s, True) == "present" for s in imp)      # any coronary wording
    r["in_impression_calc"] = any(is_cac(s, False) and classify(s, False) == "present" for s in imp)
    adj = " ".join(ss[i] + " " + (ss[i + 1] if i + 1 < len(ss) else "") for i in idx)
    r["risk_adjacent"] = bool(re.search(RISK, adj, re.I))
    r["risk_keyword_anywhere"] = bool(re.search(RISK, t, re.I))   # every hit must be read: see 03_analysis_cac.py
    return r


def code_report_both(raw_text):
    """Columns for the coded file: cac_* (primary) and cac_broad_* (sensitivity)."""
    p = {f"cac_{k}": v for k, v in code_report(raw_text, broad=False).items()}
    b = {f"cac_broad_{k}": v for k, v in code_report(raw_text, broad=True).items()}
    return {**p, **b}


def risk_hits(raw_text, width=150):
    """Context snippets for every management-term hit in the full report (for manual reading)."""
    t = clean(raw_text)
    return [t[max(0, m.start() - width):m.end() + width] for m in re.finditer(RISK, t, re.I)]

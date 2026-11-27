"""Right ventricular (RV) strain documentation rules (final version used in the manuscript).

All patterns are applied case-insensitively to normalised text (see text.normalise),
except where stated.
"""
import re
from .text import normalise, sentences, impression

# --- Overall RV strain statement -------------------------------------------------
STRAIN = (r"(right[- ](?:sided )?(?:heart|ventricular) (?:strain|dysfunction|overload)"
          r"|\bRV (?:strain|dysfunction)|signs of heart strain|\bheart strain)")
NEGATION = r"\b(no|without|negative for|not|absent|resolved)\b"
HEDGE = (r"(possibl\w*|probabl\w*|equivocal|questionabl\w*|subtle|suggest\w*|may|might|could"
         r"|can be seen|cannot|concern\w*|worrisome|suspect\w*|suspicious|likely|difficult)")
ASSESSMENT_REQUEST = r"(eval\w*|assess\w*|rule out|r/o)\s+(?:for\s+)?(?:\w+\s+){0,3}?" + STRAIN
ECHO = r"echocardiogra\w*"
ECHO_VERB = r"(assess|evaluat|further)"

STATEMENT_LEVELS = ["present", "hedged", "absent", "none"]


def rv_statement(raw_text, echo_counts_as_hedge=True):
    """Classify the report-level overall RV strain statement.

    Returns 'present', 'hedged', 'absent' or 'none' (no explicit overall statement).
    With echo_counts_as_hedge=False (sensitivity analysis), a sentence whose only
    qualifier is an echocardiography recommendation is treated as no statement.
    """
    text = normalise(raw_text)
    sents = [s for s in sentences(text) if re.search(STRAIN, s, re.I)]
    # ignore pure requests for assessment (e.g. the indication), unless the sentence also reports a finding
    sents = [s for s in sents if not re.search(ASSESSMENT_REQUEST, s, re.I) or re.search(r"(is|are|of|with)\s", s)]
    labels = []
    for s in sents:
        m = re.search(STRAIN, s, re.I)
        before = s[:m.start()]
        if re.search(NEGATION, before, re.I):
            labels.append("hedged" if re.search(r"no definite|without definite", before, re.I) else "absent")
        elif re.search(HEDGE, before[-90:], re.I):
            labels.append("hedged")
        elif re.search(ECHO, s, re.I) and re.search(ECHO_VERB, s, re.I):
            labels.append("hedged" if echo_counts_as_hedge else "echo_only")
        else:
            labels.append("present")
    for level in ["present", "hedged", "echo_only", "absent"]:   # precedence
        if level in labels:
            return "none" if level == "echo_only" else level
    return "none"


def rv_statement_in_impression(raw_text):
    return bool(re.search(STRAIN, normalise(impression(raw_text)), re.I))

# --- Individual CT signs -------------------------------------------------------
RV_SIZE = (r"(right ventric\w*|\bRV\b)[^.]{0,60}(enlarg|dilat|size|prominen|larger|normal|not enlarged)"
           r"|(enlarg|dilat|prominen)\w*[^.]{0,30}(right ventric\w*|\bRV\b)")
SEPTUM = (r"(?:inter|intra)ventricular sept\w*|septal (?:flatten|bow|straight|deviat|displac)\w*"
          r"|(?<!interlobular )(?<!alveolar )septum")
IVC_REFLUX = (r"(reflux[^.]{0,40}(?:IVC|inferior vena cava|hepatic vein)"
              r"|(?:IVC|inferior vena cava|hepatic vein)\w*[^.]{0,40}reflux)")

def rv_size(raw_text):   return bool(re.search(RV_SIZE, normalise(raw_text), re.I))
def septum(raw_text):    return bool(re.search(SEPTUM, normalise(raw_text), re.I))
def ivc_reflux(raw_text): return bool(re.search(IVC_REFLUX, raw_text or "", re.I))  # raw text, as in the analysis

# --- RV/LV ratio categories ----------------------------------------------------
RATIO_TERM = (r"(RV\s*[/:]\s*LV|RV[- ]to[- ]LV|right[- ]ventric\w*[- ]to[- ]left[- ]ventric\w*"
              r"|(?:right|RV)\s*/\s*(?:left|LV)\s*ventric\w*\s*ratio|\bratio\b[^.]{0,40}ventric|ventric\w*[^.]{0,40}\bratio\b)")
QUALITATIVE = (r"(right ventric\w*[^.]{0,60}(?:larger|greater|bigger|exceeds|equal)[^.]{0,30}(?:left|LV)"
               r"|\bRV\b[^.]{0,40}(?:larger|greater|>)[^.]{0,20}\bLV\b)")
NUMBER = r"\d+(?:\.\d+)?(?:\s*:\s*\d+(?:\.\d+)?)?"
THRESHOLD_WORD = r"(greater than|less than|more than|over|under|above|below|>|<|≥|≤|at least)\s*$"
RANGE = r"\d+(?:\.\d+)?\s*[-–]\s*\d+(?:\.\d+)?"
RV_DIAM = r"(right ventric\w*|\bRV\b)[^.]{0,40}(diameter|dimension|measur\w*)[^.]{0,30}\d+(\.\d+)?\s*(cm|mm)"
LV_DIAM = r"(left ventric\w*|\bLV\b)[^.]{0,40}(diameter|dimension|measur\w*)[^.]{0,30}\d+(\.\d+)?\s*(cm|mm)"

RATIO_CATEGORIES = ["exact", "threshold", "named_no_number", "diameters_only", "qualitative_only", "none"]


def ratio_category(raw_text):
    """Mutually exclusive RV/LV ratio documentation category (see CODEBOOK.md)."""
    text = normalise(raw_text)
    ratio_sents = [s for s in sentences(text) if re.search(RATIO_TERM, s, re.I)]
    if ratio_sents:
        exact = threshold = False
        for s in ratio_sents:
            after = s[re.search(RATIO_TERM, s, re.I).start():]
            for m in re.finditer(NUMBER, after):
                if re.search(r"\(\s*\d+\s*:\s*\d+", after[max(0, m.start()-2):m.end()+1]):  # image reference "(2:72)"
                    continue
                before = after[:m.start()]
                if re.match(RANGE, after[m.start():]) or re.search(THRESHOLD_WORD, before, re.I):
                    threshold = True
                else:
                    exact = True
                break
        if exact:
            return "exact"
        if threshold:
            return "threshold"
        return "named_no_number"
    if re.search(RV_DIAM, text, re.I) and re.search(LV_DIAM, text, re.I):
        return "diameters_only"
    if re.search(QUALITATIVE, text, re.I):
        return "qualitative_only"
    return "none"


def code_report(raw_text):
    """All RV variables for one report."""
    cat = ratio_category(raw_text)
    d = {
        "rv_statement": rv_statement(raw_text),
        "rv_statement_echo_sensitivity": rv_statement(raw_text, echo_counts_as_hedge=False),
        "rv_statement_in_impression": rv_statement_in_impression(raw_text),
        "ratio_category": cat,
        "ratio_numerical": cat in ("exact", "threshold"),
        "ratio_related": cat != "none",
        "sign_rv_size": rv_size(raw_text),
        "sign_septum": septum(raw_text),
        "sign_ivc_reflux": ivc_reflux(raw_text),
    }
    d["any_ct_sign"] = d["ratio_related"] or d["sign_rv_size"] or d["sign_septum"] or d["sign_ivc_reflux"]
    d["no_statement"] = d["rv_statement"] == "none"
    d["neither_statement_nor_sign"] = d["no_statement"] and not d["any_ct_sign"]
    return d

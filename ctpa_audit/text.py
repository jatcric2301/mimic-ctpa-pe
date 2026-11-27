"""Text helpers: whitespace normalisation, sentence splitting and report sections."""
import re

def normalise(text):
    """Collapse line breaks and repeated spaces so sentences split across lines are read whole."""
    return re.sub(r"\s+", " ", text or "")

def sentences(text):
    """Split normalised text into sentences at '.' or ';' followed by whitespace."""
    return re.split(r"(?<=[.;])\s+", text)

_END = r"(?=^\s*(?:IMPRESSION|NOTIFICATION|RECOMMENDATION\S*|CONCLUSION|DOSE)\s*:|\Z)"

def section(raw_text, name):
    """Return the body of a headed section (e.g. 'IMPRESSION', 'FINDINGS') from the raw report, or ''."""
    m = re.search(rf"^\s*{name}\s*:(.*?){_END}", raw_text or "", re.S | re.M)
    return m.group(1).strip() if m else ""

def impression(raw_text):
    return section(raw_text, "IMPRESSION")

def has_structured_heading(raw_text):
    """Report-format proxy: institutional organ-system heading 'HEART AND VASCULATURE:'."""
    return bool(re.search(r"^\s*HEART AND VASCULATURE\s*:", raw_text or "", re.M))

NONCONTRAST = (r"W(?:AND|&)W/O|WITH AND WITHOUT|WITHOUT AND WITH|non-?contrast|prior to and following"
               r"|before and after (?:the )?(?:administration|intravenous)|unenhanced")

def has_noncontrast_series(raw_text):
    """Examination included a non-contrast acquisition (from title or technique wording)."""
    return bool(re.search(NONCONTRAST, normalise(raw_text), re.I))

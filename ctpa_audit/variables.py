"""Derived covariates and outcomes."""
import numpy as np
import pandas as pd
from .text import has_structured_heading, has_noncontrast_series


def add_covariates(df):
    df = df.copy()
    df["female"] = (df.gender == "F").astype(int)
    df["subsegmental"] = (df.Type_of_PE == "Subsegmental").astype(int)
    df["ed_linked"] = (df.ed_link_status == "linked_during_ed_stay").astype(int)
    df["structured_heading"] = df.text.map(has_structured_heading).astype(int)
    df["noncontrast_series"] = df.text.map(has_noncontrast_series).astype(int)
    df["anchor_age"] = pd.to_numeric(df.anchor_age)
    ct = pd.to_datetime(df.charttime, errors="coerce")
    # MIMIC shifts dates per patient; the interval since the anchor year is preserved.
    df["age_at_ctpa"] = df.anchor_age + (ct.dt.year - pd.to_numeric(df.anchor_year))
    cancer = pd.to_numeric(df.index_dx_cancer, errors="coerce")
    df["cancer_missing"] = cancer.isna().astype(int)        # no linked hospital admission
    df["cancer"] = cancer.fillna(0).astype(int)             # missing-indicator method
    return df


def add_mortality(df):
    """Deaths from MIMIC dod (date only). Time zero = CTPA report timestamp.
    Deaths dated the day before the timestamp (-1 day) are counted (date-only recording);
    patients with death recorded >1 day before the CTPA are flagged for exclusion."""
    df = df.copy()
    dod = pd.to_datetime(df.dod, errors="coerce")
    ct = pd.to_datetime(df.charttime, errors="coerce")
    days = (dod - ct).dt.days
    df["death_before_ctpa"] = (days < -1).fillna(False)
    df["death_30d"] = ((days >= -1) & (days <= 30)).astype(int)
    df["death_1y"] = ((days >= -1) & (days <= 365)).astype(int)
    return df

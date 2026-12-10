"""Non-repeat driver groups (owner decision 2026-12-04): experience_failure | fulfilment_failure | nothing_went_wrong |
price (constraint) | other. Re-aggregation of stored labels; no LLM calls.

Reports, per source and ALL, the % of labelled (current, counted-label) items with any code in each group, plus the
nothing_went_wrong rate among items with positive / neutral / mixed valence. For Haiku-labelled groups that were
calibrated (Play n=123, YouTube non-brand n=62, YouTube brand n=12) it adds a calibrated ESTIMATE = raw rate x
(Sonnet/Haiku factor for that group, measured on the same calibration items). Raw numbers stay the reported figures.

CLI:  python -m engine.driver_groups
"""

from __future__ import annotations

import sys

import duckdb
import pandas as pd

from engine.collectors.base import set_source_meta
from engine.label import load_codebook

GROUP_ORDER = ["experience_failure", "fulfilment_failure", "nothing_went_wrong", "price", "other"]
OPEN_VALENCE = ("positive", "neutral", "mixed")
MIN_CALIBRATION_N = 30   # factors from fewer calibration items are shown but flagged as unreliable


def _row_group(source: str, query_set: str | None) -> str:
    if source == "youtube":
        return "youtube_non_brand" if query_set == "non_brand" else "youtube_brand"
    return source


def counted_labels(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    df = con.execute(
        """SELECT i.item_id, i.source, i.query_set, l.model, l.experience_valence AS valence, l.non_repeat_drivers AS nr
           FROM items i JOIN labels l ON l.item_id = i.item_id AND l.model = i.label_model
           WHERE i.label_sample IS NOT NULL AND i.drop_reason IS NULL AND i.period = 'current'""").df()
    df["nr"] = df["nr"].map(lambda v: set(v) if v is not None else set())
    df["row_group"] = [_row_group(s, q) for s, q in zip(df["source"], df["query_set"])]
    return df


def calibration_factors(con: duckdb.DuckDBPyConnection, groups: dict[str, list[str]], haiku: str, sonnet: str,
                        pv: str) -> pd.DataFrame:
    pairs = con.execute(
        """SELECT i.source, i.query_set, h.experience_valence AS h_val, h.non_repeat_drivers AS h_nr,
                  s.non_repeat_drivers AS s_nr
           FROM calibration_items c JOIN items i USING (item_id)
           JOIN labels h ON h.item_id = i.item_id AND h.model = ? AND h.prompt_version = ?
           JOIN labels s ON s.item_id = i.item_id AND s.model = ? AND s.prompt_version = ?""",
        [haiku, pv, sonnet, pv]).df()
    pairs["row_group"] = [_row_group(s, q) for s, q in zip(pairs["source"], pairs["query_set"])]
    rows = []
    for rg, g in pairs.groupby("row_group"):
        for subset, sub in (("all", g), ("open_valence", g[g["h_val"].isin(OPEN_VALENCE)])):
            for grp in GROUP_ORDER:
                codes = set(groups.get(grp, []))
                hk = int(sum(bool(set(v if v is not None else []) & codes) for v in sub["h_nr"]))
                sk = int(sum(bool(set(v if v is not None else []) & codes) for v in sub["s_nr"]))
                rows.append({"row_group": rg, "subset": subset, "group": grp, "cal_n": len(sub), "cal_haiku_k": hk,
                             "cal_sonnet_k": sk, "factor": (sk / hk) if hk else None})
    return pd.DataFrame(rows)


def group_table(con: duckdb.DuckDBPyConnection, haiku: str, sonnet: str) -> pd.DataFrame:
    cb = load_codebook()
    groups = cb.driver_groups()
    df = counted_labels(con)
    fac = calibration_factors(con, groups, haiku, sonnet, cb.labels_version).set_index(["row_group", "subset", "group"])
    order = ["play", "appstore", "youtube_brand", "youtube_non_brand", "reddit", "trustpilot", "ALL"]
    rows = []
    for rg in order:
        g = df if rg == "ALL" else df[df["row_group"] == rg]
        if g.empty:
            continue
        model = "mixed" if rg == "ALL" else ", ".join(sorted(g["model"].unique()))
        open_g = g[g["valence"].isin(OPEN_VALENCE)]
        for grp in GROUP_ORDER + ["nothing_went_wrong|open_valence"]:
            base_grp, subset, sub = (("nothing_went_wrong", "open_valence", open_g) if "|" in grp else (grp, "all", g))
            codes = set(groups.get(base_grp, []))
            k = int(sum(bool(s & codes) for s in sub["nr"]))
            n = len(sub)
            est = factor = cal_n = None
            if rg != "ALL" and "haiku" in model and (rg, subset, base_grp) in fac.index:
                f = fac.loc[(rg, subset, base_grp)]
                factor, cal_n = f["factor"], int(f["cal_n"])
                if factor is not None and not pd.isna(factor) and n:
                    est = k / n * factor
            rows.append({"source": rg, "labelled_by": model, "group": grp.replace("|open_valence", " (positive/neutral/mixed only)"),
                         "n": n, "k": k, "raw_rate": k / n if n else None, "calibration_n": cal_n, "factor": factor,
                         "calibrated_estimate": est,
                         "factor_reliable": (cal_n is not None and cal_n >= MIN_CALIBRATION_N) if cal_n is not None else None})
    return pd.DataFrame(rows)


def to_markdown(t: pd.DataFrame) -> str:
    L = ["## Non-repeat driver groups, per source\n",
         "Share of labelled items (current period, counted label) with at least one code in each group. "
         "**Raw** numbers are the reported figures. For Haiku-labelled sources, the **calibrated estimate** multiplies the "
         "raw rate by the Sonnet/Haiku ratio for that group measured on the same calibration items (calibration n shown); "
         f"factors from fewer than {MIN_CALIBRATION_N} calibration items are marked ⚠ (unreliable). App Store calibration "
         "had only 5 items, so no estimate is given. Reddit and Trustpilot are Sonnet-labelled (no adjustment).\n",
         "| source | labelled by | group | n | raw k (rate) | calibration n | factor | calibrated estimate |",
         "|---|---|---|---|---|---|---|---|"]
    def missing(v) -> bool:
        return v is None or (isinstance(v, float) and pd.isna(v))

    for r in t.itertuples():
        raw = "-" if not r.n else f"{r.k} ({r.raw_rate:.1%})"
        calibrated = not missing(r.calibration_n)
        cal = str(int(r.calibration_n)) if calibrated else ""
        warn = " ⚠" if calibrated and int(r.calibration_n) < MIN_CALIBRATION_N else ""
        if not calibrated:
            fac, est = "", ""
        elif missing(r.factor):
            fac, est = "n/a (Haiku 0 in calibration)", ""
        else:
            fac = f"{r.factor:.2f}x{warn}"
            est = "" if missing(r.calibrated_estimate) else f"{r.calibrated_estimate:.1%}{warn}"
        L.append(f"| {r.source} | {r.labelled_by} | {r.group} | {r.n} | {raw} | {cal} | {fac} | {est} |")
    return "\n".join(L)


def main() -> int:
    from engine import db
    from engine.config import get_env

    env = get_env()
    con = db.connect()
    db.init_db(con)
    try:
        t = group_table(con, env.llm_model_fast, env.llm_model_smart)
        md = to_markdown(t)
        set_source_meta(con, "evidence_log", "driver_groups", {"title": "Non-repeat driver groups", "markdown": md,
                                                              "rows": t.to_dict("records")})
        print(md)
    finally:
        con.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())

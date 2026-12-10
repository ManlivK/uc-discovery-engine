"""Model calibration (owner request, 2026-12-04): measure how much Haiku 5.5 under-counts not-experience codes
relative to Sonnet 5.5 on the same items. Measurement only: Sonnet's labels are stored as extra rows
(run_tag = calib_v1); items.label_model is NOT changed, so the primary (counted) label stays Haiku's.

Sample (fixed seed):
  A  all "happy but didn't return" items (primary Haiku label: valence positive/neutral + any non-repeat code)
  B  100 random Play items, 4-5 stars, substantive, Haiku-labelled (not in A)
  C  60 random non-brand YouTube customer items, Haiku-labelled (not in A)

CLI:  python -m engine.calibration --plan | --run | --report
"""

from __future__ import annotations

import argparse
import json
import math
import sys

import duckdb
import pandas as pd

from engine.collectors.base import deterministic_rank, set_source_meta
from engine.config import AppConfig
from engine.label import fetch_items, label_items, load_codebook, measured_cost_per_item

RUN_TAG = "calib_v1"
SALT_SEED = "calibration-v1"
SIZES = {"B_play_4_5_star": 100, "C_youtube_non_brand": 60}
EVIDENCE_KEY = "model_calibration"


def _primary(con: duckdb.DuckDBPyConnection, haiku: str) -> pd.DataFrame:
    return con.execute(
        """SELECT i.item_id, i.source, i.query_set, i.rating, l.experience_valence, l.non_repeat_drivers
           FROM items i JOIN labels l ON l.item_id = i.item_id AND l.model = i.label_model
           WHERE i.label_sample IS NOT NULL AND i.drop_reason IS NULL AND i.period = 'current'
             AND i.label_model = ?""", [haiku]).df()


def select_sample(con: duckdb.DuckDBPyConnection, cfg: AppConfig, haiku: str) -> pd.DataFrame:
    seed = f"{cfg.sampling.get('seed', 42)}-{SALT_SEED}"
    df = _primary(con, haiku)
    df["_rank"] = df["item_id"].map(lambda i: deterministic_rank(i, seed))
    df = df.sort_values("_rank")
    happy = df[df["experience_valence"].isin(["positive", "neutral"])
               & df["non_repeat_drivers"].map(lambda v: len(list(v)) > 0 if v is not None else False)]
    a = happy.assign(stratum="A_happy_no_repeat")
    rest = df[~df["item_id"].isin(a["item_id"])]
    b = rest[(rest["source"] == "play") & (rest["rating"] >= 4)].head(SIZES["B_play_4_5_star"]).assign(
        stratum="B_play_4_5_star")
    c = rest[(rest["source"] == "youtube") & (rest["query_set"] == "non_brand")].head(
        SIZES["C_youtube_non_brand"]).assign(stratum="C_youtube_non_brand")
    return pd.concat([a, b, c], ignore_index=True)[["item_id", "source", "query_set", "rating", "stratum"]]


# ----------------------------------------------------------------------------- report


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def paired(con: duckdb.DuckDBPyConnection, haiku: str, sonnet: str, pv: str) -> pd.DataFrame:
    """One row per calibration item with both models' labels."""
    return con.execute(
        """SELECT i.item_id, i.source, i.query_set, i.rating, c.stratum,
                  h.non_repeat_drivers AS h_nr, s.non_repeat_drivers AS s_nr,
                  h.experience_valence AS h_val, s.experience_valence AS s_val,
                  h.repeat_signal AS h_rep, s.repeat_signal AS s_rep
           FROM calibration_items c JOIN items i USING (item_id)
           JOIN labels h ON h.item_id = i.item_id AND h.model = ? AND h.prompt_version = ?
           JOIN labels s ON s.item_id = i.item_id AND s.model = ? AND s.prompt_version = ?""",
        [haiku, pv, sonnet, pv]).df()


def group_of(row) -> str:
    if row["source"] == "play":
        return "play"
    if row["source"] == "youtube":
        return "youtube_non_brand" if row["query_set"] == "non_brand" else "youtube_brand"
    return row["source"]


def code_rates(pairs: pd.DataFrame, codes: list[str]) -> pd.DataFrame:
    rows = []
    pairs = pairs.assign(group=pairs.apply(group_of, axis=1))
    for grp, g in list(pairs.groupby("group")) + [("ALL", pairs)]:
        n = len(g)
        h_sets = g["h_nr"].map(lambda v: set(v) if v is not None else set())
        s_sets = g["s_nr"].map(lambda v: set(v) if v is not None else set())
        for code in codes + ["ANY_not_experience"]:
            if code == "ANY_not_experience":
                hk = int(sum(bool(x & set(codes)) for x in h_sets))
                sk = int(sum(bool(x & set(codes)) for x in s_sets))
            else:
                hk = int(sum(code in x for x in h_sets))
                sk = int(sum(code in x for x in s_sets))
            if hk == 0 and sk == 0:
                continue
            rows.append({"group": grp, "code": code, "n": n, "haiku_k": hk, "sonnet_k": sk,
                         "haiku_rate": hk / n, "sonnet_rate": sk / n,
                         "undercount_factor": (sk / hk) if hk else None})
    return pd.DataFrame(rows)


def agreement(pairs: pd.DataFrame) -> pd.DataFrame:
    pairs = pairs.assign(group=pairs.apply(group_of, axis=1))
    rows = []
    for grp, g in list(pairs.groupby("group")) + [("ALL", pairs)]:
        rows.append({"group": grp, "n": len(g),
                     "valence_agreement": float((g["h_val"] == g["s_val"]).mean()),
                     "repeat_signal_agreement": float((g["h_rep"] == g["s_rep"]).mean())})
    return pd.DataFrame(rows)


def adjusted_estimates(con: duckdb.DuckDBPyConnection, rates: pd.DataFrame, haiku: str, codes: list[str]) -> pd.DataFrame:
    """Raw Haiku rate in the full labelled (current) sample x calibration factor. Only where the factor exists."""
    full = con.execute(
        """SELECT i.source, i.query_set, l.non_repeat_drivers FROM items i
           JOIN labels l ON l.item_id = i.item_id AND l.model = i.label_model
           WHERE i.label_sample IS NOT NULL AND i.drop_reason IS NULL AND i.period = 'current' AND i.label_model = ?""",
        [haiku]).df()
    full["group"] = full.apply(group_of, axis=1)
    out = []
    for grp in ("play", "youtube_non_brand"):
        g = full[full["group"] == grp]
        n_full = len(g)
        sets = g["non_repeat_drivers"].map(lambda v: set(v) if v is not None else set())
        cal = rates[rates["group"] == grp].set_index("code")
        for code in codes + ["ANY_not_experience"]:
            k = int(sum(bool(x & set(codes)) for x in sets)) if code == "ANY_not_experience" else int(sum(code in x for x in sets))
            if code not in cal.index:
                continue
            c = cal.loc[code]
            f = c["undercount_factor"]
            out.append({"group": grp, "code": code, "full_sample_n": n_full, "haiku_raw_k": k,
                        "haiku_raw_rate": k / n_full if n_full else None,
                        "calibration_n": int(c["n"]), "calibration_haiku_k": int(c["haiku_k"]),
                        "calibration_sonnet_k": int(c["sonnet_k"]), "factor": f,
                        "adjusted_rate_estimate": (k / n_full * f) if (n_full and f is not None and not pd.isna(f)) else None})
    return pd.DataFrame(out)


def build_report(con: duckdb.DuckDBPyConnection, cfg: AppConfig, haiku: str, sonnet: str) -> tuple[str, dict]:
    cb = load_codebook()
    codes = sorted(cb.not_experience_codes())
    pairs = paired(con, haiku, sonnet, cb.labels_version)
    rates = code_rates(pairs, codes)
    agree = agreement(pairs)
    adj = adjusted_estimates(con, rates, haiku, codes)
    strata = pairs.groupby("stratum").size().to_dict()
    fmt = lambda v: "n/a (Haiku 0)" if v is None or (isinstance(v, float) and pd.isna(v)) else f"{v:.2f}x"  # noqa: E731
    L = ["## Model calibration: Haiku 5.5 vs Sonnet 5.5 on the same items\n",
         f"Sample (fixed seed, {len(pairs)} items): " + ", ".join(f"{k} {v}" for k, v in strata.items()) + ". "
         "Sonnet labels stored separately (run_tag calib_v1); the counted label (items.label_model) stays Haiku's. "
         "Not-experience codes = the codebook's `not_experience` group.\n",
         "### Agreement\n", "| group | n | valence | repeat_signal |", "|---|---|---|---|"]
    for r in agree.itertuples():
        L.append(f"| {r.group} | {r.n} | {r.valence_agreement:.0%} | {r.repeat_signal_agreement:.0%} |")
    L += ["\n### Not-experience codes: Haiku vs Sonnet on the same items\n",
          "| group | code | n | Haiku k (rate) | Sonnet k (rate) | under-count factor (Sonnet/Haiku) |",
          "|---|---|---|---|---|---|"]
    for r in rates.sort_values(["group", "sonnet_k"], ascending=[True, False]).itertuples():
        L.append(f"| {r.group} | {r.code} | {r.n} | {r.haiku_k} ({r.haiku_rate:.1%}) | {r.sonnet_k} ({r.sonnet_rate:.1%}) | "
                 f"{fmt(r.undercount_factor)} |")
    L += ["\n### Adjusted estimates (ESTIMATE: raw Haiku rate x calibration factor)\n",
          "Calibration items are not a random sample of each source (Play: 4-5★ and happy-but-no-repeat only), so the "
          "factor assumes the same under-count across star levels; codes with very small calibration counts have wide "
          "uncertainty. Raw Haiku numbers stay the reported figures; adjusted ones are shown beside them.\n",
          "| group | code | full sample n | raw Haiku k (rate) | calibration n (Haiku k / Sonnet k) | factor | adjusted rate (estimate) |",
          "|---|---|---|---|---|---|---|"]
    for r in adj.itertuples():
        a = "n/a" if r.adjusted_rate_estimate is None or pd.isna(r.adjusted_rate_estimate) else f"{r.adjusted_rate_estimate:.1%}"
        L.append(f"| {r.group} | {r.code} | {r.full_sample_n} | {r.haiku_raw_k} ({r.haiku_raw_rate:.1%}) | "
                 f"{r.calibration_n} ({r.calibration_haiku_k} / {r.calibration_sonnet_k}) | {fmt(r.factor)} | {a} |")
    data = {"sample": strata, "agreement": agree.to_dict("records"), "rates": rates.to_dict("records"),
            "adjusted": adj.to_dict("records"), "markdown": "\n".join(L)}
    return "\n".join(L), data


def main(argv: list[str] | None = None) -> int:
    from engine import db
    from engine.config import get_config, get_env
    from engine.llm import BudgetGuard, RunLogger

    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", action="store_true")
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--cap", type=float, default=1.80)
    ap.add_argument("--workers", type=int, default=6)
    args = ap.parse_args(argv)
    cfg, env = get_config(), get_env()
    haiku, sonnet = env.llm_model_fast, env.llm_model_smart
    con = db.connect()
    db.init_db(con)
    try:
        cb = load_codebook()
        if args.plan or args.run:
            sample = select_sample(con, cfg, haiku)
            done = {i for (i,) in con.execute("SELECT item_id FROM labels WHERE model = ? AND prompt_version = ?",
                                              [sonnet, cb.prompt_version]).fetchall()}
            todo = [i for i in sample["item_id"] if i not in done]
            per = measured_cost_per_item(con, cfg, sonnet)
            est = len(todo) * per
            print(sample.groupby(["stratum", "source"]).size().to_string())
            print(f"items {len(sample)}; already have a Sonnet label {len(sample) - len(todo)}; to label {len(todo)}; "
                  f"estimate ${est:.2f} (cap ${args.cap:.2f}); spend since guard cutoff ${BudgetGuard.spent(con, cfg):.4f}")
            if args.run:
                if est > args.cap:
                    print("REFUSED: estimate exceeds the cap")
                    return 1
                sample_df = sample  # noqa: F841 (DuckDB replacement scan)
                con.execute("DELETE FROM calibration_items")
                con.execute("INSERT INTO calibration_items SELECT item_id, stratum FROM sample_df").fetchall()
                BudgetGuard.run_limit(args.cap)
                with RunLogger(con, f"label_calibration_{sonnet}") as run:
                    st = label_items(con, cfg, fetch_items(con, todo), model=sonnet, run_tag=RUN_TAG, cb=cb, env=env,
                                     workers=args.workers)
                    run.client = type("H", (), {"stats": st})()
                    run.counts = {"items": st.items, "requotes": st.requotes, "quote_unverified": st.quote_unverified,
                                  "errors": len(st.errors)}
                BudgetGuard.run_limit(None)
                print(f"[{sonnet}] {len(todo)} items cost=${st.cost_usd:.4f} requotes={st.requotes} "
                      f"unverified={st.quote_unverified} errors={st.errors[:3]}")
        if args.report or args.run:
            md, data = build_report(con, cfg, haiku, sonnet)
            set_source_meta(con, "evidence_log", EVIDENCE_KEY, {"title": "Model calibration (Haiku vs Sonnet)",
                                                                 "summary": "see markdown", **json.loads(
                                                                     json.dumps(data, default=str))})
            print(md)
    finally:
        con.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())

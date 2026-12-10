"""Collector CLI.

  python -m engine.collect --source play [--limit 5000]
  python -m engine.collect --source appstore | youtube
  python -m engine.collect --source all                     # play + appstore + youtube
  python -m engine.collect --source manual --file templates/my_manual_data.csv
  python -m engine.collect --source pdf --file report.pdf [--doc-date 2025-05-20]
  python -m engine.collect --ledger
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime

import pandas as pd

from engine import db
from engine.collectors import appstore, manual_import, pdf_reports, play, youtube
from engine.collectors.base import CollectorError, CollectResult
from engine.config import get_config, get_env
from engine.bias_notes import play_negativity_bias
from engine.ledger import age_band_table, ledger_df, ledger_notes, play_month_table, sample_method_table

AUTO_SOURCES = {"play": play.collect, "appstore": appstore.collect, "youtube": youtube.collect}


def _summary(r: CollectResult, secs: float | None = None) -> str:
    t = f" in {secs:.0f}s" if secs is not None else ""
    return (f"[{r.source}] fetched={r.fetched} kept={len(r.items)} inserted={r.inserted} "
            f"already_present={r.already_present} short={r.short_count} substantive={r.substantive_count} "
            f"historical={r.historical} rejected={r.rejected}{t} | age bands {r.details.get('age_bands', {})}")


def print_ledger(con) -> None:
    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 30)
    df = ledger_df(con)
    print("\n=== Source & volume ledger ===")
    print(df.drop(columns=["last_run"]).to_string(index=False) if not df.empty else "(empty)")
    print("label_sample = items chosen for labelling (Play: 2,500 sampled evenly by month); labelled = labels stored")
    for src, note in ledger_notes(con):
        print(f"note [{src}]: {note}")
    bands = age_band_table(con)
    if not bands.empty:
        print("\n=== Items by age band (age at collection) ===")
        print(bands.to_string(index=False))
        print("\n=== Items by sample method ===")
        print(sample_method_table(con).to_string(index=False))
    note = play_negativity_bias(con)
    if note:
        print("\n=== Evidence log: measured bias ===")
        print(note["summary"])


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Collect public data into the unified items table")
    ap.add_argument("--source", choices=[*AUTO_SOURCES, "all", "manual", "pdf"])
    ap.add_argument("--limit", type=int)
    ap.add_argument("--file")
    ap.add_argument("--doc-date", help="YYYY-MM-DD publication date for a PDF report")
    ap.add_argument("--ledger", action="store_true", help="print the source & volume ledger")
    args = ap.parse_args(argv)
    if not args.source and not args.ledger:
        ap.error("give --source and/or --ledger")

    cfg, env = get_config(), get_env()
    con = db.connect()
    db.init_db(con)
    code = 0
    try:
        if args.source in (*AUTO_SOURCES, "all"):
            for name in (AUTO_SOURCES if args.source == "all" else [args.source]):
                t0 = time.time()
                try:
                    r = AUTO_SOURCES[name](con, cfg, env, limit=args.limit)
                    print(_summary(r, time.time() - t0))
                    print("   details:", json.dumps({k: v for k, v in r.details.items() if k != "per_month"}, default=str))
                except CollectorError as e:
                    print(f"[{name}] SKIPPED: {e}")
                    code = 1
        elif args.source == "manual":
            if not args.file:
                ap.error("--file is required for --source manual")
            for r in manual_import.import_csv_file(con, cfg, args.file):
                print(_summary(r), "| skipped EXAMPLE rows:", r.details.get("skipped_example_rows"))
                for msg in r.details.get("rejections", [])[:20]:
                    print("   rejected", msg)
        elif args.source == "pdf":
            if not args.file:
                ap.error("--file is required for --source pdf")
            dd = datetime.strptime(args.doc_date, "%Y-%m-%d") if args.doc_date else None
            r = pdf_reports.import_pdf(con, cfg, args.file, doc_date=dd)
            print(_summary(r), r.details)
        if args.ledger or args.source:
            print_ledger(con)
            months = play_month_table(con)
            if not months.empty:
                print("\n=== Play: per-month sampling (latest run) ===")
                print(months.to_string(index=False))
    finally:
        con.close()
    return code


if __name__ == "__main__":
    sys.exit(main())

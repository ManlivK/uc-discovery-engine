"""Pipeline (admin only): manual CSV import (upload or paste) and PDF report upload.
Stage run/re-run buttons are added as later milestones land."""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path

from common import st, with_con

from engine import db
from engine.collectors import manual_import, pdf_reports
from engine.config import get_config
from engine.ledger import ledger_df

st.title("Pipeline (admin)")
st.caption("Admin only: this page is not listed for public visitors, who browse precomputed data and never trigger "
           "collection.")

if not st.session_state.get("is_admin"):
    st.warning("Sign in as admin in the sidebar.")
    st.stop()

cfg = get_config()


def write_con():
    con = db.connect()
    db.init_db(con)
    return con


def show_results(results) -> None:
    for r in results:
        st.write(
            f"**{r.source}**: inserted {r.inserted}, already present {r.already_present}, "
            f"rejected {r.rejected}, historical {r.historical}, "
            f"skipped EXAMPLE rows {r.details.get('skipped_example_rows', 0)}, "
            f"age bands {r.details.get('age_bands', {})}"
        )
        for msg in r.details.get("rejections", [])[:20]:
            st.caption(f"rejected {msg}")


st.header("Manual import (Reddit, Trustpilot, MouthShut, …)")
st.markdown(
    "Use `templates/manual_import_template.csv`. Columns: "
    f"`{', '.join(manual_import.COLUMNS)}`. Rows with source `EXAMPLE` are always skipped."
)
tab_up, tab_paste = st.tabs(["Upload CSV", "Paste CSV"])
with tab_up:
    up = st.file_uploader("CSV file", type=["csv"])
    if up is not None and st.button("Import uploaded CSV"):
        con = write_con()
        try:
            show_results(manual_import.import_csv_text(con, cfg, up.getvalue().decode("utf-8-sig"), file_label=up.name))
        except manual_import.ManualImportError as e:
            st.error(str(e))
        finally:
            con.close()
with tab_paste:
    pasted = st.text_area("Paste CSV text, including the header row", height=200)
    if pasted.strip() and st.button("Import pasted CSV"):
        con = write_con()
        try:
            show_results(manual_import.import_csv_text(con, cfg, pasted, file_label="pasted"))
        except manual_import.ManualImportError as e:
            st.error(str(e))
        finally:
            con.close()

st.header("Company reports (PDF)")
st.caption("Shareholder letters, annual reports and earnings-call transcripts. Always labelled company-reported.")
pdf = st.file_uploader("PDF file", type=["pdf"])
doc_date = st.date_input("Publication date", value=None, max_value=date.today())
if pdf is not None and st.button("Import PDF"):
    dest = cfg.resolve(cfg.paths.raw_dir) / "company_report" / Path(pdf.name).name  # strip any path parts
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(pdf.getvalue())
    con = write_con()
    try:
        dd = datetime.combine(doc_date, datetime.min.time()) if doc_date else None
        r = pdf_reports.import_pdf(con, cfg, dest, doc_date=dd)
        st.success(f"{pdf.name}: {r.inserted} chunks inserted ({r.details['sections']} sections)")
    finally:
        con.close()

st.header("Volume ledger")
st.dataframe(with_con(ledger_df), width="stretch", hide_index=True)

from engine.ledger import age_band_table, dropped_sample, play_month_table, sample_method_table  # noqa: E402

with st.expander("Play Store: per-month sampling"):
    st.dataframe(with_con(play_month_table), width="stretch", hide_index=True)
with st.expander("Items by age band"):
    st.dataframe(with_con(age_band_table), width="stretch", hide_index=True)
with st.expander("Items by sample method"):
    st.dataframe(with_con(sample_method_table), width="stretch", hide_index=True)
with st.expander("Dropped items (redacted text, for audit)"):
    st.dataframe(with_con(dropped_sample), width="stretch", hide_index=True)

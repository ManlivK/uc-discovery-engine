"""Dev-only UI check (needs `pip install playwright` + a local Chrome; not in requirements.txt).

Opens every public page of the running app (default http://127.0.0.1:8501) as a visitor, clicks through every tab,
saves a full-page screenshot of each page/tab, and scans all visible text (including chart text) for snake_case words
and internal jargon. Also checks that no Plotly toolbar is shown and that admin sign-in is hidden.

    python scripts/ui_check.py [--base URL] [--out exports/ui_screenshots]
Exit code 1 if any problem is found.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

PAGES = [("overview", ""), ("customers", "customers"), ("path", "path"), ("act", "act"), ("questions", "questions"),
         ("ask", "ask"), ("trust", "trust")]
JARGON = [
    (r"\b[a-z]+_[a-z0-9_]+\b", "snake_case"),
    (r"\bv3:[A-C]\d{2}\b|\b[A-C]\d{2}\b", "theme ID"),
    (r"\bN[1-7]\b", "metric-tree node ID"),
    (r"\b(?:[Ii]nterview|Haiku|Sonnet|kappa|κ|Jaccard|codebook|rationale|LLM|n_eff|pooled|label-v\d|prompt version|system prompt|metric node|"
     r"driver_group|reach_balanced|item_id|query_set|non-repeat|valence)\b", "internal term"),
]
ALLOW = {"Not stated", "label-v1"}         # label-v1 is the stated version in the footer (requested)


def visible_text(page) -> str:
    return page.evaluate("""() => {
        const main = (document.querySelector('[data-testid="stAppViewContainer"]') || document.body).cloneNode(true);
        main.querySelectorAll('[data-testid="stIconMaterial"], [data-testid="stExpanderIcon"]').forEach(e => e.remove());
        document.body.appendChild(main); let t = main.innerText; main.remove();
        document.querySelectorAll('.js-plotly-plot svg text').forEach(e => {
            if (e.getBoundingClientRect().width > 0) t += '\\n' + e.textContent; });
        return t;
    }""")


def wait_ready(page) -> None:
    page.wait_for_load_state("networkidle")
    page.wait_for_selector('[data-testid="stMain"]', timeout=60000)
    for _ in range(160):
        if not page.query_selector('[data-testid="stStatusWidget"]'):
            break
        page.wait_for_timeout(500)
    page.wait_for_timeout(2500)


def shoot(page, path: Path) -> None:
    h = page.evaluate("() => document.querySelector('[data-testid=stMain]').scrollHeight")
    page.set_viewport_size({"width": 1440, "height": min(max(int(h) + 40, 1000), 12000)})
    page.wait_for_timeout(1500)
    page.screenshot(path=str(path))
    page.set_viewport_size({"width": 1440, "height": 1000})


def scan(text: str) -> list[str]:
    hits = []
    for rx, kind in JARGON:
        for m in re.finditer(rx, text):
            w = m.group(0)
            if w in ALLOW:
                continue
            hits.append(f"{kind}: '{w}' … {text[max(0, m.start() - 50): m.end() + 30]}".replace("\n", " "))
    return sorted(set(hits))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:8501")
    ap.add_argument("--out", default="exports/ui_screenshots")
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*.png"):
        old.unlink()
    problems = {}
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 1000})
        for i, (name, path) in enumerate(PAGES, 1):
            page.goto(f"{args.base}/{path}")
            wait_ready(page)
            tabs = page.get_by_role("tab")
            n_tabs = tabs.count()
            hits = []
            for t in range(max(n_tabs, 1)):
                label = ""
                if n_tabs:
                    tab = tabs.nth(t)
                    label = re.sub(r"\W+", "_", tab.inner_text().strip().lower()).strip("_")
                    tab.click()
                    wait_ready(page)
                shoot(page, out / f"{i:02d}_{name}{'_' + label if label else ''}.png")
                hits += scan(visible_text(page))
            if page.locator(".modebar").count() and page.locator(".modebar").first.is_visible():
                hits.append("Plotly toolbar visible")
            if page.get_by_text("Admin sign-in").count():
                hits.append("Admin sign-in visible without ?admin=1")
            problems[name] = sorted(set(hits))
            print(f"{name:10s} {'OK' if not hits else str(len(set(hits))) + ' problems'}  ({max(n_tabs, 1)} view(s))")
        # interactions: random review on the Overview, and a bar click (quotes) on the themes tab
        page.goto(f"{args.base}/")
        wait_ready(page)
        page.get_by_role("button", name="Show me a random review").click()
        wait_ready(page)
        shoot(page, out / "20_overview_random_review.png")
        page.goto(f"{args.base}/customers")
        wait_ready(page)
        bar = page.locator(".js-plotly-plot .bars .point path").nth(20)
        bar.scroll_into_view_if_needed()
        box = bar.bounding_box()
        page.mouse.click(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        wait_ready(page)
        shoot(page, out / "21_customers_click_quotes.png")
        print("interaction: quotes panel shown" if "What customers say:" in visible_text(page)
              else "interaction: NO quotes panel")
        page.goto(f"{args.base}/?admin=1")
        wait_ready(page)
        print("admin sign-in with ?admin=1:", "shown" if page.get_by_text("Admin sign-in").count() else
              "NOT shown (expected in snapshot mode)")
        browser.close()
    for name, hits in problems.items():
        for h in hits[:40]:
            print(f"  [{name}] {h}")
    return 1 if any(problems.values()) else 0


if __name__ == "__main__":
    sys.exit(main())

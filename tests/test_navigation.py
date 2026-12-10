from pathlib import Path


APP_DIR = Path(__file__).resolve().parents[1] / "app"


def test_internal_navigation_does_not_target_sandboxed_top_window():
    page_sources = (
        (APP_DIR / "landing_page.py").read_text(encoding="utf-8"),
        (APP_DIR / "auth_ui.py").read_text(encoding="utf-8"),
    )

    assert all('target="_top"' not in source for source in page_sources)

"""Capture the README screenshots from the running site.

Four views, each framed so the thing it demonstrates is the subject. The hero
uses a short, direct journey so the drawn line reads clearly at thumbnail size.
"""
from __future__ import annotations

import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:3100/"
OUT = Path(__file__).resolve().parents[1] / "docs" / "screenshots"
W, H = 1600, 1000
HERO = ("Kashmere Gate ISBT", "Sarai Kale Khan")


def scroll_to(page, y: float) -> None:
    page.evaluate("(y) => window.scrollTo(0, y)", y)
    page.wait_for_timeout(900)


def section_y(page, text: str, offset: int = -90) -> float:
    y = page.evaluate(
        """([text, offset]) => {
            const els = [...document.querySelectorAll('h2, h3')];
            const el = els.find((e) => e.textContent && e.textContent.includes(text));
            return el ? el.getBoundingClientRect().top + window.scrollY + offset : null;
        }""",
        [text, offset],
    )
    if y is None:
        raise RuntimeError(f"section not found: {text}")
    return y


def set_field(page, field: str, value: str) -> None:
    el = page.locator(f"#{field}")
    el.scroll_into_view_if_needed()
    el.click()
    el.fill("")
    page.wait_for_timeout(180)
    page.keyboard.type(value, delay=40)
    page.wait_for_timeout(800)
    page.keyboard.press("Escape")


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": W, "height": H}, device_scale_factor=2)
        pg.goto(URL, wait_until="domcontentloaded", timeout=120_000)
        pg.wait_for_selector("[data-journey-card]", timeout=180_000)

        set_field(pg, "from", HERO[0])
        set_field(pg, "to", HERO[1])
        pg.get_by_role("button", name="Plan journey").click()
        pg.wait_for_timeout(1200)
        pg.wait_for_function(
            """() => !!document.querySelector('[data-route-ready="true"]')""",
            timeout=180_000,
        )
        pg.wait_for_timeout(4500)

        # 1. Planner with the route drawn. Scroll so the map fills the frame.
        scroll_to(pg, 430)
        pg.wait_for_timeout(1800)
        pg.screenshot(path=str(OUT / "planner.png"))
        print("planner.png")

        # 2. The hour curve.
        scroll_to(pg, section_y(pg, "A trip is not one number"))
        pg.wait_for_timeout(1400)
        pg.screenshot(path=str(OUT / "hour-curve.png"))
        print("hour-curve.png")

        # 3. Crowding along a route.
        scroll_to(pg, section_y(pg, "Where the bus fills up"))
        pg.wait_for_timeout(1400)
        pg.screenshot(path=str(OUT / "crowding.png"))
        print("crowding.png")

        # 4. Method and evidence.
        scroll_to(pg, section_y(pg, "Measured, not claimed"))
        pg.wait_for_timeout(1400)
        pg.screenshot(path=str(OUT / "evidence.png"))
        print("evidence.png")

        b.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())

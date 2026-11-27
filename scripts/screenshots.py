"""Capture README screenshots from the running app (after real data has been collected).

    pip install playwright && playwright install chromium
    python scripts/screenshots.py            # app must be running on :3000

Writes PNGs to docs/screenshots/. Review them before committing: they show real job titles.
"""

from __future__ import annotations

import asyncio
from pathlib import Path

from playwright.async_api import async_playwright

BASE = "http://localhost:3000"
OUT = Path(__file__).resolve().parent.parent / "docs" / "screenshots"
PAGES = [
    ("/", "landing"),
    ("/app", "dashboard"),
    ("/app/skill-gap", "skill-gap"),
    ("/app/trends", "trends"),
    ("/app/jobs", "jobs"),
]


async def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page(viewport={"width": 1440, "height": 900})
        for path, name in PAGES:
            await page.goto(BASE + path, wait_until="networkidle")
            await page.wait_for_timeout(1500)
            await page.screenshot(path=str(OUT / f"{name}.png"))
            print("saved", name)
        # Match page with a real query
        await page.goto(BASE + "/app/match", wait_until="networkidle")
        for skill in ["Python", "SQL", "Docker", "AWS"]:
            await page.get_by_label("Your skills").fill(skill)
            await page.keyboard.press("Enter")
        await page.get_by_role("button", name="Find matching jobs").click()
        await page.wait_for_timeout(2500)
        await page.screenshot(path=str(OUT / "match.png"))
        print("saved match")
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())

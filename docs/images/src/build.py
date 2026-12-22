#!/usr/bin/env python3
"""Rebuild the images used in the READMEs.

    python3 docs/images/src/build.py            all images
    python3 docs/images/src/build.py hero       only those whose name starts with "hero"

Every image is a screenshot of an HTML page: the hero of src/hero.html, the others of the
example each skill ships. To add an image, add an entry to SHOTS. The screenshots of the
unit and integration test specifications were taken by hand before this script existed and
are not listed yet. Needs Playwright and a
Chrome or Chromium (CHROME=/path/to/chrome when it is not /usr/bin/google-chrome).
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
IMAGES = ROOT / "docs" / "images"
SKILLS = ROOT / "skills"

# name -> page, query, viewport (width, height), element to capture ("" = the viewport),
#         selectors to click first
SHOTS = {
    "hero": ("docs/images/src/hero.html", "", (1200, 700), "#hero", []),
    "hero.ko": ("docs/images/src/hero.html", "?lang=ko", (1200, 700), "#hero", []),
    "hero.ja": ("docs/images/src/hero.html", "?lang=ja", (1200, 700), "#hero", []),
    "flow": ("docs/images/src/flow.html", "", (1200, 900), "#flow", []),
    "flow.ko": ("docs/images/src/flow.html", "?lang=ko", (1200, 900), "#flow", []),
    "flow.ja": ("docs/images/src/flow.html", "?lang=ja", (1200, 900), "#flow", []),
    "database-design": ("skills/write-database-design-html/assets/example/database.html", "", (1200, 1300), "", []),
    "screen-design": ("skills/write-screen-design-html/assets/example/screens/screens.html", "", (1200, 1300), "", []),
    "system-architecture": ("skills/write-system-architecture-html/assets/example/architecture.html", "", (1200, 1300), "", []),
    "project-plan": ("skills/write-project-plan-html/assets/example/plan.html", "", (1200, 1300), "", []),
    "business-process": ("skills/write-business-process-html/assets/example/processes.html", "", (1200, 1300), "", []),
    "requirements-spec": ("skills/write-requirements-spec-html/assets/example/requirements.html", "",
                          (1200, 1300), "", ["details.fold:nth-of-type(6) > summary"]),
}


def main() -> int:
    wanted = sys.argv[1:]
    with sync_playwright() as play:
        browser = play.chromium.launch(executable_path=os.environ.get("CHROME", "/usr/bin/google-chrome"),
                                       args=["--no-sandbox"])
        for name, (page_path, query, (width, height), element, clicks) in SHOTS.items():
            if wanted and not any(name.startswith(prefix) for prefix in wanted):
                continue
            page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=1.5)
            page.goto((ROOT / page_path).as_uri() + query)
            for selector in clicks:
                page.locator(selector).first.click()
            page.wait_for_timeout(400)
            target = IMAGES / f"{name}.png"
            (page.locator(element) if element else page).screenshot(path=str(target))
            print(f"wrote {target.relative_to(ROOT)}")
            page.close()
        browser.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

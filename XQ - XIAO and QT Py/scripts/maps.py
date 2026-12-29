"""Export and exercise the offline Gerber viewer. Requires Playwright Chromium."""

from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

out = Path(__file__).resolve().parents[1] / "build/routing"
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    page = browser.new_page(
        viewport={"width": 1500, "height": 1000}, device_scale_factor=2
    )
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto((out / "U3.svg").as_uri())
    page.screenshot(path=out / "U3.png", full_page=True)
    page.goto((out / "Botaurus-Copper.html").as_uri())
    page.set_default_timeout(5000)
    svg = page.locator("#map svg")
    for grid in (False, True):
        page.select_option("#view", index=5 if grid else 0)
        for palette, ext in enumerate(["", "-Light", "-Inverted"]):
            if not grid and palette == 2:
                break
            page.select_option("#palette", index=palette)
            name = "Botaurus-" + ("4x4" if grid else "Aligned") + ext
            svg.screenshot(path=out / (name + ".png"))
            if grid and palette < 2:
                (out / (name + ".svg")).write_text(svg.evaluate("el => el.outerHTML"))
    page.click("#reset")
    page.locator('[data-pin="U1.9"]').first.click()
    assert page.input_value("#net") == "SCK"
    assert "J4.7" in page.inner_text("#info")
    page.keyboard.press("Escape")
    for i in range(1, 5):
        page.select_option("#view", index=i)
        assert svg.locator('[data-pin="J1.1"]').count() == 1
    page.check("#mirror")
    assert "Rear flipped" in svg.text_content()
    page.set_viewport_size({"width": 360, "height": 720})
    assert page.evaluate("document.body.scrollWidth <= innerWidth")
    assert not errors, errors
    browser.close()
with Image.open(out / "Botaurus-Aligned-Light.png") as im:
    for name, w in [("Botaurus-Layout", 1940), ("Preview", 1180)]:
        im.resize((w, round(w * im.height / im.width)), Image.Resampling.LANCZOS).save(
            out / (name + ".png")
        )

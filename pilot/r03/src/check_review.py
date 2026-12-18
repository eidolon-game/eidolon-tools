"""Offline smoke test for the local HTML player. Requires Playwright and Chromium."""

from playwright.sync_api import sync_playwright
from pathlib import Path
import os, shutil

P = Path(__file__).resolve().parents[1] / "proof"
with sync_playwright() as pw:
    br = pw.chromium.launch(
        executable_path=shutil.which("chromium"),
        headless=True,
        args=["--disable-dev-shm-usage"],
    )
    t = br.new_page(viewport={"width": 1280, "height": 920}, offline=True)
    errors = []
    t.on("pageerror", lambda e: errors.append(str(e)))
    t.set_content((P / "Revisione.html").read_text())
    t.wait_for_function('document.querySelector("video").readyState>=2')
    assert not errors, errors
    v = t.locator("video")
    size = v.evaluate("v=>[v.duration,v.videoWidth,v.videoHeight]")
    assert size == [15, 768, 432], size
    t.locator("#go").click()
    t.wait_for_function('document.querySelector("video").currentTime>.18')
    t.locator("#go").click()
    assert v.evaluate("v=>v.paused")
    for el in t.locator("#chapters button").all():
        el.click()
        assert el.get_attribute("aria-current") == "true"
    for f in [64, 138, 168, 291]:
        t.locator(f'[data-f="{f}"]').click()
        t.wait_for_function('!document.querySelector("video").seeking')
        assert abs(v.evaluate("v=>v.currentTime") * 24 - f) < 0.25
        assert t.locator("#scrub").input_value() == str(f)
    t.locator("#prev").click()
    assert t.locator("#scrub").input_value() == "290"
    t.locator("#next").click()
    t.locator("#speed").select_option(".25")
    assert v.evaluate("v=>v.playbackRate") == 0.25
    t.locator("#scrub").fill("168")
    t.wait_for_function('!document.querySelector("video").seeking')
    t.locator("summary").click()
    for lens in [0, 1, 2, 0]:
        t.locator(f'[data-lens="{lens}"]').click()
        for f in [138, 168]:
            if lens != 2:
                t.locator(f'[data-time="{f}"]').click()
            t.evaluate(
                "async ()=>Promise.all(Array.from(document.images,i=>i.decode()))"
            )
            assert (
                t.evaluate("Array.from(document.images,i=>i.naturalWidth)").count(
                    768 if lens == 1 else 720
                )
                == 2
            )
            assert t.evaluate("document.images[0].src!==document.images[1].src")
    for w, h in [(1280, 920), (390, 844), (320, 650)]:
        t.set_viewport_size(dict(width=w, height=h))
        assert t.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        if os.getenv("SNAPS"):
            t.screenshot(path=os.getenv("SNAPS") + f"/check{w}.jpg", full_page=True)
    br.close()
    assert not errors, errors
    print("PASS 15 s, play, pause, chapters, controls, 4 seeks, 3 widths")

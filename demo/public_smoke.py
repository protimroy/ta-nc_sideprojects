"""Browser-level test of checked-in public static page. No service backend."""
import http.server, threading, sys, os, json
from functools import partial
from pathlib import Path
from playwright.sync_api import sync_playwright

site=Path(sys.argv[1]).resolve()
server=http.server.ThreadingHTTPServer(("127.0.0.1",0),partial(http.server.SimpleHTTPRequestHandler,directory=str(site)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f"http://127.0.0.1:{server.server_port}/timing-lab/"
try:
    with sync_playwright() as p:
        browser=p.chromium.launch()
        page=browser.new_page(viewport={"width":390,"height":844},color_scheme="dark")
        errors=[]
        page.on("pageerror",lambda e:errors.append(str(e)))
        page.goto(url)
        page.wait_for_function("document.getElementById('input-png').complete && document.getElementById('input-png').naturalWidth > 0")
        page.click("#replay")
        assert "Exact" in page.locator("#p1-status").inner_text() or "exact pixel match" in page.locator("#p1-status").inner_text()
        assert "B8" in page.locator("#p1-code").inner_text()
        assert page.locator("#output-png").get_attribute("src")==page.locator("#input-png").get_attribute("src")
        page.wait_for_function("document.getElementById('trace').value.length > 0")
        page.click("#run")
        page.wait_for_function("document.getElementById('p2-status').textContent.includes('Readback: A 5 F 0')",timeout=120000)
        page.fill("#words","19CE")
        page.click("#apply-words")
        page.wait_for_function("document.getElementById('p2-status').textContent.includes('Updated host write words: 19CE')")
        page.click("#run")
        page.wait_for_function("document.getElementById('p2-status').textContent.includes('Readback: 1 9 C E')",timeout=120000)
        assert page.locator("#writeup").inner_text().find("Challenges, failure modes")>=0
        for width in (320,390,768,1440):
            for scheme in ("light","dark"):
                page.set_viewport_size({"width":width,"height":844});page.emulate_media(color_scheme=scheme)
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"),(width,scheme)
        page.screenshot(path="timing-lab-desktop.png",full_page=True)
        page.set_viewport_size({"width":390,"height":844})
        page.screenshot(path="timing-lab-mobile.png",full_page=True)
        assert not errors,errors
        print("TIMING_LAB_BROWSER="+json.dumps({"p1_replay":"pass","p2_wasm":"pass","readback":["A5F0","19CE"],"responsive_widths":[320,390,768,1440],"themes":["light","dark"],"writeup":"pass"}))
        browser.close()
finally:server.shutdown()

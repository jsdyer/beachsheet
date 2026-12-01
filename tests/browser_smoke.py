"""Check real municipal filters and pre-rendered pages at desktop and phone widths."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import os
import tempfile
import threading
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):
        pass


def main():
    out = ROOT / "browser-checks"
    out.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as temp:
        (Path(temp)/"beachsheet").symlink_to(ROOT / "dist",target_is_directory=True)
        server=ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=temp))
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            with sync_playwright() as p:
                browser=p.chromium.launch(executable_path=os.getenv("CHROME_PATH") or None)
                page=browser.new_page(viewport={"width":1280,"height":980})
                errors=[]
                page.on("pageerror", lambda err: errors.append(str(err)))
                url=f"http://127.0.0.1:{server.server_port}/beachsheet/"
                page.goto(url)
                expect(page.locator("#summary")).to_contain_text("showing")
                expect(page.locator("#place")).to_have_text("Marie Curtis Park East Beach")
                page.screenshot(path=str(out/"desktop.png"),full_page=True)
                page.set_viewport_size({"width":390,"height":844})
                page.select_option("#city","Halifax")
                expect(page.locator("#place")).to_have_text("Chocolate Lake Beach")
                expect(page.locator("#samples")).to_contain_text("CHOCOLATE A")
                page.select_option("#date","all")
                page.select_option("#station","CHOCOLATE B")
                assert "CHOCOLATE A" not in page.locator("#samples").inner_text()
                page.goto(url+page.locator("#permalink").get_attribute("href"))
                expect(page.locator("#station")).to_have_value("CHOCOLATE B")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                page.screenshot(path=str(out/"mobile.png"),full_page=True)
                page.goto(url+"results/kinap-beach-water-quality/")
                expect(page.locator("h1")).to_contain_text("Kinap Beach")
                expect(page.locator("table")).to_contain_text("Enterococci")
                assert not errors,errors
                page.goto(url+"results/kitsilano-beach-water-quality/")
                assert page.locator('details[open] tbody tr').count() > 0
                assert page.get_by_role('link',name='Check Vancouver Coastal Health for current beach notices').count() == 1
                browser.close()
        finally:
            server.shutdown()


if __name__=="__main__":
    main()

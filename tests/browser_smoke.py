"""Check real municipal filters and pre-rendered pages at desktop and phone widths."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import os
import json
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
                page.select_option('#crowds-rank', '3')
                page.click('#crowds-reveal')
                expect(page.locator('#crowds-answer')).to_contain_text('Right on!')
                expect(page.locator('#crowds-answer')).to_contain_text('12,035')
                report = page.locator('#crowds-2026')
                expect(report).to_contain_text('166,402')
                expect(report.locator('a')).to_have_attribute('href', 'https://fliphtml5.com/aobyz/vlbq/4/')
                expect(page.locator('#crowds-year option')).to_have_count(24)
                expect(page.locator('#crowds-year option[value="2026"]')).to_have_count(0)
                page.click('#crowds-prev')
                expect(page.locator('#crowds-answer')).to_contain_text('10,528')
                page.select_option('#crowds-year','2000')
                expect(page.locator('#crowds-answer')).to_contain_text('no published count')
                page.evaluate("window.scrollTo(0, 0)")
                expect(page.locator("#summary")).to_contain_text("showing")
                expect(page.locator("#place")).to_have_text("Marie Curtis Park East Beach")
                page.screenshot(path=str(out/"desktop.png"),full_page=True)
                page.set_viewport_size({"width":390,"height":844})
                expect(report).to_be_visible()
                assert report.evaluate('note => note.scrollWidth <= note.clientWidth')
                search = page.locator('#beach-search')
                matches = page.locator('#beach-matches a:visible')
                assert search.bounding_box()['y'] < 300
                assert page.locator('.reading').first.bounding_box()['y'] < 815
                expect(page.locator('#city')).to_be_hidden()
                search.fill('White Rock')
                expect(matches).to_have_count(2)
                expect(page.locator('#beach-notices')).to_be_hidden()
                expect(page.locator('#stations')).to_be_hidden()
                page.locator('#station-view > summary').click()
                expect(page.locator('#stations')).to_be_visible()
                search.press('Escape')
                expect(page.locator('#beach-matches')).to_be_hidden()
                expect(page.locator('#stations')).to_be_visible()
                search.fill('Toronto')
                expect(matches).to_have_count(5)
                page.click('#beach-more')
                assert matches.count() > 5
                search.fill('<unknown beach>')
                expect(page.locator('#beach-total')).to_contain_text('No matches')
                assert page.url == url
                page.set_viewport_size({"width":320,"height":740})
                archive = json.loads((ROOT / 'web/data/metro-vancouver.json').read_text())
                site = next(s for s in archive['sites'] if s['slug']=='kitsilano-beach-water-quality')
                day, reading = next(r for r in reversed(site['rows']) if r[1] is not None)
                search.fill('Kitsilano Beach')
                expect(matches.locator('small')).to_have_text(day)
                expect(matches).to_contain_text(f'{reading:,.1f} MPN/100 mL (30-day geometric mean)')
                expect(page.locator('#beach-notices')).to_contain_text('Vancouver Coastal Health')
                assert matches.locator('small').bounding_box()['y'] < 340
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                search.fill('Toronto')
                expect(page.locator('#beach-notices')).to_be_hidden()
                search.fill('Kitsilano Beach')
                notices = page.locator('#beach-notices').get_attribute('href')
                search.press('Enter')
                page.wait_for_url(url+'results/kitsilano-beach-water-quality/')
                expect(page.locator('.value')).to_have_text(f'{reading:,.1f}')
                expect(page.locator('aside a')).to_have_attribute('href',notices)
                assert page.locator('.value').first.bounding_box()['y'] < 380
                page.set_viewport_size({"width":390,"height":844})
                page.goto(url+'results/')
                search.fill('halifax CHOCOLATE')
                preview = matches.locator('.sample-preview').inner_text()
                assert 'CFU/100 mL' in preview
                matches.click()
                page.wait_for_url(url+'results/chocolate-lake-beach-water-quality/')
                expect(page.locator('.sample-preview')).to_have_text(preview)
                expect(page.locator('#scale .sample-context a')).to_contain_text('Halifax')
                assert page.locator('.value').first.bounding_box()['y'] < 690
                page.get_by_text('Station readings ·',exact=False).click()
                expect(page.locator('#samples')).to_be_visible()
                page.goto(url)
                page.locator('.coverage strong a',has_text='Halifax').click()
                expect(page.locator('#city')).to_have_value('Halifax')
                expect(page.locator('#city')).to_be_visible()
                expect(page.locator('#place')).to_have_text('Chocolate Lake Beach')
                page.goto(url)
                expect(page.locator('#summary')).to_contain_text('showing')
                page.click('#station-options summary')
                page.select_option("#city","Halifax")
                expect(page.locator("#place")).to_have_text("Chocolate Lake Beach")
                expect(page.locator("#samples")).to_contain_text("CHOCOLATE A")
                page.select_option("#date","all")
                page.select_option("#station","CHOCOLATE B")
                assert "CHOCOLATE A" not in page.locator("#samples").inner_text()
                page.goto(url+page.locator("#permalink").get_attribute("href"))
                expect(page.locator("#station")).to_have_value("CHOCOLATE B")
                expect(page.locator("#station")).to_be_visible()
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                page.screenshot(path=str(out/"mobile.png"),full_page=True)
                page.goto(url+"results/kinap-beach-water-quality/")
                expect(page.locator("h1")).to_contain_text("Kinap Beach")
                expect(page.locator("table")).to_contain_text("Enterococci")
                assert not errors,errors
                page.goto(url+"results/kitsilano-beach-water-quality/")
                assert page.locator('details[open] tbody tr').count() > 0
                assert page.get_by_role('link',name='Check Vancouver Coastal Health for current beach notices').count() == 1
                expect(page.locator(".verdict")).to_contain_text("reference line of 200")
                page.set_viewport_size({"width":320,"height":850})
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                page.goto(url+"?beach=halifax-campbell-point-beach&year=2024&date=2024-07-25#scale")
                expect(page.locator(".verdict")).to_have_text("0 of 5 exact readings above 235.")
                expect(page.locator(".value").first).to_contain_text("54")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                expect(page.locator("#scale .sample-context")).to_contain_text("2024-07-25")
                expect(page.locator("#scale .sample-context a")).to_contain_text("Halifax")
                page.click("#earlier")
                expect(page.locator("#scale .sample-context")).to_contain_text(page.input_value("#date"))
                assert page.input_value("#date") < "2024-07-25"
                page.click("#later")
                expect(page.locator("#date")).to_have_value("2024-07-25")
                page.click("#peak")
                expect(page.locator("#scale")).to_contain_text("150")
                page.select_option("#date","2024-07-25")
                page.select_option("#station","CAMPBELL A")
                expect(page.locator(".reading")).to_have_count(1)
                page.goto(url+"?beach=toronto-marie-curtis-park-east-beach&year=2026&date=2026-09-16")
                expect(page.locator(".verdict")).to_contain_text("No exact readings")
                expect(page.locator(".bar")).to_have_count(0)
                page.select_option("#date","2026-09-07")
                expect(page.locator(".high")).to_have_count(3)
                page.goto(url+"results/reading-beach-samples/")
                expect(page.locator(".reading")).to_have_count(5)
                page.goto(url+"results/beach-reports-by-province/")
                expect(page.locator("article")).to_contain_text("Mactaquac")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                assert not errors,errors
                page.goto(url+"results/compare-beaches/?region=ottawa&a=ottawa-petrie-east-bay&b=ottawa-petrie-river&year=2026&date=2026-08-11")
                expect(page.locator("#difference")).to_contain_text("835")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                page.select_option("#day","2026-08-25")
                page.click("#gap")
                expect(page.locator("#day")).to_have_value("2026-08-11")
                page.reload()
                expect(page.locator("#day")).to_have_value("2026-08-11")
                page.select_option("#region","metro")
                expect(page.locator("#heading")).to_contain_text("Metro Vancouver")
                page.click("#gap")
                expect(page.locator("#difference")).to_contain_text("White Rock Beach West")
                page.select_option("#year","2024")
                context=page.locator("#comparison-context")
                expect(context).to_contain_text("30-day geometric mean")
                expect(context).to_contain_text(page.input_value("#day"))
                expect(context).to_contain_text("days ago")
                expect(context).to_contain_text("Current conditions unknown")
                expect(context.locator("a")).to_contain_text("Fraser Health")
                assert page.locator('#legend a').first.get_attribute('href').endswith('#d'+page.input_value('#day'))
                page.locator("details summary").click()
                page.locator("#values a").first.click()
                expect(page.locator("tr:target")).to_be_visible()
                expect(page.locator("aside")).to_contain_text("Fraser Health")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                assert not errors,errors
                page.goto(url)
                page.click('a[href="rain/"]')
                expect(page.locator("#answer")).to_contain_text("median")
                page.click("#rainy")
                expect(page.locator("#probe")).to_contain_text("numeric samples")
                page.select_option("#beach","halifax-albro-lake-beach")
                page.select_option("#lag","3")
                page.reload()
                expect(page.locator("#question")).to_contain_text("Albro")
                assert page.locator("#lag").input_value()=="3"
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                expect(page.locator('#group-context')).to_contain_text('3 preceding days')
                page.click('#rainy')
                expect(page.locator('#point-context')).to_contain_text(page.inner_text('#probe a'))
                expect(page.locator('#point-context a')).to_contain_text('Halifax')
                page.screenshot(path=str(ROOT/'browser-checks/rain.png'),full_page=True)
                page.locator("#probe a").click()
                expect(page.locator("#place")).to_contain_text("Albro")
                data = json.loads((ROOT / 'dist/montevideo/data.json').read_text())
                status = json.loads((ROOT / 'dist/montevideo/status.json').read_text())
                for width in (390, 1280):
                    page.set_viewport_size({"width":width,"height":880})
                    page.goto(url)
                    page.click('a[href="montevideo/"]')
                    expect(page.locator('#receipt')).to_contain_text(f"{status['count']} stations")
                    expect(page.locator('#coast')).to_be_visible()
                    expect(page.locator('#locator circle')).to_have_count(sum(bool(s['point']) for s in data['stations']))
                    code = page.input_value('#beach')
                    rows = [s for s in data['stations'] if s['beach_id']==code]
                    expect(page.locator('#towers article')).to_have_count(len(rows))
                    for s in rows:
                        expect(page.locator('#towers')).to_contain_text(s['id'])
                    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                    page.screenshot(path=str(out/f'montevideo-{width}.png'), full_page=True)
                    if page.locator('#locator a').count() > 1:
                        first = page.locator('#locator a:not([aria-current])').first
                        label = first.get_attribute('aria-label')
                        first.focus()
                        page.keyboard.press('Enter')
                        expect(page.locator('#beach-name')).to_have_text(label)
                    alternate = next(c for c in data['beach_codes'] if c!=code)
                    page.select_option('#beach', alternate)
                    page.reload()
                    expect(page.locator('#beach')).to_have_value(alternate)
                    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                page.route('**/montevideo/status.json', lambda route: route.fulfill(
                    json={**status, 'ok':False, 'error':'rejected'}))
                page.reload()
                expect(page.locator('#receipt')).to_contain_text('Update failed')
                expect(page.locator('#coast')).to_be_visible()
                page.route('**/montevideo/data.json', lambda route: route.fulfill(
                    json={**data, 'checked_at':'2000-01-01T00:00:00Z'}))
                page.reload()
                expect(page.locator('#receipt')).to_contain_text('could not be verified')
                expect(page.locator('#coast')).to_be_hidden()
                assert not errors,errors
                browser.close()
        finally:
            server.shutdown()


if __name__=="__main__":
    main()

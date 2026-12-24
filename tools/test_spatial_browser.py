"""Browser regression for the spatial catalog viewer, using the actual local server."""
from pathlib import Path
import json
import sys
import threading
from http.server import ThreadingHTTPServer
from playwright.sync_api import sync_playwright, expect
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from webapp import Handler
def main():
    with ThreadingHTTPServer(("127.0.0.1",0),Handler) as server:
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            with sync_playwright() as p:
                chrome=Path("C:/Program Files/Google/Chrome/Application/chrome.exe")
                browser=p.chromium.launch(executable_path=str(chrome) if chrome.exists() else None,headless=True)
                page=browser.new_page(viewport={"width":1440,"height":1080},accept_downloads=True)
                errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
                base=f"http://127.0.0.1:{server.server_port}"
                page.goto(base)
                page.get_by_role("link",name="Spatial orbit explorer").click()
                expect(page.locator("#status")).to_contain_text("Loaded 257 computed states")
                expect(page.locator("#scene-title")).to_have_text("Earth-Moon / halo")
                expect(page.locator("#closure")).to_have_text("4.2563e-10")
                original=page.locator("#scene").evaluate("(el)=>el.toDataURL()")
                page.select_option("#view","xz")
                assert page.locator("#scene").evaluate("(el)=>el.toDataURL()")!=original
                page.locator("#cursor").fill("100")
                expect(page.locator("#cursor")).to_have_value("100")
                r=json.loads((ROOT/"benchmarks/cr3bp-earth-moon.json").read_text())["result"]
                x=r["trajectory"][100]["state"][0]
                assert abs(float(page.locator("#state tr").first.locator("td").last.inner_text())-x)<max(1e-8,abs(x)*1e-4)
                page.locator("#scene").focus()
                page.keyboard.press("ArrowRight")
                expect(page.locator("#view")).to_have_value("custom")
                page.click("#reset-camera")
                page.click("#play")
                expect(page.locator("#play")).to_have_text("Pause")
                page.click("#play")
                expect(page.locator("#play")).to_have_text("Play")
                page.locator("#cursor").fill("183")
                page.screenshot(path=str(ROOT/"assets/spatial-earth-moon.png"),full_page=True)
                page.select_option("#case","saturn-titan")
                expect(page.locator("#scene-title")).to_have_text("Saturn-Titan / butterfly")
                expect(page.locator("#closure")).to_have_text("2.3889e-12")
                expect(page.locator("#cursor")).to_have_value("0")
                page.locator("#cursor").fill("132")
                page.screenshot(path=str(ROOT/"assets/spatial-saturn-titan.png"),full_page=True)
                page.locator("#experiment summary").click()
                page.fill("#init-duration","0.5")
                page.select_option("#init-samples","128")
                page.fill("#init-vy","-0.01")
                page.click("#run-experiment")
                expect(page.locator("#status")).to_contain_text("Computed 129 states",timeout=18000)
                expect(page.locator("#scene-title")).to_have_text("Saturn-Titan / custom experiment")
                expect(page.locator("#closure-label")).to_have_text("Final-to-initial displacement (LU)")
                with page.expect_download() as dl:
                    page.click("#download")
                result=json.loads(Path(dl.value.path()).read_text(encoding="utf-8"))
                assert result["mode"]=="custom" and result["parameters"]["duration"]==.5
                assert result["parameters"]["state"][4]==-.01 and len(result["result"]["trajectory"])==129
                page.locator("#cursor").fill("92")
                page.screenshot(path=str(ROOT/"assets/spatial-experiment.png"),full_page=True)
                page.fill("#init-duration","100")
                page.click("#run-experiment")
                expect(page.locator("#status")).to_contain_text("Use 0.001")
                expect(page.locator("#scene-title")).to_have_text("Saturn-Titan / custom experiment")
                page.click("#reset-experiment")
                assert float(page.locator("#init-duration").input_value())>3
                page.set_viewport_size({"width":390,"height":844})
                for selector in ['#cursor', '#az', '#el', '#zoom', '#download', 'header a']:
                    target=page.locator(selector).first
                    assert target.evaluate('(el)=>el.getBoundingClientRect().height>=24'),selector
                assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
                assert not errors,errors
                browser.close()
        finally:server.shutdown();thread.join()
    print("Spatial browser integration: two cases, camera, keyboard, playback, numerical readout and responsive layout passed.")
if __name__=="__main__":main()

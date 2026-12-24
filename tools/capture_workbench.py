"""Capture the actual local browser workbench and smoke-test its controls."""
from pathlib import Path
import sys
import re
import threading
from http.server import ThreadingHTTPServer
from playwright.sync_api import sync_playwright, expect

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from webapp import Handler

def main():
    with ThreadingHTTPServer(("127.0.0.1",0),Handler) as server:
        thread=threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        try:
            with sync_playwright() as p:
                chrome=Path("C:/Program Files/Google/Chrome/Application/chrome.exe")
                browser=p.chromium.launch(executable_path=str(chrome) if chrome.exists() else None,headless=True)
                page=browser.new_page(viewport={"width":1440,"height":900},device_scale_factor=1,accept_downloads=True)
                errors=[]
                page.on("pageerror",lambda e:errors.append(str(e)))
                page.goto(f"http://127.0.0.1:{server.server_port}/")
                expect(page.locator("#status")).to_have_text(re.compile("^Completed"))
                assert page.locator("#pe").inner_text()!="—"
                initial=page.locator("#sx").inner_text()
                page.locator("#cursor").click(position={"x":page.locator("#cursor").bounding_box()["width"]/2,"y":page.locator("#cursor").bounding_box()["height"]/2})
                assert page.locator("#sx").inner_text()!=initial
                assert 2.9<float(page.locator("#time").inner_text().split()[2])<3.4
                page.screenshot(path=str(ROOT/"assets/workbench.png"),full_page=True)
                page.click("#play")
                page.wait_for_timeout(250)
                page.click("#play")
                assert page.locator("#play").inner_text()=="Play"
                rk4=page.locator("#pe").inner_text()
                page.select_option("#method","verlet")
                with page.expect_response(lambda r:"/api/simulate?" in r.url and r.status==200):
                    page.click("#run")
                expect(page.locator("#run")).to_be_enabled()
                assert page.locator("#pe").inner_text()!=rk4
                page.locator("#cursor").click(position={"x":page.locator("#cursor").bounding_box()["width"]/2,"y":page.locator("#cursor").bounding_box()["height"]/2})
                page.screenshot(path=str(ROOT/"assets/workbench-verlet.png"),full_page=True)
                with page.expect_download() as download:page.click("#download")
                assert download.value.suggested_filename=="orbitlab-result.json"
                assert not errors,errors
                browser.close()
                print("Browser smoke test passed; 2 actual screenshots captured; download verified.")
        finally:
            server.shutdown();thread.join()
if __name__=="__main__":main()

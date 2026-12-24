"""Capture the actual local browser workbench and smoke-test its controls."""
from pathlib import Path
import sys
import threading
from http.server import ThreadingHTTPServer
from playwright.sync_api import sync_playwright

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
                page.wait_for_function("document.querySelector('#status').textContent.startsWith('Completed')")
                assert page.locator("#pe").inner_text()!="—"
                page.screenshot(path=str(ROOT/"assets/workbench.png"),full_page=True)
                rk4=page.locator("#pe").inner_text()
                page.select_option("#method","verlet")
                with page.expect_response(lambda r:"/api/simulate?" in r.url and r.status==200):
                    page.click("#run")
                page.wait_for_function("document.querySelector('#run').disabled === false")
                assert page.locator("#pe").inner_text()!=rk4
                page.screenshot(path=str(ROOT/"assets/workbench-verlet.png"),full_page=True)
                with page.expect_download() as download:page.click("#download")
                assert download.value.suggested_filename=="orbitlab-result.json"
                assert not errors,errors
                browser.close()
                print("Browser smoke test passed; 2 actual screenshots captured; download verified.")
        finally:
            server.shutdown();thread.join()
if __name__=="__main__":main()

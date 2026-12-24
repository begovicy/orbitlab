import json
import threading
import unittest
from http.server import ThreadingHTTPServer
from urllib.request import urlopen, Request
from urllib.error import HTTPError
from webapp import Handler

class WebTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server=ThreadingHTTPServer(("127.0.0.1",0),Handler)
        cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True)
        cls.thread.start()
        cls.base="http://127.0.0.1:"+str(cls.server.server_port)
    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown();cls.server.server_close();cls.thread.join()
    def test_page(self):
        with urlopen(self.base) as r:
            self.assertIn(b"Trajectory comparison",r.read())
            self.assertIn("frame-ancestors",r.headers["Content-Security-Policy"])
    def test_simulation(self):
        with urlopen(self.base+"/api/simulate?e=.3&steps=512&periods=1&method=rk4") as r:
            data=json.load(r)
            self.assertEqual(len(data["points"]),513)
            self.assertLess(data["summary"]["max_position_error"],1e-6)
    def test_bounds(self):
        with self.assertRaises(HTTPError) as exc:
            urlopen(self.base+"/api/simulate?e=.3&steps=999999&periods=1&method=rk4")
        self.assertEqual(exc.exception.code,400)
    def test_host(self):
        with self.assertRaises(HTTPError) as exc:urlopen(Request(self.base,headers={"Host":"untrusted.example"}))
        self.assertEqual(exc.exception.code,403)

    def test_spatial_page(self):
        with urlopen(self.base+"/spatial") as r:
            self.assertIn(b"Spatial orbit explorer",r.read())
            self.assertIn("frame-ancestors",r.headers["Content-Security-Policy"])

    def test_catalog_reports(self):
        from pathlib import Path
        for key in ("earth-moon","saturn-titan"):
            with urlopen(self.base+"/api/catalog/"+key) as r:
                self.assertEqual(r.read(),(Path(__file__).parent/"benchmarks"/("cr3bp-"+key+".json")).read_bytes())

    def test_catalog_allowlist(self):
        for suffix in ("unknown","..%2fREADME.md","earth-moon?unexpected=1"):
            with self.assertRaises(HTTPError) as exc:urlopen(self.base+"/api/catalog/"+suffix)
            self.assertEqual(exc.exception.code,404)

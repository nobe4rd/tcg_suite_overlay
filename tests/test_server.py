import http.client
import os
import sys
import threading
import unittest
import http.server

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import server


class ServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.httpd = http.server.HTTPServer(("127.0.0.1", 0), server.TCGHandler)
        cls.port = cls.httpd.server_address[1]
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()

    def req(self, method, path):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        c.request(method, path)
        r = c.getresponse()
        r.read()
        return r

    def test_root_redirects_to_control_page(self):
        r = self.req("GET", "/")
        self.assertEqual(r.status, 302)
        self.assertEqual(r.getheader("Location"), "/control.html")

    def test_index_status_is_json(self):
        r = self.req("GET", "/index-status")
        self.assertEqual(r.status, 200)
        self.assertEqual(r.getheader("Content-Type"), "application/json")

    def test_unknown_post_is_404_not_a_hang(self):
        self.assertEqual(self.req("POST", "/nope").status, 404)

    def test_control_page_and_legacy_pages_are_served(self):
        self.assertEqual(self.req("GET", "/control.html").status, 200)
        self.assertEqual(self.req("GET", "/legacy_system/controller.html").status, 200)


if __name__ == "__main__":
    unittest.main()

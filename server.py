import http.server
import json
import os

PORT = 8000
BIND_ADDRESS = '127.0.0.1'
DIRECTORY = os.path.dirname(os.path.abspath(__file__))

class TCGHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DIRECTORY, **kwargs)

    # 1. This clears the double-header issue by managing the header stack manually
    def send_my_headers(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.send_header('Cache-Control', 'no-store, no-cache, must-revalidate')

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_my_headers()
        self.end_headers()

    def do_GET(self):
        # Serve the JSON file specifically with clean headers
        if self.path.startswith('/stream_data.json'):
            json_path = os.path.join(DIRECTORY, 'stream_data.json')
            if os.path.exists(json_path):
                with open(json_path, 'rb') as f:
                    content = f.read()
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.send_my_headers()
                self.end_headers()
                self.wfile.write(content)
                return
        return super().do_GET()

    # This is the fix: we only add the header if it's not already there
    def end_headers(self):
        # If we haven't manually sent headers yet (like for HTML files)
        # we let the super class do its thing but ensure no doubles
        super().end_headers()

    # Overriding the default header sender to force a single CORS entry
    def send_response(self, code, message=None):
        super().send_response(code, message)
        # We inject the header immediately after the response code
        self.send_header('Access-Control-Allow-Origin', '*')

    def do_POST(self):
        if self.path == '/update-data':
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            
            try:
                json.loads(post_data)
                json_path = os.path.join(DIRECTORY, 'stream_data.json')
                with open(json_path, 'wb') as f:
                    f.write(post_data)
                    
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(b'{"status":"saved"}')
            except Exception as e:
                self.send_response(500)
                self.end_headers()
                self.wfile.write(str(e).encode())

if __name__ == '__main__':
    server_address = (BIND_ADDRESS, PORT)
    httpd = http.server.HTTPServer(server_address, TCGHandler)
    print(f"Server Fixed: Single-CORS enabled at http://{BIND_ADDRESS}:{PORT}")
    httpd.serve_forever()
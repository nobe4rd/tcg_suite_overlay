import http.server
import json
import os

PORT = 8000
BIND_ADDRESS = '127.0.0.1'
DIRECTORY = os.path.dirname(os.path.abspath(__file__))

class TCGHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DIRECTORY, **kwargs)

    # This handles the "Pre-flight" check browsers do before a POST
    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

    def do_GET(self):
        # We intercept GET to add the CORS header so the Overlay can read the JSON
        if self.path.startswith('/stream_data.json'):
            self.send_response(200)
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Content-Type', 'application/json')
            self.send_header('Cache-Control', 'no-store, no-cache, must-revalidate')
            self.end_headers()
            
            json_path = os.path.join(DIRECTORY, 'stream_data.json')
            if os.path.exists(json_path):
                with open(json_path, 'rb') as f:
                    self.wfile.write(f.read())
            else:
                self.wfile.write(b'{}')
            return
        
        # For all other files (HTML/CSS), serve normally but add CORS
        return super().do_GET()

    def end_headers(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        super().end_headers()

    def do_POST(self):
        if self.path == '/update-data':
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            
            try:
                json.loads(post_data) # Validate
                json_path = os.path.join(DIRECTORY, 'stream_data.json')
                with open(json_path, 'wb') as f:
                    f.write(post_data)
                    
                self.send_response(200)
                self.send_header('Access-Control-Allow-Origin', '*')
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
    print(f"Server running with CORS enabled at http://{BIND_ADDRESS}:{PORT}")
    httpd.serve_forever()
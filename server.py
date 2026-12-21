import http.server
import json
import os

import card_index

PORT = 8000
BIND_ADDRESS = '127.0.0.1'
DIRECTORY = os.path.dirname(os.path.abspath(__file__))
INDEX_PATH = os.path.join(DIRECTORY, 'card_index.json')

class TCGHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DIRECTORY, **kwargs)

    def end_headers(self):
        # 1. Look through the headers we are about to send
        # 2. Delete any existing 'Access-Control-Allow-Origin' to prevent doubles
        self._headers_buffer = [h for h in self._headers_buffer 
                                if not h.startswith(b'Access-Control-Allow-Origin')]
        
        # 3. Add the clean, single header
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.send_header('Cache-Control', 'no-store, no-cache, must-revalidate')
        
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(200)
        self.end_headers()

    def _send_json(self, code, obj):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path.split('?')[0] in ('/', '/index.html'):
            self.send_response(302)
            self.send_header('Location', '/control.html')
            self.end_headers()
        elif self.path.split('?')[0] == '/index-status':
            self._send_json(200, card_index.get_status())
        else:
            super().do_GET()

    def do_POST(self):
        if self.path == '/refresh-index':
            card_index.ensure_index(INDEX_PATH, force=True)
            self._send_json(202, card_index.get_status())
        elif self.path == '/update-data':
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            
            try:
                # Basic validation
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
        else:
            self._send_json(404, {'error': 'not found'})

if __name__ == '__main__':
    # Force the working directory to where the script is
    os.chdir(DIRECTORY)
    
    server_address = (BIND_ADDRESS, PORT)
    httpd = http.server.HTTPServer(server_address, TCGHandler)
    
    print(f"--- TCG HEADER-SAFE SERVER ---")
    print(f"Running at: http://{BIND_ADDRESS}:{PORT}")
    print(f"Directory: {DIRECTORY}")

    # Build/refresh the Standard card index in the background (needs internet).
    card_index.ensure_index(INDEX_PATH)
    print('Card index: checking in the background (status at /index-status)')
    
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down.")
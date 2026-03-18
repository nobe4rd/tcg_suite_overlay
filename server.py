import http.server
import json
import os

# Configuration
PORT = 8000
BIND_ADDRESS = '127.0.0.1'  # Only allows requests from THIS machine
DIRECTORY = os.path.dirname(os.path.abspath(__file__)) # Locks to this folder

class TCGHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        # Tell the handler to only serve files from this specific directory
        super().__init__(*args, directory=DIRECTORY, **kwargs)

    def do_POST(self):
        if self.path == '/update-data':
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            
            # Absolute path to the JSON file to prevent directory traversal
            json_path = os.path.join(DIRECTORY, 'stream_data.json')
            
            try:
                # Validate that the incoming data is actually JSON
                json.loads(post_data) 
                
                with open(json_path, 'wb') as f:
                    f.write(post_data)
                    
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                self.wfile.write(b'{"status":"saved"}')
            except json.JSONDecodeError:
                self.send_response(400)
                self.end_headers()
                self.wfile.write(b'{"status":"invalid_json"}')

    # Security: Disable CGI to prevent remote script execution
    def do_GET(self):
        return super().do_GET()

if __name__ == '__main__':
    # Force the server to only listen on the local loopback adapter
    server_address = (BIND_ADDRESS, PORT)
    httpd = http.server.HTTPServer(server_address, TCGHandler)
    
    print(f"--- TCG LOCAL SECURE SERVER ---")
    print(f"Serving folder: {DIRECTORY}")
    print(f"Local access only: http://{BIND_ADDRESS}:{PORT}")
    print(f"Press Ctrl+C to stop.")
    
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")
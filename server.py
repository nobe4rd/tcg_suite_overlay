import http.server
import json
import os

PORT = 8000

class TCGHandler(http.server.SimpleHTTPRequestHandler):
    def do_POST(self):
        if self.path == '/update-data':
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            
            # Write the data to a physical JSON file
            with open('stream_data.json', 'wb') as f:
                f.write(post_data)
                
            self.send_response(200)
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(b'{"status":"success"}')

print(f"Server started at http://127.0.0.1:{PORT}")
http.server.HTTPServer(('127.0.0.1', PORT), TCGHandler).serve_forever()
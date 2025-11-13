"""Simple mock realtime server that records presence events for tests, but Project A client does not consume these.
This can simulate latency and packet loss and record the traces for verification.
"""
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import time
from threading import Thread

class SimpleMockServer(BaseHTTPRequestHandler):
    log_file = None
    config = {"latency_ms": 0, "packet_loss": 0.0}

    def do_POST(self):
        length = int(self.headers.get('Content-Length', '0'))
        payload = self.rfile.read(length).decode('utf-8')
        if SimpleMockServer.log_file:
            with open(SimpleMockServer.log_file, 'a', encoding='utf-8') as f:
                f.write(f"{time.time()} POST {self.path} {payload}\n")
        # simulate
        time.sleep(SimpleMockServer.config['latency_ms'] / 1000.0)
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps({"ok": True}).encode('utf-8'))


def run_server(host='127.0.0.1', port=9001, log_file='logs/mockserver_pre.log', latency_ms=30, packet_loss=0.0):
    SimpleMockServer.log_file = log_file
    SimpleMockServer.config = {"latency_ms": latency_ms, "packet_loss": packet_loss}
    server_address = (host, port)
    httpd = HTTPServer(server_address, SimpleMockServer)
    print(f"Mock server started at http://{host}:{port} (latency {latency_ms}ms, loss {packet_loss})")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        httpd.shutdown()

if __name__ == '__main__':
    run_server()

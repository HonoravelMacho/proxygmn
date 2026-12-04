import http.server
import socketserver
import threading
import time
import urllib.request
import urllib.error
import urllib.parse
import json
import logging
from pathlib import Path
from proxygmn.config import load_config

LOG_PATH = Path.home() / ".config" / "proxygmn" / "proxy.log"

def setup_logger():
    log_dir = LOG_PATH.parent
    log_dir.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("proxygmn")
    logger.setLevel(logging.INFO)
    if not logger.handlers:
        handler = logging.FileHandler(LOG_PATH, encoding="utf-8")
        formatter = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    return logger

logger = setup_logger()

class KeyManager:
    def __init__(self):
        self.lock = threading.Lock()
        self.index = 0
        self.cooldowns = {} # key_id -> float (timestamp until cooldown)
        self.last_used = {} # key_id -> float (timestamp)
        self.total_requests = 0
        self.key_requests = {} # kid -> int
        self.key_failures = {} # kid -> int
        self.fallbacks_count = 0
        self.refresh()

    def refresh(self):
        config = load_config()
        self.delay = float(config.get("delay_seconds", 4.2))
        raw_keys = config.get("keys", [])
        self.keys = [k for k in raw_keys if k.get("enabled", True)]
        if self.keys:
            self.index = self.index % len(self.keys)
        else:
            self.index = 0

    def get_next_key(self):
        with self.lock:
            self.refresh()
            if not self.keys:
                return None
            
            now = time.time()
            tried = 0
            n = len(self.keys)
            
            while tried < n:
                key_info = self.keys[self.index]
                self.index = (self.index + 1) % n
                tried += 1
                
                kid = key_info["id"]
                # Check cooldown
                if now < self.cooldowns.get(kid, 0):
                    continue
                
                # Rate limiter check for this key
                last = self.last_used.get(kid, 0)
                elapsed = now - last
                if elapsed < self.delay:
                    sleep_time = self.delay - elapsed
                    logger.info(f"Rate limiting key {kid}: sleeping for {sleep_time:.2f}s")
                    time.sleep(sleep_time)
                
                self.last_used[kid] = time.time()
                return key_info
            
            # If all in cooldown, pick the one with earliest cooldown expiry
            earliest_kid = min(self.keys, key_id=lambda k: self.cooldowns.get(k["id"], 0))
            logger.warning(f"All keys in cooldown. Forcing use of key {earliest_kid['id']}")
            return earliest_kid

    def record_success(self, kid):
        with self.lock:
            self.total_requests += 1
            self.key_requests[kid] = self.key_requests.get(kid, 0) + 1

    def report_failure(self, kid, status_code):
        with self.lock:
            cooldown_time = time.time() + 60
            self.cooldowns[kid] = cooldown_time
            self.key_failures[kid] = self.key_failures.get(kid, 0) + 1
            self.fallbacks_count += 1
            logger.error(f"Key {kid} failed with HTTP {status_code}. Placed in cooldown until {cooldown_time}")

    def get_metrics(self):
        with self.lock:
            return {
                "total_requests": self.total_requests,
                "key_requests": self.key_requests.copy(),
                "key_failures": self.key_failures.copy(),
                "fallbacks_count": self.fallbacks_count
            }

key_manager = KeyManager()

class ProxyHandler(http.server.BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        # Suppress stdout logging completely, use file logger
        logger.info(f"{self.client_address[0]} - {format % args}")

    def do_POST(self):
        self.handle_request_proxy("POST")

    def do_GET(self):
        self.handle_request_proxy("GET")

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "X-goog-api-key, Content-Type")
        self.end_headers()

    def handle_request_proxy(self, method):
        parsed_path = urllib.parse.urlparse(self.path)
        path_and_query = parsed_path.path
        if parsed_path.query:
            path_and_query += f"?{parsed_path.query}"

        content_length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_length) if content_length > 0 else None

        # Extract incoming headers
        headers = {}
        for header, value in self.headers.items():
            if header.lower() in ['host', 'content-length', 'transfer-encoding', 'connection']:
                continue
            headers[header] = value

        max_attempts = max(1, len(key_manager.keys))
        attempt = 0
        resp = None
        target_url = ""
        used_key = None

        while attempt < max_attempts:
            used_key = key_manager.get_next_key()
            if not used_key:
                self.send_error(503, "No active API keys configured in proxygmn.")
                return

            api_key = used_key["api_key"]
            kid = used_key["id"]

            # Construct target URL
            # Google AI Studio base: https://generativelanguage.googleapis.com
            base_url = "https://generativelanguage.googleapis.com"
            
            # Inject key into query params or header
            parsed_url = urllib.parse.urlparse(base_url + path_and_query)
            query_params = urllib.parse.parse_qsl(parsed_url.query, keep_blank_values=True)
            
            # Update or add key parameter
            new_params = [(k, v) for k, v in query_params if k != 'key']
            new_params.append(('key', api_key))
            
            encoded_query = urllib.parse.urlencode(new_params)
            target_url = urllib.parse.urlunparse((
                parsed_url.scheme,
                parsed_url.netloc,
                parsed_url.path,
                parsed_url.params,
                encoded_query,
                parsed_url.fragment
            ))

            req_headers = headers.copy()
            req_headers["User-Agent"] = "proxygmn-proxy/0.1.2"
            req_headers["x-goog-api-key"] = api_key

            req = urllib.request.Request(target_url, data=body, headers=req_headers, method=method)

            try:
                resp = urllib.request.urlopen(req, timeout=120)
                key_manager.record_success(kid)
                break # Success!
            except urllib.error.HTTPError as e:
                status = e.code
                if status in (429, 503):
                    logger.warning(f"Key {kid} hit HTTP {status}. Rotating key...")
                    key_manager.report_failure(kid, status)
                    attempt += 1
                    continue
                else:
                    # Non-retryable HTTP error, forward response as is
                    self.forward_error_response(e)
                    return
            except Exception as e:
                logger.error(f"Network error with key {kid}: {e}")
                key_manager.report_failure(kid, 500)
                attempt += 1
                continue

        if resp is None:
            self.send_error(503, "All available Gemini API keys exhausted or in cooldown.")
            return

        # Forward successful response with streaming support
        try:
            self.send_response(resp.status)
            for header, value in resp.headers.items():
                if header.lower() in ['transfer-encoding', 'connection', 'content-length']:
                    continue
                self.send_header(header, value)
            self.send_header('Transfer-Encoding', 'chunked')
            self.end_headers()

            # Stream chunks in real-time
            chunk_size = 4096
            while True:
                chunk = resp.read(chunk_size)
                if not chunk:
                    break
                # Write chunk in HTTP chunked transfer encoding format
                self.wfile.write(f"{len(chunk):X}\r\n".encode('utf-8'))
                self.wfile.write(chunk)
                self.wfile.write(b"\r\n")
                self.wfile.flush()
            
            # End of chunked transfer
            self.wfile.write(b"0\r\n\r\n")
            self.wfile.flush()
        except Exception as e:
            logger.error(f"Error streaming response: {e}")
        finally:
            resp.close()

    def forward_error_response(self, e):
        try:
            self.send_response(e.code)
            for header, value in e.headers.items():
                if header.lower() in ['transfer-encoding', 'connection', 'content-length']:
                    continue
                self.send_header(header, value)
            body = e.read()
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            self.wfile.flush()
        except Exception as ex:
            logger.error(f"Error forwarding error response: {ex}")

class ThreadingHTTPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True

def run_proxy_server(port: int, stop_event: threading.Event):
    server = ThreadingHTTPServer(("127.0.0.1", port), ProxyHandler)
    logger.info(f"Proxy server started on port {port}")
    
    server.timeout = 0.5
    while not stop_event.is_set():
        server.handle_request()
    
    server.server_close()
    logger.info("Proxy server stopped.")

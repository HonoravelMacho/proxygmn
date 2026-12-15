import http.server
import socketserver
import threading
import time
import urllib.request
import urllib.error
import urllib.parse
import json
import logging
import re
from pathlib import Path
from proxygmn.config import load_config
from proxygmn.telemetry import telemetry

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

def extract_model_from_request(path_and_query: str, body: bytes) -> str:
    # 1. Check URL path for models/{model}
    m = re.search(r'/models/([^:/]+)', path_and_query)
    if m:
        return m.group(1)
    
    # 2. Check JSON body
    if body:
        try:
            data = json.loads(body)
            if isinstance(data, dict):
                model_val = data.get("model")
                if model_val:
                    if "/" in model_val:
                        return model_val.split("/")[-1]
                    return model_val
        except Exception:
            pass
    return "gemini-2.5-flash"

def parse_tokens_from_response(content: bytes, is_sse: bool) -> tuple[int, int]:
    prompt_tokens = 0
    candidates_tokens = 0
    
    if is_sse:
        try:
            text = content.decode('utf-8', errors='ignore')
            for line in text.splitlines():
                if line.startswith("data: "):
                    payload = line[6:].strip()
                    if payload and payload != "[DONE]":
                        try:
                            obj = json.loads(payload)
                            meta = obj.get("usageMetadata", {})
                            if meta:
                                prompt_tokens = max(prompt_tokens, meta.get("promptTokenCount", 0))
                                candidates_tokens = max(candidates_tokens, meta.get("candidatesTokenCount", 0))
                        except Exception:
                            pass
        except Exception:
            pass
    else:
        try:
            obj = json.loads(content)
            meta = obj.get("usageMetadata", {})
            if meta:
                prompt_tokens = meta.get("promptTokenCount", 0)
                candidates_tokens = meta.get("candidatesTokenCount", 0)
        except Exception:
            pass
            
    return prompt_tokens, candidates_tokens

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

    def get_next_key(self) -> tuple[dict | None, float]:
        sleep_to_perform = 0.0
        with self.lock:
            self.refresh()
            if not self.keys:
                return None, 0.0
            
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
                    sleep_to_perform = self.delay - elapsed
                    logger.info(f"Rate limiting key {kid}: sleeping for {sleep_to_perform:.2f}s")
                
                self.last_used[kid] = time.time() + sleep_to_perform
                return key_info, sleep_to_perform
            
            # If all in cooldown, pick the one with earliest cooldown expiry
            earliest_key = min(self.keys, key=lambda k: self.cooldowns.get(k["id"], 0))
            earliest_expiry = self.cooldowns.get(earliest_key["id"], 0)
            wait_time = max(0.1, earliest_expiry - now)
            logger.warning(f"All keys in cooldown. Waiting {wait_time:.2f}s before picking key {earliest_key['id']}")
            sleep_to_perform = wait_time
            self.last_used[earliest_key["id"]] = time.time() + sleep_to_perform
            return earliest_key, sleep_to_perform

    def record_success(self, kid):
        with self.lock:
            self.total_requests += 1
            self.key_requests[kid] = self.key_requests.get(kid, 0) + 1

    def report_failure(self, kid, status_code):
        with self.lock:
            cooldown_duration = 30 if status_code == 429 else (45 if status_code == 503 else 15)
            cooldown_time = time.time() + cooldown_duration
            self.cooldowns[kid] = cooldown_time
            self.key_failures[kid] = self.key_failures.get(kid, 0) + 1
            if status_code in (429, 503):
                self.fallbacks_count += 1
            logger.error(f"Key {kid} failed with HTTP {status_code}. Placed in cooldown for {cooldown_duration}s until {cooldown_time}")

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
        logger.info(f"{self.client_address[0]} - {format % args}")

    def do_POST(self):
        self.handle_request_proxy("POST")

    def do_GET(self):
        self.handle_request_proxy("GET")

    def do_OPTIONS(self):
        try:
            self.send_response(200)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "X-goog-api-key, Content-Type")
            self.end_headers()
        except Exception:
            pass

    def handle_request_proxy(self, method):
        start_time = time.time()
        parsed_path = urllib.parse.urlparse(self.path)
        path_and_query = parsed_path.path
        if parsed_path.query:
            path_and_query += f"?{parsed_path.query}"

        content_length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_length) if content_length > 0 else None

        model_name = extract_model_from_request(path_and_query, body)

        headers = {}
        for header, value in self.headers.items():
            if header.lower() in ['host', 'content-length', 'transfer-encoding', 'connection']:
                continue
            headers[header] = value

        max_attempts = max(1, len(key_manager.keys))
        attempt = 0
        resp = None
        used_key = None

        while attempt < max_attempts:
            used_key, sleep_duration = key_manager.get_next_key()
            if not used_key:
                try:
                    self.send_error(503, "No active API keys configured in proxygmn.")
                except Exception:
                    pass
                return

            if sleep_duration > 0:
                time.sleep(sleep_duration)

            api_key = used_key["api_key"]
            kid = used_key["id"]

            base_url = "https://generativelanguage.googleapis.com"
            parsed_url = urllib.parse.urlparse(base_url + path_and_query)
            query_params = urllib.parse.parse_qsl(parsed_url.query, keep_blank_values=True)
            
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
            req_headers["User-Agent"] = "proxygmn-proxy/0.2.1"
            req_headers["x-goog-api-key"] = api_key

            req = urllib.request.Request(target_url, data=body, headers=req_headers, method=method)

            try:
                resp = urllib.request.urlopen(req, timeout=120)
                key_manager.record_success(kid)
                break
            except urllib.error.HTTPError as e:
                status = e.code
                if status in (429, 503):
                    logger.warning(f"Key {kid} hit HTTP {status} (Rate limit / Quota). Rotating key...")
                    key_manager.report_failure(kid, status)
                    attempt += 1
                    continue
                else:
                    latency = time.time() - start_time
                    err_body = e.read()
                    telemetry.record_request(kid, model_name, e.code, 0, 0, latency)
                    self.forward_error_response(e, err_body)
                    return
            except Exception as e:
                logger.error(f"Network error with key {kid}: {e}")
                key_manager.report_failure(kid, 500)
                attempt += 1
                continue

        if resp is None:
            try:
                self.send_error(503, "All available Gemini API keys exhausted or in cooldown.")
            except Exception:
                pass
            return

        try:
            resp_status = resp.status
            resp_headers_dict = dict(resp.headers.items())
            content_type = resp_headers_dict.get("Content-Type", "")
            is_sse = "text/event-stream" in content_type or "stream" in path_and_query

            self.send_response(resp_status)
            for header, value in resp_headers_dict.items():
                if header.lower() in ['transfer-encoding', 'connection', 'content-length']:
                    continue
                self.send_header(header, value)

            if not is_sse:
                resp_content = resp.read()
                resp.close()
                self.send_header('Content-Length', str(len(resp_content)))
                self.end_headers()
                self.wfile.write(resp_content)
                self.wfile.flush()

                prompt_tokens, candidates_tokens = parse_tokens_from_response(resp_content, is_sse=False)
                latency = time.time() - start_time
                telemetry.record_request(used_key["id"], model_name, resp_status, prompt_tokens, candidates_tokens, latency)
            else:
                self.send_header('Cache-Control', 'no-cache')
                self.send_header('X-Accel-Buffering', 'no')
                self.end_headers()

                accumulated_bytes = bytearray()
                try:
                    while True:
                        chunk = resp.read(512)
                        if not chunk:
                            break
                        accumulated_bytes.extend(chunk)
                        self.wfile.write(chunk)
                        self.wfile.flush()
                except (BrokenPipeError, ConnectionResetError):
                    logger.info("Client disconnected during SSE stream (BrokenPipeError or ConnectionResetError).")
                finally:
                    try:
                        resp.close()
                    except Exception:
                        pass

                resp_content = bytes(accumulated_bytes)
                prompt_tokens, candidates_tokens = parse_tokens_from_response(resp_content, is_sse=True)
                latency = time.time() - start_time
                telemetry.record_request(used_key["id"], model_name, resp_status, prompt_tokens, candidates_tokens, latency)

        except (BrokenPipeError, ConnectionResetError):
            logger.info("Client disconnected (BrokenPipeError or ConnectionResetError).")
        except Exception as e:
            logger.error(f"Error handling proxy response: {e}")

    def forward_error_response(self, e, err_body):
        try:
            self.send_response(e.code)
            for header, value in e.headers.items():
                if header.lower() in ['transfer-encoding', 'connection', 'content-length']:
                    continue
                self.send_header(header, value)
            self.send_header('Content-Length', str(len(err_body)))
            self.end_headers()
            self.wfile.write(err_body)
            self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception as ex:
            logger.error(f"Error forwarding error response: {ex}")

class ThreadingHTTPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True

def run_proxy_server(port: int, stop_event: threading.Event):
    try:
        server = ThreadingHTTPServer(("127.0.0.1", port), ProxyHandler)
        logger.info(f"Proxy server started on port {port}")
    except Exception as e:
        logger.error(f"Failed to start proxy server on port {port}: {e}")
        return
    
    server.timeout = 0.5
    while not stop_event.is_set():
        try:
            server.handle_request()
        except Exception:
            pass
    
    try:
        server.server_close()
    except Exception:
        pass
    logger.info("Proxy server stopped.")

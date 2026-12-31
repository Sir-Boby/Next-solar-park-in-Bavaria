"""Downloads are tested against a small server on this computer."""
import hashlib
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from download import check_md5, download

CONTENT = b"0123456789" * 100


class Handler(BaseHTTPRequestHandler):
    def do_HEAD(self):
        self.send_response(200)
        self.send_header("Content-Length", str(len(CONTENT)))
        self.end_headers()

    def do_GET(self):
        body, status = CONTENT, 200
        if self.path.endswith("md5"):
            body = hashlib.md5(CONTENT).hexdigest().encode() + b"  file"
        elif self.path == "/resumable":
            start = int(self.headers["Range"].removeprefix("bytes=").rstrip("-"))
            body, status = CONTENT[start:], 206
            if start >= len(CONTENT):  # the register server does this
                body, status = b"<html>Request Rejected</html>", 200
        self.send_response(status)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


@pytest.fixture
def server():
    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()


@pytest.mark.parametrize("already_there", [0, 400, len(CONTENT)])
def test_download_continues_where_it_stopped(server, tmp_path, already_there):
    path = tmp_path / "file"
    path.write_bytes(CONTENT[:already_there])
    download(f"{server}/resumable", path)
    assert path.read_bytes() == CONTENT


def test_server_without_resume_does_not_double_the_file(server, tmp_path):
    path = tmp_path / "file"
    path.write_bytes(CONTENT[:400])
    download(f"{server}/plain", path)
    assert path.read_bytes() == CONTENT


def test_md5_stops_on_a_changed_file(server, tmp_path):
    path = tmp_path / "file"
    path.write_bytes(CONTENT)
    check_md5(path, f"{server}/md5")
    path.write_bytes(CONTENT + b"x")
    with pytest.raises(SystemExit):
        check_md5(path, f"{server}/md5")

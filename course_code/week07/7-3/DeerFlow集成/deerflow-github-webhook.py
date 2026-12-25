#!/usr/bin/env python3
"""在 macOS 本机检查 DeerFlow Webhook。只有 --start 才会启动公网临时隧道。"""

import argparse
import hashlib
import hmac
import http.client
import json
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import uuid
from contextlib import contextmanager

ROOT = Path(__file__).resolve().parent.parent
ROUTE = "/api/webhooks/github"
LOCAL = "127.0.0.1"
PORT = 12026

# 单独运行的本地 Nginx。仅允许固定的请求路径和上游，不转发 Cookie 或授权头。
CONFIG = r"""
daemon off;
pid nginx.pid;
error_log stderr error;
events { worker_connections 128; }
http {
    access_log off;
    client_body_temp_path body;
    proxy_temp_path proxy;
    fastcgi_temp_path fastcgi;
    uwsgi_temp_path uwsgi;
    scgi_temp_path scgi;
    server {
        listen 127.0.0.1:12026;
        server_name _;
        client_max_body_size 25m;
        client_body_timeout 10s;
        if ($request_uri != "/api/webhooks/github") { return 404; }
        location = /api/webhooks/github {
            if ($request_method != POST) { return 405; }
            proxy_pass_request_headers off;
            proxy_set_header Host 127.0.0.1:2026;
            proxy_set_header Content-Type application/json;
            proxy_set_header X-GitHub-Event $http_x_github_event;
            proxy_set_header X-GitHub-Delivery $http_x_github_delivery;
            proxy_set_header X-Hub-Signature-256 $http_x_hub_signature_256;
            proxy_connect_timeout 2s;
            proxy_read_timeout 9s;
            proxy_pass http://127.0.0.1:2026/api/webhooks/github;
        }
        location / { return 404; }
    }
}
"""


@contextmanager
def child(command, **kwargs):
    proc = subprocess.Popen(command, start_new_session=True, **kwargs)
    try:
        yield proc
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()


def request(method, path, want, body=b"", headers=None):
    conn = http.client.HTTPConnection(LOCAL, PORT, timeout=10)
    try:
        conn.request(method, path, body=body, headers=headers or {})
        result = conn.getresponse()
        if result.status != want:
            raise RuntimeError(f"{method} {path} 返回 {result.status}，预期 {want}。请检查 DeerFlow 的 2026 端口、频道和密钥。")
        print(f"{method} {path} → {want}", flush=True)
        return result.read(16384)
    finally:
        conn.close()


def check():
    # 仅使用本工作区 .env 中的本地密钥为 ping 签名。密钥不会写入子进程参数或隧道。
    raw = (ROOT / ".env").read_text(encoding="utf-8")
    values = re.findall(r"(?m)^GITHUB_WEBHOOK_SECRET=([a-fA-F0-9]{64})[ \t]*$", raw)
    if len(values) != 1:
        raise RuntimeError("未找到工作区生成的 64 位十六进制 GITHUB_WEBHOOK_SECRET，请检查 .env。")
    request("GET", "/", 404)
    request("POST", "/api/mcp/config", 404)
    request("GET", ROUTE, 405)
    body = b'{"zen":"DeerFlow local tunnel check"}'
    headers = {"X-GitHub-Event": "ping", "X-GitHub-Delivery": str(uuid.uuid4()),
               "Content-Type": "application/json", "X-Hub-Signature-256": "sha256=" + "0" * 64}
    request("POST", ROUTE, 401, body, headers)
    headers["X-GitHub-Delivery"] = str(uuid.uuid4())
    headers["X-Hub-Signature-256"] = "sha256=" + hmac.new(values[0].encode(), body, hashlib.sha256).hexdigest()
    res = json.loads(request("POST", ROUTE, 200, body, headers))
    dispatch = res.get("dispatch") or {}
    if not (res.get("ok") and res.get("handled") and res.get("event") == "ping"
            and res.get("delivery") == headers["X-GitHub-Delivery"] and dispatch.get("fired_agents") == []):
        raise RuntimeError("请检查 GitHub Channel 是否已经启用。")
    print("本机检查通过。入口只转发 GitHub Webhook，测试 ping 未触发 Agent。", flush=True)


def show_url(stream):
    for line in stream:
        found = re.search(r"https://[a-z0-9-]+\.trycloudflare\.com\b", line)
        if found:
            print("\nGitHub App → General → Webhook URL\n" + found[0] + ROUTE + "\n", flush=True)
        elif "Registered tunnel connection" in line:
            print("隧道已连接。请保持此终端运行，按 Ctrl+C 关闭。", flush=True)
        elif "ERR" in line or "failed" in line.lower():
            print(line.strip(), file=sys.stderr, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="只做本机检查并退出（默认）")
    mode.add_argument("--start", action="store_true", help="检查通过后启动 Cloudflare Quick Tunnel，公开 Webhook 端点")
    mode.add_argument("--local", action="store_true", help="持续运行本机 127.0.0.1:12026，供自有域名隧道连接")
    args = parser.parse_args()
    nginx = shutil.which("nginx")
    cloudflared = shutil.which("cloudflared")
    if not nginx:
        raise RuntimeError("未找到 nginx，可先执行 brew install nginx。")
    if args.start and not cloudflared:
        raise RuntimeError("未找到 cloudflared，请先执行 brew install cloudflared。")
    with tempfile.TemporaryDirectory(prefix="deerflow-hook-") as folder:
        base = Path(folder)
        (base / "nginx.conf").write_text(CONFIG, encoding="utf-8")
        cmd = [nginx, "-e", "stderr", "-p", folder + "/", "-c", str(base / "nginx.conf")]
        with child(cmd) as proxy:
            # 等待本次启动的 Nginx 取得端口，避免把隧道连到恰好占用该端口的其他服务。
            for _ in range(80):
                pid = base / "nginx.pid"
                if proxy.poll() is not None:
                    raise RuntimeError("本地代理启动失败，请检查端口 12026 是否被占用。")
                if pid.exists() and pid.read_text().strip() == str(proxy.pid):
                    break
                time.sleep(0.05)
            else:
                raise RuntimeError("启动本地代理超时。")
            check()
            if args.local:
                print(f"本地入口 http://{LOCAL}:{PORT} 已就绪，按 Ctrl+C 停止。", flush=True)
                proxy.wait()
                raise RuntimeError("本地代理已退出。")
            if not args.start:
                return
            print("正在启动 Cloudflare 临时隧道，按 Ctrl+C 停止。", flush=True)
            with child([cloudflared, "tunnel", "--url", f"http://{LOCAL}:{PORT}"],
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace") as tunnel:
                threading.Thread(target=show_url, args=(tunnel.stdout,), daemon=True).start()
                while proxy.poll() is None and tunnel.poll() is None:
                    time.sleep(0.25)
                raise RuntimeError("本地代理或隧道已退出，请检查网络连接和上方提示。")


def interrupted(*_args):
    raise KeyboardInterrupt


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, interrupted)
    signal.signal(signal.SIGHUP, interrupted)
    try:
        main()
    except KeyboardInterrupt:
        print("\n已停止本次运行。")
    except (OSError, RuntimeError, ValueError, http.client.HTTPException) as exc:
        sys.exit(f"检查未通过，未保留本次隧道。{exc}")

#!/usr/bin/env python3
"""自动把用户脚本安装进 ScriptCat（幂等、离线可靠、自动取最新）。
用法: install_scriptcat_script.py <user_data_dir> [script_url_or_local_path]
机制:
  1. 取脚本内容（远程 URL 用 urllib 下载=每次最新；或本地文件）
  2. 起本地 HTTP 服务(带 ACAO:*) 在 127.0.0.1:<port>/script.user.js
  3. 无头 chromium 加载 /app/extensions/scriptcat，导航到
     chrome-extension://<id>/src/install.html?url=http://127.0.0.1:<port>/script.user.js
     (url 参数必须 RAW 未编码，ScriptCat 直接 new URL 且不解码)
  4. 点「安装」按钮；装完关服务。
脚本装在目标 profile 的 ScriptCat 里，多账号各自隔离。
"""
import sys, os, time, json, subprocess, signal, urllib.request, urllib.parse, socket, base64, struct, threading, http.server

SCRIPTCAT_ID = "eflkdikabffkjhhndpmlggcgiifnjbdk"
# 脚本源：Gitea raw（唯一真源）。脚本猫安装/更新都走这里，与商店无关。
DEFAULT = os.getenv(
    "ZHUQUE_SCRIPT_SOURCE",
    "https://gitea.zh-cc.top/lilonglong/microsoft_rewards/raw/branch/main/microsoft-rewards.user.js",
)
SCRIPT_CONTENT = b""

def get_json(url):
    return json.loads(urllib.request.urlopen(url, timeout=10).read())

def free_port():
    for p in range(19100, 19600):
        try:
            s = socket.socket(); s.bind(("127.0.0.1", p)); s.close(); return p
        except OSError:
            continue
    raise SystemExit("no free port")

class _Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.end_headers()
        self.wfile.write(SCRIPT_CONTENT)
    def log_message(self, *a):
        pass

def start_server(content, port):
    global SCRIPT_CONTENT
    SCRIPT_CONTENT = content
    srv = http.server.HTTPServer(("127.0.0.1", port), _Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv

def ws_connect(wsurl):
    host, path = wsurl.split("//", 1)[1].split("/", 1)
    host, p = host.split(":") if ":" in host else (host, "80")
    s = socket.create_connection((host, int(p)), timeout=5); s.settimeout(3)
    key = base64.b64encode(os.urandom(16)).decode()
    s.send(("GET /%s HTTP/1.1\r\nHost: %s\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
            "Sec-WebSocket-Key: %s\r\nSec-WebSocket-Version: 13\r\n\r\n" % (path, host, key)).encode())
    resp = b""
    while b"\r\n\r\n" not in resp:
        c = s.recv(4096)
        if not c: break
        resp += c
    return s

def ws_send(s, msg):
    data = msg.encode(); ln = len(data); h = bytes([0x81])
    if ln < 126: h += bytes([0x80 | ln])
    elif ln < 65536: h += bytes([0x80 | 126]) + struct.pack("!H", ln)
    else: h += bytes([0x80 | 127]) + struct.pack("!Q", ln)
    mask = os.urandom(4); s.sendall(h + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(data)))

def ws_recv(s):
    try: hdr = s.recv(2)
    except socket.timeout: return None
    if len(hdr) < 2: return None
    op = hdr[0] & 0x0f; ln = hdr[1] & 0x7f
    if ln == 126: ln = struct.unpack("!H", s.recv(2))[0]
    elif ln == 127: ln = struct.unpack("!Q", s.recv(8))[0]
    pl = b""
    while len(pl) < ln: pl += s.recv(ln - len(pl))
    return pl

def cdp(s, method, params=None, cid=1):
    ws_send(s, json.dumps({"id": cid, "method": method, "params": params or {}}))
    deadline = time.time() + 8
    while time.time() < deadline:
        pl = ws_recv(s)
        if pl:
            try:
                m = json.loads(pl)
                if m.get("id") == cid:
                    return m.get("result")
            except Exception: pass
        time.sleep(0.2)
    return None

def load_script_content(script):
    """本地文件直接读；远程 URL 用 urllib 下载（不受 CORS 限制），失败回退镜像内脚本。"""
    if script.startswith("/") and os.path.isfile(script):
        with open(script, "rb") as f:
            return f.read()
    try:
        req = urllib.request.Request(script, headers={
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/151.0 Safari/537.36"})
        return urllib.request.urlopen(req, timeout=20).read()
    except Exception as e:
        print("download failed:", e, flush=True)
        baked = "/app/scripts/bing.user.js"
        if os.path.isfile(baked):
            with open(baked, "rb") as f:
                return f.read()
        raise

def enable_scriptcat_scripting(ud):
    """开启 ScriptCat 扩展的「允许用户脚本」开关（Chrome 偏好键 allowed_scripting），
    使装好的用户脚本可被 ScriptCat 执行。脚本本身在 ScriptCat 列表里的「启用」仍由用户手动。"""
    pref = os.path.join(ud, "Default", "Preferences")
    if not os.path.exists(pref):
        return
    try:
        with open(pref) as f:
            d = json.load(f)
        d.setdefault("extensions", {}).setdefault("settings", {})
        d["extensions"]["settings"].setdefault(SCRIPTCAT_ID, {})["allowed_scripting"] = True
        with open(pref, "w") as f:
            json.dump(d, f)
        print("ENABLED allowed_scripting", flush=True)
    except Exception as e:
        print("enable_scripting failed:", e, flush=True)


def enable_developer_mode(ud):
    """开启扩展「开发者模式」(chrome://extensions 右上角开关)，便于 ScriptCat 以解包方式运行用户脚本。"""
    pref = os.path.join(ud, "Default", "Preferences")
    if not os.path.exists(pref):
        return
    try:
        with open(pref) as f:
            d = json.load(f)
        d.setdefault("extensions", {}).setdefault("ui", {})["developer_mode"] = True
        with open(pref, "w") as f:
            json.dump(d, f)
        print("ENABLED developer_mode", flush=True)
    except Exception as e:
        print("enable_developer_mode failed:", e, flush=True)


def main():
    ud = sys.argv[1] if len(sys.argv) > 1 else "/tmp/install_test_profile"
    marker = os.path.join(ud, ".scriptcat_installed")
    if os.path.exists(marker):
        print("ALREADY_INSTALLED skip", flush=True)
        return 0
    script = sys.argv[2] if len(sys.argv) > 2 else DEFAULT
    content = load_script_content(script)
    srv_port = free_port()
    srv = start_server(content, srv_port)
    time.sleep(1)
    dbg_port = free_port()
    proc = subprocess.Popen(["chromium", "--headless=new", "--no-sandbox", "--disable-gpu",
        "--lang=zh-CN", "--accept-lang=zh-CN,zh,en-US,en",
        f"--user-data-dir={ud}", "--load-extension=/app/extensions/scriptcat",
        f"--remote-debugging-port={dbg_port}", "about:blank"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    try:
        time.sleep(5)
        targets = [t for t in get_json(f"http://127.0.0.1:{dbg_port}/json") if t.get("type") == "page"]
        s = ws_connect(targets[0]["webSocketDebuggerUrl"])
        cdp(s, "Runtime.enable")
        # url 参数必须 RAW（ScriptCat 直接 new URL 不解码）；本地服务同机无 CORS 问题
        nav = ("chrome-extension://" + SCRIPTCAT_ID + "/src/install.html?url=http://127.0.0.1:"
               + str(srv_port) + "/script.user.js")
        print("NAV:", nav, flush=True)
        cdp(s, "Page.navigate", {"url": nav})
        time.sleep(8)
        click_js = r"""(function(){
          var btns=document.querySelectorAll('button,[role=button],a.btn,.arco-btn');
          for(var i=0;i<btns.length;i++){var t=(btns[i].textContent||'').trim();
            if(/安装/.test(t)&&!/已安装/.test(t)){btns[i].click();return 'clicked:'+t;}}
          return 'no-install-button';})()"""
        r = cdp(s, "Runtime.evaluate", {"expression": click_js, "returnByValue": True})
        clicked = (r or {}).get("result", {}).get("value")
        print("CLICK:", clicked, flush=True)
        time.sleep(6)
        chk = cdp(s, "Runtime.evaluate", {"expression":
            "document.body?document.body.innerText.slice(0,400):''", "returnByValue": True})
        txt = (chk or {}).get("result", {}).get("value") or ""
        print("PAGE_TAIL:", repr(txt[-260:]), flush=True)
        ok = clicked and clicked.startswith("clicked")
        if any(k in txt for k in ("安装成功", "已安装", "成功", "完成", "更新")):
            ok = True
        print("RESULT:", "INSTALLED" if ok else "UNKNOWN", flush=True)
        rc = 0 if ok else 2
    finally:
        try:
            os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
        except Exception:
            try: proc.terminate()
            except Exception: pass
        try: proc.wait(timeout=8)
        except Exception:
            try: os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
            except Exception: pass
        try: srv.shutdown()
        except Exception: pass
    if ok:
        enable_developer_mode(ud)
        enable_scriptcat_scripting(ud)
        try: open(marker, "w").close()
        except Exception: pass
    return rc

if __name__ == "__main__":
    sys.exit(main())

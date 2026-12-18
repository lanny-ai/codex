"""Owner-only, isolated Codex app-server sessions. No API credentials or shared login."""
import json
import os
import queue
import re
import secrets
import shutil
import subprocess
import tempfile
import threading
import time
from pathlib import Path
from urllib.parse import urlsplit

from library import TOOLS, instructions

IDLE = 1800
LOGIN_TIMEOUT = 900


class Problem(Exception):
    pass


class Client:
    """Use only the official stdio protocol. Never inherit a workspace login."""
    def __init__(self):
        exe = shutil.which("codex") or "/opt/codex/bin/codex"
        self.temp = tempfile.TemporaryDirectory(prefix="room-private-")
        base = Path(self.temp.name)
        self.cwd = str(base / "empty")
        home = base / "home"
        home.mkdir(mode=0o700)
        Path(self.cwd).mkdir(mode=0o700)
        self.events = queue.Queue()
        self.seq = 0
        config = ['cli_auth_credentials_store="ephemeral"', 'forced_login_method="chatgpt"',
                  'sandbox_mode="read-only"', 'approval_policy="never"', 'web_search="disabled"',
                  'history.persistence="none"', 'analytics.enabled=false', 'feedback.enabled=false']
        for flag in ("apps", "plugins", "shell_tool", "unified_exec", "multi_agent",
                     "multi_agent_v2", "browser_use", "node_repl", "shell_snapshot",
                     "view_image", "image_generation", "code_mode_host", "computer_use",
                     "in_app_browser", "hooks", "remote_plugin", "skill_mcp_dependency_install",
                     "in_app_local_automation", "workspace_dependencies", "skill_search"):
            config.append("features."+flag+"=false")
        cmd = [exe,"app-server"] + [v for option in config for v in ("-c",option)]
        env = dict(PATH="/usr/bin:/bin", HOME=str(home), CODEX_HOME=str(home),
                   TMPDIR=str(base), LANG="C.UTF-8", CODEX_NO_UPDATE="1")
        # Cloud needs its HTTPS route even in the otherwise empty client environment.
        if os.getenv("HTTPS_PROXY"):
            env["HTTPS_PROXY"] = os.environ["HTTPS_PROXY"]
        self.proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                     stderr=subprocess.DEVNULL, env=env, cwd=self.cwd,
                                     start_new_session=True)
        threading.Thread(target=self._listen, daemon=True).start()
        try:
            self.rpc("initialize",{"clientInfo":{"name":"buildroom_private","version":"2.0.0"}})
            self.write({"method":"initialized"})
            if self.account():
                raise Problem("A clean session could not be started.")
        except Exception:
            self.close()
            raise

    def _listen(self):
        try:
            for line in self.proc.stdout:
                self.events.put(json.loads(line))
        except (ValueError,OSError):
            pass
        finally:
            self.events.put(None)

    def write(self,payload):
        data = memoryview((json.dumps(payload,ensure_ascii=False)+"\n").encode())
        while data:
            n = self.proc.stdin.write(data)
            if not n:
                raise Problem("The session ended. Reconnect to continue.")
            data = data[n:]
        self.proc.stdin.flush()

    def event(self,deadline):
        while True:
            try:
                message = self.events.get(timeout=max(0,deadline-time.monotonic()))
            except queue.Empty:
                raise Problem("This step timed out. Reconnect or use the file option.")
            if message is None:
                raise Problem("Codex stopped. Reconnect or use the file option.")
            if "id" in message and "method" in message:
                self.write({"id":message["id"],"error":{"code":-32601,"message":"No external tools in this session."}})
                continue
            return message

    def rpc(self,method,params):
        self.seq += 1
        self.write({"id":self.seq,"method":method,"params":params})
        deadline = time.monotonic()+45
        while True:
            event = self.event(deadline)
            if event.get("id")==self.seq:
                if "error" in event:
                    raise Problem("Codex could not complete this step. Check plan access or use the file option.")
                return event["result"]

    def account(self):
        return self.rpc("account/read",{"refreshToken":False}).get("account")

    def login(self,update):
        request = self.rpc("account/login/start",{"type":"chatgptDeviceCode"})
        url = urlsplit(request["verificationUrl"])
        code = request["userCode"]
        if (request.get("type")!="chatgptDeviceCode" or url.scheme!="https" or url.netloc not in ("auth.openai.com","chatgpt.com")
                or not re.fullmatch("[A-Za-z0-9-]{5,30}",code)):
            raise Problem("The sign-in page could not be verified.")
        update(state="waiting",url=url.geturl(),code=code)
        deadline = time.monotonic()+LOGIN_TIMEOUT
        while True:
            event = self.event(deadline)
            if event.get("method")=="account/login/completed":
                if not event["params"].get("success") or (self.account() or {}).get("type")!="chatgpt":
                    raise Problem("Sign-in was not completed. Check your ChatGPT settings and plan.")
                return

    def turn(self,slug,thread,prompt):
        if (self.account() or {}).get("type")!="chatgpt":
            raise Problem("Sign in with your own ChatGPT subscription to continue.")
        if thread is None:
            thread = self.rpc("thread/start",dict(ephemeral=True,cwd=self.cwd,approvalPolicy="never",
                                sandbox="read-only",baseInstructions=instructions(slug)))["thread"]["id"]
        result = self.rpc("turn/start",{"threadId":thread,"input":[{"type":"text","text":prompt}]})
        turn = result["turn"]["id"]
        deadline = time.monotonic()+240
        messages = {}
        while True:
            event = self.event(deadline)
            fields = event.get("params",{})
            if fields.get("threadId")!=thread:
                continue
            if event.get("method")=="item/completed" and fields.get("turnId")==turn:
                item = fields["item"]
                if item["type"]=="agentMessage":
                    messages[item["id"]] = item
            if event.get("method")=="turn/completed" and fields["turn"]["id"]==turn:
                if fields["turn"]["status"]!="completed":
                    raise Problem("Codex did not finish. Check your subscription limits or use the file option.")
                for item in fields["turn"].get("items",[]):
                    if item["type"]=="agentMessage":
                        messages[item["id"]] = item
                texts = [m["text"] for m in messages.values() if m.get("phase")!="commentary"]
                if not texts:
                    raise Problem("No answer was returned. Try a shorter request.")
                return thread,"\n\n".join(texts)

    def close(self):
        if self.proc.poll() is None:
            self.proc.kill()
        self.proc.wait(timeout=5)
        self.proc.stdin.close()
        self.proc.stdout.close()
        self.temp.cleanup()


class Session:
    def __init__(self):
        self.created = self.used = time.monotonic()
        self.client = self.thread = self.slug = None
        self.lock = threading.RLock()
        self.view = {"state":"connecting"}

    def set(self, **fields):
        with self.lock:
            if self.view["state"]!="closed":
                self.view = fields

    def close(self):
        with self.lock:
            self.view = {"state":"closed"}
            client, self.client = self.client, None
        if client:
            client.close()

    def run(self,slug=None,prompt=None,fresh=False):
        try:
            if not slug:
                client = Client()
                with self.lock:
                    if self.view["state"]=="closed":
                        client.close()
                        return
                    self.client = client
                client.login(self.set)
                self.set(state="ready")
            else:
                thread = self.thread if self.slug==slug and not fresh else None
                self.thread,reply = self.client.turn(slug,thread,prompt)
                self.slug = slug
                self.set(state="answered",slug=slug,reply=reply)
        except Exception as error:
            with self.lock:
                client,self.client = self.client,None
            if client:
                client.close()
            self.set(state="error",error=str(error) if isinstance(error,Problem) else
                     "The subscription client is unavailable. Try again or use your own app.")

    def start(self, *args):
        threading.Thread(target=self.run,args=args,daemon=True).start()


sessions = {}
lock = threading.Lock()


def prune():
    with lock:
        now=time.monotonic()
        stale = [sessions.pop(key) for key,s in list(sessions.items())
                 if now-s.used>IDLE or (s.view["state"] in ("connecting","waiting") and now-s.created>LOGIN_TIMEOUT)]
    for s in stale:
        s.close()


def cleanup_loop():
    while True:
        time.sleep(30)
        prune()


def request(data):
    if not isinstance(data,dict):
        raise Problem("Invalid request.")
    action = data.get("action")
    key = data.get("session")
    if action=="connect":
        with lock:
            if len(sessions)>=4:
                raise Problem("Close an earlier test session or wait for it to expire.")
            key=secrets.token_urlsafe(32)
            s=sessions[key]=Session()
        s.start()
        return {"session":key,"state":"connecting"}
    if not isinstance(key,str):
        raise Problem("Open a new session.")
    with lock:
        s=sessions.get(key)
        if action=="disconnect":
            sessions.pop(key,None)
    if not s:
        return {"state":"closed"}
    if action=="disconnect":
        s.close()
        return {"state":"closed"}
    with s.lock:
        s.used=time.monotonic()
        if action=="status":
            return s.view.copy()
        if action!="send" or s.view["state"] not in ("ready","answered"):
            raise Problem("Finish signing in and wait for the current step to finish.")
        slug,prompt = data.get("slug"),data.get("prompt")
        if not isinstance(slug,str) or slug not in TOOLS or not isinstance(prompt,str) or not 0<len(prompt.strip())<=100000:
            raise Problem("Select a tool and keep the request under 100,000 characters.")
        s.view={"state":"thinking","slug":slug}
        s.start(slug,prompt,data.get("fresh") is True)
        return s.view.copy()

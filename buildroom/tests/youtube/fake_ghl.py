#!/usr/bin/env python3
"""A local stand-in for GoHighLevel's API, for the YouTube Engine tests. Standard library only; 127.0.0.1, a free port.

It answers only the three endpoints in references/ghl-endpoints.md, checks the headers and shapes recorded there
(Authorization: Bearer <token>, Version: v3, the location id in the path, the fields used) and records every call.
Anything else is answered 404 "Cannot <METHOD> <path>" and recorded in `problems`. A create request that is not a draft,
names a schedule date, or is not for one connected YouTube account is a problem too: the client may only ever make a draft.

`fail` makes the next calls answer with those statuses (`fail_write` the next create only); `redirect_to` makes the next
answer a redirect there; `delay` holds each create's answer that many seconds (for the two-runs-at-once test);
`need_media` makes it refuse a draft with no video, the way the real service might (that is not confirmed either way);
`lose_answer` makes the next create succeed on the server and answer 502, so the client cannot know it was made.
`answers` holds (status, body) pairs: each is given as the answer to the next create, and nothing is made on the server
(an answer in a form the client does not know). `hide_details` makes the posts list leave `youtubePostDetails` out, the
way the real list might (its shape is not confirmed), so a look-up by title finds nothing.
"""
import sys
sys.dont_write_bytecode = True  # noqa: E402
import http.server, json, threading, time, urllib.parse  # noqa: E402

TOKEN = "pit-youtube-test-token-0001"
LOC = "LocYouTube00000001"
YT = LOC + "_yt_UCmadeupkitchens0001"
YT2 = LOC + "_yt_UCmadeupsecond00002"
IG = LOC + "_ig_17841400000000001"
ALLOWED = {"type", "accountIds", "summary", "status", "youtubePostDetails", "media"}


class Fake:
    def __init__(self):
        self.calls = []        # (name or "?", method, path, body)
        self.problems = []
        self.fail = []
        self.fail_write = []
        self.redirect_to = None
        self.delay = 0
        self.need_media = False
        self.lose_answer = False
        self.answers = []
        self.hide_details = False
        self.accounts = [{"id": YT, "name": "Made-Up Kitchens", "platform": "youtube", "type": "profile", "isExpired": False, "active": True},
                         {"id": IG, "name": "Made-Up Kitchens IG", "platform": "instagram", "type": "page", "isExpired": False, "active": True}]
        self.posts = []
        self.n = 0
        self.lock = threading.Lock()

    def writes(self):
        return [c for c in self.calls if c[0] == "post_create"]

    def start(self):
        fake = self

        class H(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def send(self, code, obj, headers=None):
                data = json.dumps(obj).encode("utf-8")
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                for k, v in (headers or {}).items():
                    self.send_header(k, v)
                self.send_header("Content-Length", str(len(data)))
                try:
                    self.end_headers()
                    self.wfile.write(data)
                except (BrokenPipeError, ConnectionResetError):  # the client was stopped while its answer was on the way (a test does that on purpose)
                    pass

            def go(self, method):
                n = int(self.headers.get("Content-Length") or 0)
                raw = self.rfile.read(n) if n else b""
                u = urllib.parse.urlparse(self.path)
                with fake.lock:
                    code, obj, hdr, slow = fake.answer(method, u.path, raw, self.headers)
                if slow and fake.delay:
                    time.sleep(fake.delay)
                self.send(code, obj, hdr)

            def do_GET(self):
                self.go("GET")

            def do_POST(self):
                self.go("POST")

            def do_PUT(self):
                self.go("PUT")

            def do_PATCH(self):
                self.go("PATCH")

            def do_DELETE(self):
                self.go("DELETE")

        self.srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        return "http://127.0.0.1:{}".format(self.srv.server_address[1])

    def stop(self):
        self.srv.shutdown()
        self.srv.server_close()

    def bad(self, why):
        self.problems.append(why)
        return 422, {"statusCode": 422, "message": [why], "error": "Unprocessable Entity"}, {}, False

    @staticmethod
    def route(method, path):
        sp = "/social-media-posting/" + LOC
        return {("GET", sp + "/accounts"): "accounts", ("POST", sp + "/posts/list"): "posts_list", ("POST", sp + "/posts"): "post_create"}.get((method, path))

    def answer(self, method, path, raw, headers):
        body = None
        if raw:
            try:
                body = json.loads(raw.decode("utf-8"))
            except ValueError:
                return self.bad("body is not JSON")
        name = self.route(method, path)
        self.calls.append((name or "?", method, path, body))
        if self.redirect_to:
            return 302, {}, {"Location": self.redirect_to + path}, False
        if headers.get("Authorization") != "Bearer " + TOKEN:
            return 401, {"statusCode": 401, "message": "Invalid JWT", "error": "Unauthorized"}, {}, False
        if not name:
            self.problems.append("a call to {} {}, which is not in the endpoint list".format(method, path))
            return 404, {"statusCode": 404, "message": "Cannot {} {}".format(method, path), "error": "Not Found"}, {}, False
        if headers.get("Version") != "v3":
            return self.bad("{}: Version header is {!r}".format(name, headers.get("Version")))
        if self.fail or (self.fail_write and name == "post_create"):
            code = self.fail.pop(0) if self.fail else self.fail_write.pop(0)
            msg = "The token does not have access to this scope" if code == 403 else "fake {}".format(code)
            return code, {"statusCode": code, "message": msg, "error": "fake"}, {"X-RateLimit-Interval-Milliseconds": "10"}, False
        if raw and not (headers.get("Content-Type") or "").startswith("application/json"):
            return self.bad("{}: Content-Type is not JSON".format(name))
        if name == "accounts":
            return 200, {"success": True, "statusCode": 200, "message": "ok", "results": {"accounts": self.accounts, "groups": [], "total": len(self.accounts)}}, {}, False
        if name == "posts_list":
            if not isinstance(body, dict):
                return self.bad("posts/list needs a JSON body")
            for k in ("skip", "limit"):
                if k in body and not isinstance(body[k], str):
                    return self.bad("{} must be a numeric string".format(k))
            skip, limit = int(body.get("skip") or "0"), int(body.get("limit") or "10")
            wanted = str(body.get("accounts") or "").split(",")
            mine = [p for p in self.posts if p.get("accountId") in wanted]
            if self.hide_details:
                mine = [{k: v for k, v in p.items() if k != "youtubePostDetails"} for p in mine]
            return 201, {"success": True, "statusCode": 201, "message": "ok", "results": {"posts": mine[skip:skip + limit], "count": len(mine)}}, {}, False
        return self.create(body)

    def create(self, body):
        if not isinstance(body, dict):
            return self.bad("post needs a JSON body")
        if body.get("status") != "draft":
            return self.bad("status {!r}: the client may only ever make a draft".format(body.get("status")))
        extra = sorted(set(body) - ALLOWED)
        if extra:
            return self.bad("fields the client must never send: {}".format(", ".join(extra)))
        if body.get("type") != "post":
            return self.bad("type must be \"post\"")
        ids = body.get("accountIds")
        working = {a["id"] for a in self.accounts if a.get("platform") == "youtube" and not a.get("isExpired") and a.get("active", True)}
        if not (isinstance(ids, list) and len(ids) == 1 and ids[0] in working):
            return self.bad("accountIds must name one connected, working YouTube account")
        det = body.get("youtubePostDetails")
        if not (isinstance(det, dict) and set(det) == {"type", "title", "privacyLevel"} and det["type"] in ("video", "short")
                and isinstance(det["title"], str) and 0 < len(det["title"]) <= 100 and det["privacyLevel"] in ("public", "unlisted", "private")):
            return self.bad("youtubePostDetails needs type video or short, a title of at most 100 characters and a privacyLevel")
        if not isinstance(body.get("summary"), str) or len(body["summary"]) > 5000:
            return self.bad("summary must be text of at most 5,000 characters")
        media = body.get("media")
        if media is not None and not (isinstance(media, list) and len(media) == 1 and isinstance(media[0], dict) and set(media[0]) == {"url", "type"}
                                      and str(media[0]["url"]).startswith("https://") and str(media[0]["type"]).startswith("video/")):
            return self.bad("media must be one item with an https url and a video type")
        if self.answers:  # an answer in some other form; nothing is made
            code, obj = self.answers.pop(0)
            return code, obj, {}, True
        if self.need_media and not media:  # the real service's own rule, if it has one: not a client mistake
            return 422, {"statusCode": 422, "message": ["media is required for a YouTube post"], "error": "Unprocessable Entity"}, {}, False
        self.n += 1
        post = dict(body, _id="{:024x}".format(self.n), accountId=ids[0], locationId=LOC)
        self.posts.append(post)
        if self.lose_answer:
            self.lose_answer = False
            return 502, {"statusCode": 502, "message": "fake 502", "error": "Bad Gateway"}, {}, False
        return 201, {"success": True, "statusCode": 201, "message": "ok", "results": {"post": post}}, {}, True

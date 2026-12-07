#!/usr/bin/env python3
"""A local stand-in for GoHighLevel's API, for the Social Engine tests. Standard library only; 127.0.0.1, a free port.

It answers only the endpoints in references/ghl-endpoints.md, checks the headers and request shapes recorded there
(Authorization: Bearer <token>, Version: v3, the location id, JSON or multipart bodies with the fields used), keeps
everything in memory, and records every call. `fail` makes the next calls answer with an error status; a PUT or DELETE
on a pipeline is refused and recorded in `pipeline_writes`, since the client must never change a pipeline.
"""
import sys
sys.dont_write_bytecode = True  # noqa: E402
import datetime as dt, http.server, json, re, threading, urllib.parse  # noqa: E402

TOKEN = "pit-test-token"
LOC = "LocTest0000000001"
IG = LOC + "_ig_17841400000000001"
FB = LOC + "_fb_102000000000001"
FIELD_TYPES = {"TEXT", "LARGE_TEXT", "NUMERICAL", "PHONE", "MONETORY", "CHECKBOX", "SINGLE_OPTIONS", "MULTIPLE_OPTIONS", "FLOAT",
               "TIME", "DATE", "TEXTBOX_LIST", "FILE_UPLOAD", "SIGNATURE", "RADIO", "URL", "DATE_TIME", "USER", "RICH_TEXT"}


class Fake:
    def __init__(self):
        self.calls = []            # (method, path, body or None)
        self.problems = []         # shape or header problems the client caused
        self.pipeline_writes = []
        self.fail = []             # statuses to answer next, in order (429 with retry headers)
        self.gone = {}             # (method, end of path): (status, message), as when GoHighLevel moves or removes a route
        self.accounts = [
            {"id": IG, "name": "Made-Up Coaching IG", "platform": "instagram", "type": "page", "isExpired": False, "active": True},
            {"id": FB, "name": "Made-Up Coaching Page", "platform": "facebook", "type": "page", "isExpired": False, "active": True}]
        self.posts, self.media, self.tags, self.fields, self.values, self.pipelines = [], [], [], [], [], []
        self.stats = {"totals": {"posts": 3, "likes": 40, "followers": 900, "impressions": 2100, "comments": 9},
                      "breakdowns": {"posts": {"total": 3, "totalChange": 0, "platforms": {}},
                                     "impressions": {"total": 2100, "totalChange": 0, "platforms": {}},
                                     "reach": {"total": 1500, "totalChange": 0, "platforms": {}},
                                     "engagement": {"instagram": {"likes": 30, "comments": 7, "shares": 9, "change": 0},
                                                    "facebook": {"likes": 10, "comments": 2, "shares": 3, "change": 0}}}}
        self.n = 0
        self.lock = threading.Lock()

    def new_id(self):
        self.n += 1
        return "{:024x}".format(self.n)

    def writes(self):
        return [c for c in self.calls if c[0] != "GET" and not c[1].endswith(("/posts/list", "/statistics"))]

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
                self.end_headers()
                self.wfile.write(data)

            def go(self, method):
                n = int(self.headers.get("Content-Length") or 0)
                raw = self.rfile.read(n) if n else b""
                u = urllib.parse.urlparse(self.path)
                q = dict(urllib.parse.parse_qsl(u.query))
                with fake.lock:
                    code, obj, hdr = fake.answer(method, u.path, q, raw, self.headers)
                self.send(code, obj, hdr)

            def do_GET(self):
                self.go("GET")

            def do_POST(self):
                self.go("POST")

            def do_PUT(self):
                self.go("PUT")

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
        return 422, {"statusCode": 422, "message": [why], "error": "Unprocessable Entity"}, {}

    def answer(self, method, path, q, raw, headers):
        ctype = headers.get("Content-Type") or ""
        body = None
        if raw and ctype.startswith("application/json"):
            try:
                body = json.loads(raw.decode("utf-8"))
            except ValueError:
                return self.bad("body is not JSON")
        self.calls.append((method, path, body if body is not None else (q or None)))
        if headers.get("Authorization") != "Bearer " + TOKEN:
            return 401, {"statusCode": 401, "message": "Invalid JWT", "error": "Unauthorized"}, {}
        if headers.get("Version") != "v3":
            return self.bad("Version header is {!r}, not v3".format(headers.get("Version")))
        for (m, end), (code, msg) in self.gone.items():
            if method == m and path.endswith(end):
                return code, {"statusCode": code, "message": msg, "error": "Not Found"}, {}
        if self.fail:
            code = self.fail.pop(0)
            hdr = {"X-RateLimit-Interval-Milliseconds": "10", "X-RateLimit-Remaining": "0"} if code == 429 else {}
            return code, {"statusCode": code, "message": "fake {}".format(code), "error": "fake"}, hdr
        if raw and not ctype.startswith(("application/json", "multipart/form-data")):
            return self.bad("Content-Type {!r}".format(ctype))
        sp = "/social-media-posting/" + LOC
        lp = "/locations/" + LOC
        if path.startswith("/opportunities/pipelines/") or (path == "/opportunities/pipelines" and method in ("PUT", "DELETE")):
            self.pipeline_writes.append((method, path))
            return 405, {"statusCode": 405, "message": "the fake refuses pipeline changes"}, {}
        route = (method, path)
        if route == ("GET", sp + "/accounts"):
            return 200, {"success": True, "statusCode": 200, "message": "ok",
                         "results": {"accounts": self.accounts, "groups": [], "total": len(self.accounts)}}, {}
        if route == ("POST", sp + "/posts/list"):
            if not isinstance(body, dict):
                return self.bad("posts/list needs a JSON body")
            for k in ("skip", "limit"):
                if k in body and not isinstance(body[k], str):
                    return self.bad("{} must be a numeric string".format(k))
            skip, limit = int(body.get("skip") or "0"), int(body.get("limit") or "10")
            return 201, {"success": True, "statusCode": 201, "message": "ok",
                         "results": {"posts": self.posts[skip:skip + limit], "count": len(self.posts)}}, {}
        if route == ("POST", sp + "/posts"):
            return self.create_post(body)
        if route == ("POST", "/social-media-posting/statistics"):
            if q.get("locationId") != LOC:
                return self.bad("statistics needs ?locationId=")
            if not (isinstance(body, dict) and isinstance(body.get("profileIds"), list) and body["profileIds"]
                    and isinstance(body.get("currentRange"), dict) and body["currentRange"].get("startDate") and body["currentRange"].get("endDate")):
                return self.bad("statistics needs profileIds and currentRange.startDate/endDate")
            if any(p not in (IG, FB) for p in body["profileIds"]):
                return self.bad("unknown profile id")
            return 200, {"results": dict(self.stats, dayRange=[], grouping="daily"), "message": "ok", "traceId": "t"}, {}
        if route == ("POST", "/medias/upload-file"):
            if not ctype.startswith("multipart/form-data; boundary="):
                return self.bad("upload must be multipart/form-data")
            if b'name="file"; filename="' not in raw or not (b"\x89PNG" in raw or b"\r\n\r\n\xff\xd8\xff" in raw):
                return self.bad("upload needs a file part (a PNG or JPEG)")
            fid = self.new_id()
            self.media.append(fid)
            ext = "png" if b"\x89PNG" in raw else "jpg"
            return 200, {"fileId": fid, "url": "https://example.com/fake-ghl-media/{}.{}".format(fid, ext)}, {}
        if route == ("GET", lp + "/tags"):
            return 200, {"tags": self.tags}, {}
        if route == ("POST", lp + "/tags"):
            name = str((body or {}).get("name") or "").strip().lower()
            if not name:
                return self.bad("tag needs a name")
            old = next((t for t in self.tags if t["name"] == name), None)
            if old:
                return 400, {"statusCode": 400, "message": "Tag already exists", "meta": {"existingId": old["id"]}}, {}
            self.tags.append({"name": name, "locationId": LOC, "id": self.new_id()})
            return 201, {"tag": self.tags[-1]}, {}
        if route == ("GET", lp + "/customFields"):
            return 200, {"customFields": self.fields}, {}
        if route == ("POST", lp + "/customFields"):
            if not (isinstance(body, dict) and body.get("name") and body.get("dataType") in FIELD_TYPES and body.get("model") in (None, "contact", "opportunity")):
                return self.bad("customFields needs name and a dataType from the list")
            self.fields.append({"id": self.new_id(), "name": body["name"], "dataType": body["dataType"], "model": body.get("model", "contact")})
            return 201, {"customField": self.fields[-1]}, {}
        if route == ("GET", lp + "/custom-values"):
            return 200, {"customValues": self.values}, {}
        if route == ("POST", lp + "/custom-values"):
            if not (isinstance(body, dict) and isinstance(body.get("name"), str) and isinstance(body.get("value"), str)):
                return self.bad("custom value needs name and value")
            if any(v["name"] == body["name"] for v in self.values):
                return 400, {"statusCode": 400, "message": "exists"}, {}
            self.values.append({"id": self.new_id(), "name": body["name"], "value": body["value"], "locationId": LOC})
            return 201, {"customValue": self.values[-1]}, {}
        m = re.fullmatch(re.escape(lp) + r"/custom-values/([\w-]+)", path)
        if m and method == "PUT":
            v = next((x for x in self.values if x["id"] == m.group(1)), None)
            if not v:
                return 404, {"statusCode": 404, "message": "No custom value with this id", "error": "Not Found"}, {}
            if not (isinstance(body, dict) and body.get("name") and isinstance(body.get("value"), str)):
                return self.bad("PUT custom value needs name and value")
            v.update(name=body["name"], value=body["value"])
            return 200, {"customValue": v}, {}
        if route == ("GET", "/opportunities/pipelines"):
            if q.get("locationId") != LOC:
                return self.bad("pipelines needs ?locationId=")
            return 200, {"pipelines": self.pipelines}, {}
        if route == ("POST", "/opportunities/pipelines"):
            st = (body or {}).get("stages")
            if not (isinstance(body, dict) and body.get("name") and body.get("locationId") == LOC and isinstance(st, list) and st
                    and all(isinstance(s, dict) and s.get("name") and isinstance(s.get("position"), int) for s in st)
                    and len({s["position"] for s in st}) == len(st)):
                return self.bad("pipeline needs name, locationId and stages with a name and a unique position")
            if any(p["name"].lower() == body["name"].lower() for p in self.pipelines):
                return 400, {"statusCode": 400, "message": "Pipeline name already exists"}, {}
            pipe = {"id": self.new_id(), "name": body["name"], "locationId": LOC,
                    "stages": [{"id": self.new_id(), "name": s["name"], "position": s["position"]} for s in st]}
            self.pipelines.append(pipe)
            return 201, {"pipeline": pipe}, {}
        return 404, {"statusCode": 404, "message": "Cannot {} {}".format(method, path), "error": "Not Found"}, {}

    def create_post(self, body):
        if not isinstance(body, dict):
            return self.bad("post needs a JSON body")
        st = body.get("status")
        if st not in ("draft", "scheduled"):
            return self.bad("status {!r} (the client may only make drafts or scheduled posts)".format(st))
        ids = body.get("accountIds")
        if not (isinstance(ids, list) and len(ids) == 1 and ids[0] in (IG, FB)):
            return self.bad("accountIds must name one connected account")
        plat = "instagram" if ids[0] == IG else "facebook"
        kind = body.get("type")   # the one field the create-post schema marks required: post, story or reel
        if kind not in ("post", "story", "reel"):
            return self.bad("type is required (post, story or reel)")
        if kind == "reel":
            return self.bad("the client never sends a reel")
        det = body.get(plat + "PostDetails")
        other = body.get(("facebook" if plat == "instagram" else "instagram") + "PostDetails")
        if not (isinstance(det, dict) and det.get("type") == kind) or other is not None:
            return self.bad("{}PostDetails.type must match type".format(plat))
        media = body.get("media")
        if not isinstance(media, list) or any(not (isinstance(x, dict) and str(x.get("url", "")).startswith("https://")
                                                   and x.get("type") in ("image/png", "image/jpeg") and isinstance(x.get("altText"), str)
                                                   and len(x["altText"]) <= 1000) for x in media):
            return self.bad("media items need an https url, image/png or image/jpeg type and altText (alt text, at most 1000 characters)")
        if len(media) > 10:
            return self.bad("more than 10 media items")
        if kind == "story":
            if body.get("summary"):
                return self.bad("a story takes no caption")
            if not media or any(x["type"] != "image/jpeg" for x in media):
                return self.bad("Instagram stories take JPEG images only")
        elif not isinstance(body.get("summary"), str):
            return self.bad("summary must be text")
        if st == "scheduled":
            if not body.get("userId"):
                return self.bad("userId is required for a scheduled post")
            try:
                when = dt.datetime.strptime(body.get("scheduleDate", ""), "%Y-%m-%dT%H:%M:%S.000Z").replace(tzinfo=dt.timezone.utc)
            except ValueError:
                return self.bad("scheduleDate must be ISO")
            if when < dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=1):
                return self.bad("scheduleDate must be at least 1 minute ahead")
            if plat == "instagram" and not media:
                return self.bad("media is required for Instagram")
        post = dict(body, _id=self.new_id(), accountId=ids[0], locationId=LOC, createdBy=body.get("userId") or "UsrTest00000000001")
        self.posts.append(post)
        return 201, {"success": True, "statusCode": 201, "message": "ok", "results": {"post": post}}, {}

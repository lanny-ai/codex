"""Run against the isolated preview with Playwright and Chromium installed."""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

origin = sys.argv[1] if len(sys.argv)>1 else "http://127.0.0.1:3000"
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    for width in [390,1280]:
        page = browser.new_page(viewport={"width":width, "height":940})
        page.set_default_timeout(5000)
        errors,requests = [],[]
        page.on("pageerror",lambda e: errors.append(str(e)))
        page.on("request",lambda r: requests.append((r.method,r.url)))
        page.route("**/*",lambda route: route.continue_() if route.request.url.startswith(origin+"/") else route.abort())
        def visit(path):
            assert page.goto(origin+path).status==200,path
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),path

        # Intercept the entire subscription protocol. Never start a real login or model turn.
        calls=[]
        def session(route):
            data=route.request.post_data_json
            calls.append(data)
            action=data["action"]
            if action=="connect":
                reply=dict(session="browser-fixture",state="connecting")
            elif action=="disconnect":
                reply=dict(state="closed")
            elif action=="send":
                reply=dict(state="thinking")
            elif not any(c["action"]=="send" for c in calls):
                reply=(dict(state="waiting",code="TEST-ONLY",url="https://auth.openai.com/codex/device")
                       if len(calls)==2 else dict(state="ready"))
            else:
                reply=dict(state="answered",slug="os",reply="Fixture answer "+str(sum(c["action"]=="send" for c in calls)))
            route.fulfill(json=reply)
        page.route("**/session",session)
        visit("/")
        page.click("#more")
        page.wait_for_selector("#cards .tile:nth-child(50)")
        assert page.locator("#cards .tile").count()==50
        page.fill("#query","Discovery Engine")
        assert page.locator("#cards a[href='#tool/discovery-engine']").is_visible()
        page.click("nav a[href='#business']")
        page.set_input_files("#import",dict(name="test.md",mimeType="text/markdown",buffer=b"**Business:** Fir Test Co."))
        expect(page.locator("#company")).to_have_value("Fir Test Co.")
        page.fill("#offer","Private fixture content")
        page.check("#remember")
        page.click("#profile .primary")
        page.get_by_text("Fir Test Co.",exact=True).wait_for()
        page.reload()
        page.locator("#quick a").first.click()
        assert "Private fixture content" in page.input_value("#scope")
        page.click("#portable")
        assert "Private fixture content" in page.input_value("#content textarea")
        with page.expect_download() as pack:
            page.click("#content a[download], #content a[href^='/pack/']")
        content=Path(pack.value.path()).read_text()
        assert "buildroom-os/SKILL.md" in content and "Private fixture content" not in content
        page.click("#close")
        assert not calls
        page.click("#account")
        page.get_by_text("Start secure sign-in").click()
        page.wait_for_selector("#device-code")
        page.get_by_text("Connected · ChatGPT",exact=True).wait_for()
        assert all("prompt" not in c for c in calls)
        page.click("#send")
        expect(page.locator("#draft")).to_have_value("Fixture answer 1")
        page.fill("#question","A short revision")
        page.click("#send")
        expect(page.locator("#draft")).to_have_value("Fixture answer 2")
        sent=[c for c in calls if c["action"]=="send"]
        assert sent[0]["fresh"] and "Private fixture content" in sent[0]["prompt"]
        assert not sent[1]["fresh"] and sent[1]["prompt"]=="A short revision"
        page.fill("#draft","Edited fixture")
        page.click("#save")
        page.click("nav a[href='#drafts']")
        page.get_by_text("Edited fixture").wait_for()
        page.click("#saved .primary")
        page.wait_for_selector("#draft")
        assert page.input_value("#draft")=="Edited fixture"
        page.click("nav a[href='#business']")
        page.once("dialog",lambda d:d.accept())
        with page.expect_navigation():
            page.click("#clear")
        page.wait_for_selector("#company")
        assert not page.input_value("#company") and page.text_content("#draft-count")=="0"
        assert calls[-1]["action"]=="disconnect"
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        visit("/demo")
        assert page.locator("#go").inner_text()=="Start walkthrough"
        page.click(".cta")
        page.click("#action")
        assert page.locator("details[open] ins").count()==6
        page.click("#action")
        page.click("#sandbox-bar a")
        assert page.inner_text("#go")=="Resume walkthrough"
        page.click(".cta")
        page.click("#back")
        assert page.locator("mark").count()==6
        for _ in range(4):
            page.click("#action")
        assert "1 confirmed used" in page.inner_text("#count")
        visit("/demo")
        assert page.inner_text("#go")=="Review my week"
        page.click("#reset")
        page.get_by_text("Start walkthrough").wait_for()
        visit("/guide")
        assert page.evaluate("TOOLS.length===50 && TOOLS.every(t=>find(say(t)[1])[0]?.[1]===t[1])")
        visit("/guide?lang=es")
        assert page.evaluate("TOOLS.every(t=>find(say(t)[1])[0]?.[1]===t[1])")
        visit("/start?lang=es&app=codex")
        assert page.is_visible("#p-codex")
        visit(page.locator("#s1 a").first.get_attribute("href"))
        assert page.get_attribute("#email","readonly") is not None
        page.click("#submit")
        page.get_by_text("Volver a consultar").click()
        page.wait_for_selector("#link")
        assert page.inner_text("#link")=="https://preview.invalid/mcp/TEST-ONLY"
        page.click("#next")
        assert page.is_visible("#p-codex")
        visit("/skydive#offer-page-copy")
        assert page.is_visible("#offer-page-copy")
        visit("/viewer")
        page.click("#sample")
        assert page.locator("#seqs .sec").count()==25
        for path in ("build","offer-page","review","referrals","onepage","sales-script"):
            visit("/example/"+path)
        assert not errors,errors
        assert all((method=="GET" and url.startswith(origin+"/")) or (method=="POST" and url==origin+"/session") for method,url in requests),requests
        for path in ("/.git/config","/serve.py","/admin","/mcp/TEST-ONLY","/members.json","/skills","/connector/server.py"):
            assert page.request.get(origin+path).status==404,path
        assert page.request.post(origin+"/join").status==405
        assert page.request.post(origin+"/mcp").status==405
        assert page.request.post(origin+"/session",data={"action":"connect"}).status==403
        assert page.request.post(origin+"/session",data={"action":"status","session":"expired"},
                                 headers={"X-Build-Room":"private-v1"}).json()=={"state":"closed"}
        print("PASS",width, len(requests),"local browser requests")
        page.close()
    browser.close()

"""Run against the isolated preview with Playwright and Chromium installed."""
import sys
from playwright.sync_api import sync_playwright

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

        visit("/")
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
        visit("/")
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
        assert all(method=="GET" and url.startswith(origin+"/") for method,url in requests),requests
        for path in ("/.git/config","/serve.py","/admin","/mcp/TEST-ONLY","/members.json","/skills","/connector/server.py"):
            assert page.request.get(origin+path).status==404,path
        assert page.request.post(origin+"/join").status==501
        assert page.request.post(origin+"/mcp").status==501
        print("PASS",width, len(requests),"local browser requests")
        page.close()
    browser.close()

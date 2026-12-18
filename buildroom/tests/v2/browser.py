"""Run with playwright installed. Every HTTP request is fulfilled locally or blocked."""
from pathlib import Path
import sys
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parents[2] / "connector"
sys.path.insert(0, str(HERE))
import join


def drive(page):
    errors = []
    page.on("pageerror", lambda err: errors.append(str(err)))
    responses = iter([{"state":"pending"}, {"state":"approved", "key":"fictional-key"}])

    def serve(route):
        req = route.request
        url = urlsplit(req.url)
        if url.hostname != "buildroom.test":
            route.abort()
        elif url.path.startswith("/mcp"):
            route.fulfill(content_type="text/html", body=join.STAGING_LINK_PAGE)
        elif url.path == "/join":
            if req.method == "POST":
                route.fulfill(json=next(responses))
            else:
                route.fulfill(content_type="text/html", body=join.JOIN_PAGE)
        elif url.path in ("/guide", "/start", "/skydive"):
            route.fulfill(content_type="text/html", path=HERE/(url.path[1:]+".html"))
        else:
            route.abort()

    page.route("**/*", serve)
    endpoint = "https://buildroom.test/mcp/br_" + "a"*43
    page.goto(endpoint + "/?test=1#ignored")
    assert page.is_disabled("#mcp-url") and "a"*43 not in page.input_value("#mcp-url")
    page.click("#show-url")
    assert page.input_value("#mcp-url") == endpoint
    assert page.evaluate("document.body.scrollWidth<=innerWidth")
    page.evaluate("Object.defineProperty(navigator,'clipboard',{value:{writeText:async t=>window.copied=t}})")
    page.click("#copy-url")
    assert page.evaluate("window.copied") == endpoint and page.is_disabled("#mcp-url")
    page.evaluate("()=>{navigator.clipboard.writeText=async()=>{throw Error('blocked')}}")
    page.click("#copy-url")
    assert page.input_value("#mcp-url") == endpoint
    assert page.evaluate("document.activeElement.selectionEnd") == len(endpoint)
    page.get_by_text("Set up in Codex").click()
    assert page.get_by_text("Streamable HTTP",exact=True).is_visible()
    page.goto("https://buildroom.test/mcp")
    assert page.is_visible("#missing") and not page.is_visible("#copy-url")
    for lang in ("en","es"):
        page.goto("https://buildroom.test/guide?lang="+lang)
        mismatch = page.evaluate("""()=>TOOLS.filter(t=>find(say(t)[1])[0]?.[1]!==t[1]).map(t=>t[1])""")
        assert not mismatch, mismatch
        assert page.evaluate("ENTRY.every(([slug,...phrases])=>phrases.every(p=>find(p)[0]?.[1]===slug))")
        page.fill("#quickQuery","Get found on Google")
        page.press("#quickQuery","Enter")
        assert page.locator("#tools article").first.get_attribute("id")=="search-answer-engine"
        assert page.evaluate("document.body.scrollWidth<=innerWidth")
    page.goto("https://buildroom.test/start?lang=es")
    page.select_option("#app","codex")
    assert page.is_visible("#p-codex") and not page.is_visible("#p-claude")
    page.select_option("#trouble",index=2)
    assert page.inner_text("#supportSummary")=="Build Room OS · Codex · es · Verificar la conexión"
    href = page.locator("#s1 a").first.get_attribute("href")
    assert "app=codex" in href and "lang=es" in href
    page.goto("https://buildroom.test"+href)
    page.fill("#name","Ejemplo")
    page.fill("#email","test@example.org")
    page.fill("#code","TEST")
    page.click("#submit")
    page.get_by_text("Volver a consultar").click()
    page.wait_for_selector("#link")
    assert page.input_value("#app")=="codex"
    assert page.inner_text("#link").endswith("/mcp/fictional-key")
    assert page.evaluate("!JSON.stringify(localStorage).includes('fictional-key')")
    page.evaluate("Object.defineProperty(navigator,'clipboard',{value:undefined,configurable:true})")
    page.click("#copy")
    assert page.evaluate("getSelection().toString().endsWith('/mcp/fictional-key')")
    page.click("#next")
    assert page.is_visible("#p-codex")
    page.goto("https://buildroom.test/skydive#offer-page-copy")
    assert page.is_visible("#offer-page-copy")
    page.goto("about:blank")
    page.set_content((HERE.parent/"rollout/Business_File_Viewer.html").read_text())
    page.click("#sample")
    sections=page.locator("#seqs .sec small").all_text_contents()
    assert sections[:4]==["§2","§4","§3","§5"] and sections[-3:]==["§24","§25","§26"]
    assert "Plan my day" in page.locator("#seqs .sec").last.text_content()
    from tempfile import TemporaryDirectory
    import pilot
    with TemporaryDirectory() as folder:
        demo = Path(folder) / "demo"
        pilot.create(demo)
        page.goto("about:blank")
        page.set_content((demo / "START-HERE.html").read_text())
        page.click("#action")
        assert page.locator("details[open] ins").count()==6
        page.click("#action")
        page.click("#back")
        assert page.locator("mark").count()==6
        for _ in range(4):
            page.click("#action")
        assert "1 confirmed used" in page.inner_text("#count")
        assert page.evaluate("document.body.scrollWidth<=innerWidth")
    assert not errors, errors


if __name__=="__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for width in (390,1280):
            p = browser.new_page(viewport={"width":width,"height":844})
            p.set_default_timeout(18000)
            drive(p)
            p.close()
            print("PASS",width)
        browser.close()

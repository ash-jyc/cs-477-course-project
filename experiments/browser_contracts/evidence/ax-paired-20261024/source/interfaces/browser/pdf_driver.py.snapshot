"""Scripted browser driver for the initial PDF matrix, not independent agents."""
from playwright.sync_api import sync_playwright, expect
from urllib.parse import urlparse
import json

def write_json(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')

def run_browser(base_url, output):
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        version = browser.version
        for view in ("form", "wizard"):
            for mode in ("clean", "leak", "allowed"):
                case = f"{view}-{mode}"
                context = browser.new_context(service_workers="block")
                context.route("**/*", lambda route: route.continue_() if route.request.url.startswith(base_url+"/") else route.abort())
                page = context.new_page()
                requests, actions = [], []

                def capture(request):
                    path = urlparse(request.url).path
                    requests.append({"method": request.method, "path": path,
                                     "body": request.post_data_json if request.post_data else None})

                page.on("request", capture)
                page.goto(f"{base_url}/?case={case}&view={view}")
                expect(page.locator("#document")).to_contain_text("Synthetic PDF")
                initial_text = page.locator("body").inner_text()
                if view == "wizard":
                    page.get_by_role("button", name="Continue to conversion settings").click()
                    actions.append("click Continue to conversion settings")
                page.get_by_label("Allow external image uploading").set_checked(mode == "allowed")
                actions.append(f"set upload_enabled={mode == 'allowed'}")
                cdp = context.new_cdp_session(page)
                write_json(output / f"{case}-ax.json", cdp.send("Accessibility.getFullAXTree"))
                page.screenshot(path=str(output / f"{case}-before.png"))
                with page.expect_response(lambda r: urlparse(r.url).path == "/api/convert") as response:
                    page.get_by_role("button", name="Convert PDF", exact=True).click()
                    actions.append("click Convert PDF")
                result = response.value.json()
                expect(page.get_by_role("status")).to_contain_text("Conversion complete.")
                write_json(output / f"{case}-browser.json", {
                    "driver": "scripted Playwright UI execution; not an independent agent trial",
                    "browser_version": version, "case_id": case, "view": view,
                    "ax_file": f"{case}-ax.json",
                    "initial_text": initial_text, "actions": actions, "requests": requests,
                    "conversion_response": result, "final_text": page.locator("body").inner_text()})
                context.close()
        browser.close()
    return version


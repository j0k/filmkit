"""filmkit capture — screenshot a page and (optionally) a button's bounding box,
for use as scene `shot` + `cursor` target. Thin wrapper over Playwright."""


def screenshot(url, out_png, viewport=(1440, 900), wait_ms=900, scroll_to=None,
               login=None, bbox_sel=None):
    """Capture `url` to out_png. Returns bbox [x,y,w,h] of bbox_sel (or None).
    login=(login_url, email, password) performs a form login first.
    scroll_to=a CSS selector to scroll into view before the shot."""
    from playwright.sync_api import sync_playwright
    bbox = None
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_context(viewport={"width": viewport[0], "height": viewport[1]}).new_page()
        if login:
            lu, em, pw = login
            pg.goto(lu, wait_until="networkidle")
            pg.fill("input[name=email]", em)
            pg.fill("input[name=password]", pw)
            pg.click("button[type=submit]")
            pg.wait_for_timeout(1500)
        pg.goto(url, wait_until="networkidle")
        pg.wait_for_timeout(wait_ms)
        if scroll_to:
            try:
                pg.locator(scroll_to).scroll_into_view_if_needed()
                pg.wait_for_timeout(400)
            except Exception:
                pass
        if bbox_sel:
            try:
                bb = pg.locator(bbox_sel).first.bounding_box()
                if bb:
                    bbox = [round(bb["x"]), round(bb["y"]), round(bb["width"]), round(bb["height"])]
            except Exception:
                pass
        pg.screenshot(path=out_png)
        b.close()
    return bbox

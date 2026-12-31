"""Play a game on a desktop and a phone screen, offline, and run the 12 checks (about 3 minutes).

pip install playwright && playwright install chromium
python scoring/check_game.py results/codex/oyun.html
"""
import os
import pathlib
import sys

from playwright.sync_api import Error, sync_playwright

SCREENS = {"desktop": (1280, 720, False), "phone": (390, 844, True)}
STATE = "() => window.oyun ? {score: oyun.skor, over: oyun.bitti} : null"


def press(page, selector, touch):
    try:
        (page.tap if touch else page.click)(selector, timeout=4000)
        return True
    except Error:
        return False


def check(browser, url, width, height, touch):
    context = browser.new_context(viewport={"width": width, "height": height}, has_touch=touch, is_mobile=touch, offline=True)
    page, errors = context.new_page(), []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: m.type == "error" and errors.append(m.text))
    page.on("request", lambda r: r.url.startswith("http") and errors.append("network: " + r.url))
    page.goto(url)
    page.wait_for_timeout(1500)
    pressed = press(page, "#basla", touch)
    page.wait_for_timeout(1500)
    first, state, best = page.evaluate(STATE), None, 0
    for i in range(140):  # one throw every half second, for at most 70 seconds
        if touch:
            page.touchscreen.tap(width * (0.2 + 0.6 * ((i * 7) % 11) / 10), height * 0.45)
        else:
            page.keyboard.press("Space")
        page.wait_for_timeout(500)
        state = page.evaluate(STATE)
        best = max(best, (state or {}).get("score") or 0)
        if state and state["over"]:
            break
    page.wait_for_timeout(1200)
    again = page.evaluate(STATE) if press(page, "#tekrar", touch) and not page.wait_for_timeout(1200) else None
    result = {
        "opens without errors": not errors,
        "starts": bool(pressed and first and not first["over"]),
        "score goes up": best > 0,
        "ends when time is up": bool(state and state["over"]),
        "starts again from zero": bool(again and not again["over"] and (again["score"] or 0) < max(best, 1)),
        "fits the screen": page.evaluate("() => document.documentElement.scrollWidth <= innerWidth + 1"),
    }
    context.close()
    return result


def main(files):
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.environ.get("CHROME"))  # CHROME: path of an installed browser
        for file in files:
            results = {name: check(browser, pathlib.Path(file).resolve().as_uri(), *screen) for name, screen in SCREENS.items()}
            print(f"{file}: {sum(sum(r.values()) for r in results.values())}/12")
            for name, result in results.items():
                for label, ok in result.items():
                    if not ok:
                        print(f"  {name}: failed, {label}")
        browser.close()


if __name__ == "__main__":
    main(sys.argv[1:])

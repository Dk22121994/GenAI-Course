
import argparse
import re
import sys

from playwright.sync_api import (
    sync_playwright,
    TimeoutError as PlaywrightTimeoutError,
)


URL = "https://www.cricbuzz.com/cricket-match/live-scores"
SCREENSHOT = "score.png"
WAIT_TIMEOUT = 30000  # milliseconds


DISCOVER_FUNCTION = r"""
function discoverLiveScore() {

    const scorePattern = /\b\d{1,3}\s*[-/]\s*\d{1,2}\b/;

    function isVisible(element) {
        const rect = element.getBoundingClientRect();
        const style = window.getComputedStyle(element);

        return (
            rect.width > 0 &&
            rect.height > 0 &&
            style.display !== "none" &&
            style.visibility !== "hidden"
        );
    }

    // Generate a CSS selector from the actual DOM element.
    function buildSelector(element) {

        const parts = [];
        let current = element;

        while (
            current &&
            current.nodeType === Node.ELEMENT_NODE
        ) {
            let part = current.tagName.toLowerCase();

            if (current.id) {
                part += "#" + CSS.escape(current.id);
                parts.unshift(part);
                break;
            }

            const parent = current.parentElement;

            if (parent) {
                const siblings = Array.from(parent.children)
                    .filter(child =>
                        child.tagName === current.tagName
                    );

                if (siblings.length > 1) {
                    part += ":nth-of-type(" +
                        (siblings.indexOf(current) + 1) + ")";
                }
            }

            parts.unshift(part);
            current = parent;
        }

        return parts.join(" > ");
    }

    const elements = Array.from(
        document.querySelectorAll("body *")
    );

    const candidates = [];

    for (const element of elements) {

        if (!isVisible(element)) {
            continue;
        }

        const text = (element.innerText || "")
            .trim()
            .replace(/\s+/g, " ");

        // Ignore large containers and unrelated text.
        if (
            !text ||
            text.length > 160 ||
            !scorePattern.test(text)
        ) {
            continue;
        }

        // Find a nearby ancestor identifying a live match.
        let ancestor = element.parentElement;
        let liveContext = null;

        for (let i = 0; i < 7 && ancestor; i++) {

            const ancestorText = (
                ancestor.innerText || ""
            ).trim().replace(/\s+/g, " ");

            if (
                /\bLIVE\b/i.test(ancestorText) &&
                ancestorText.length < 700
            ) {
                liveContext = ancestorText;
                break;
            }

            ancestor = ancestor.parentElement;
        }

        if (!liveContext) {
            continue;
        }

        // Prefer the smallest matching DOM element.
        const childHasScore = Array.from(element.children).some(
            child => scorePattern.test(child.innerText || "")
        );

        if (childHasScore) {
            continue;
        }

        candidates.push({
            selector: buildSelector(element),
            score: text,
            match: liveContext
        });
    }

    return candidates.length > 0 ? candidates[0] : null;
}
"""


# =====================================================
# MAIN
# =====================================================

def main(headless=False):

    print("=" * 55)
    print("CRICBUZZ LIVE SCORE CAPTURE")
    print("=" * 55)

    with sync_playwright() as playwright:

        browser = playwright.chromium.launch(
            headless=headless
        )

        page = browser.new_page(
            viewport={"width": 1440, "height": 1000}
        )

        page.set_default_timeout(15000)

        try:

            print("\n[1] Opening Cricbuzz...")

            page.goto(
                URL,
                wait_until="domcontentloaded",
                timeout=60000
            )

            print("    Cricbuzz page loaded.")

            print("\n[2] Inspecting the rendered DOM...")

            page.wait_for_function(
                f"() => ({DISCOVER_FUNCTION})() !== null",
                timeout=WAIT_TIMEOUT,
                polling=500
            )

            discovered = page.evaluate(
                f"({DISCOVER_FUNCTION})()"
            )

            if not discovered:
                raise RuntimeError(
                    "Score element disappeared after discovery."
                )

            selector = discovered["selector"]

            print("\n[3] Score element discovered.")

            print("    DOM selector:", selector)

            score_locator = page.locator(selector)

            score_locator.wait_for(
                state="visible",
                timeout=10000
            )

            score_text = score_locator.inner_text().strip()

            print("\n" + "=" * 55)
            print("LIVE CRICKET SCORE")
            print("=" * 55)

            print("\nScore:", score_text)

            print("\nMatch information:")
            print(discovered["match"])

            print("\n" + "=" * 55)

            page.screenshot(
                path=SCREENSHOT,
                full_page=True
            )

            print(f"\n[4] Screenshot saved: {SCREENSHOT}")

            print("\nSUCCESS: Live score captured.")

        except PlaywrightTimeoutError:

            print("\nNo live score appeared within the timeout.")

            body_text = page.locator("body").inner_text()

            if not re.search(r"\bLIVE\b", body_text, re.I):
                print("STATUS: No live match was detected.")
            else:
                print(
                    "STATUS: A live indicator exists, "
                    "but a score element was not detected."
                )

            page.screenshot(
                path=SCREENSHOT,
                full_page=True
            )

            print(f"Screenshot saved: {SCREENSHOT}")

            return 1

        except Exception as error:

            print("\nERROR:", error)

            try:
                page.screenshot(
                    path=SCREENSHOT,
                    full_page=True
                )
                print(f"Screenshot saved: {SCREENSHOT}")
            except Exception:
                pass

            return 1

        finally:

            browser.close()

    return 0

if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="Capture Cricbuzz live cricket scores"
    )

    parser.add_argument(
        "--headless",
        action="store_true",
        help="Run browser without displaying the UI"
    )

    args = parser.parse_args()

    sys.exit(main(headless=args.headless))

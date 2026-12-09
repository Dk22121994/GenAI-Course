
import time
import html
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path

import pyautogui
import pyperclip

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter


# =====================================================
# CONFIGURATION
# =====================================================

NEWS_URL = "https://feeds.bbci.co.uk/news/rss.xml"

TOP_HEADLINES_COUNT = 10

OUTPUT_DIR = Path.home() / "Desktop" / "DailyReports"

pyautogui.FAILSAFE = True
pyautogui.PAUSE = 1


# =====================================================
# UTILITIES
# =====================================================

def wait(seconds=3):
    time.sleep(seconds)


def open_application_with_spotlight(app_name):

    print(f"Opening {app_name} using Spotlight...")

    pyautogui.hotkey("command", "space")
    wait(2)

    pyautogui.write(app_name, interval=0.1)
    wait(2)

    pyautogui.press("enter")
    wait(6)

    print(f"{app_name} launched successfully.")


def get_current_time():
    return datetime.now()


# =====================================================
# STEP 1: OPEN CHROME AND FETCH TOP 10 NEWS
# =====================================================

def fetch_news_headlines():

    print("\n[1] Opening Google Chrome...")

    open_application_with_spotlight("Google Chrome")

    print("[2] Opening BBC News RSS feed...")

    pyautogui.hotkey("command", "l")
    wait(1)

    source_url = "view-source:" + NEWS_URL

    pyautogui.write(source_url, interval=0.03)
    pyautogui.press("enter")

    headlines = []

    for attempt in range(1, 4):

        print(
            f"[3] Copying RSS content "
            f"(Attempt {attempt}/3)..."
        )

        wait(7)

        # Focus browser page
        pyautogui.click(
            pyautogui.size().width // 2,
            pyautogui.size().height // 2
        )

        wait(1)

        # Select and copy source
        pyautogui.hotkey("command", "a")
        wait(1)

        pyautogui.hotkey("command", "c")
        wait(2)

        copied_content = pyperclip.paste()

        if not copied_content.strip():

            print("Clipboard empty. Retrying...")
            continue

        copied_content = copied_content.lstrip(
            "\ufeff"
        ).strip()

        try:

            # Locate RSS root
            rss_position = copied_content.find("<rss")

            if rss_position >= 0:
                copied_content = copied_content[rss_position:]

            root = ET.fromstring(copied_content)

            items = root.findall(".//item")

            if not items:

                print("No RSS items found.")
                continue

            # Extract top 10 headlines
            for item in items[:TOP_HEADLINES_COUNT]:

                title = item.find("title")

                if title is None:
                    continue

                headline = html.unescape(
                    "".join(title.itertext()).strip()
                )

                if headline:
                    headlines.append(headline)

            if headlines:
                break

        except ET.ParseError as error:

            print("XML parsing failed:", error)

            print(
                "Clipboard preview:",
                repr(copied_content[:200])
            )

    if not headlines:

        raise RuntimeError(
            "Unable to retrieve BBC news headlines."
        )

    print("\n" + "=" * 55)
    print("TOP NEWS HEADLINES")
    print("=" * 55)

    for index, headline in enumerate(headlines, 1):

        print(f"{index}. {headline}")

    print("=" * 55)

    return headlines


# =====================================================
# STEP 2: GENERATE REPORT DATA
# =====================================================

def generate_report(headlines):

    now = get_current_time()

    report = {

        "date_time": now.strftime(
            "%Y-%m-%d %H:%M:%S"
        ),

        "headlines": headlines,

        "comment": (
            "Review the latest news and assess "
            "its operational impact."
        ),

        "filename_date": now.strftime(
            "%Y-%m-%d"
        )
    }

    return report


# =====================================================
# STEP 3: OPEN NUMBERS AND ENTER DATA
# =====================================================

def populate_numbers(report):

    print("\n[4] Opening Apple Numbers...")

    open_application_with_spotlight("Numbers")

    # Create new spreadsheet
    pyautogui.hotkey("command", "n")
    wait(3)

    # Select Blank template
    pyautogui.press("enter")
    wait(6)

    print("[5] Entering top 10 headlines into Numbers...")

    rows = [

        [
            "Date & Time",
            "Top News Headline",
            "Comment"
        ]

    ]

    for headline in report["headlines"]:

        rows.append([

            report["date_time"],
            headline,
            report["comment"]

        ])

    # Convert to tab-separated spreadsheet format
    spreadsheet_data = "\n".join(

        "\t".join(row) for row in rows

    )

    # Copy and paste into Numbers
    pyperclip.copy(spreadsheet_data)

    pyautogui.hotkey("command", "v")

    wait(5)

    print("Numbers spreadsheet populated successfully.")


# =====================================================
# STEP 4: SAVE EXCEL FILE
# =====================================================

def save_excel(report):

    print("\n[6] Creating Excel report...")

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    filename = (
        f"daily_report_{report['filename_date']}.xlsx"
    )

    filepath = OUTPUT_DIR / filename

    workbook = Workbook()

    sheet = workbook.active

    sheet.title = "Daily News Report"

    # Headers
    sheet.append([

        "Date & Time",
        "Top News Headline",
        "Comment"

    ])

    # Add all 10 headlines
    for headline in report["headlines"]:

        sheet.append([

            report["date_time"],
            headline,
            report["comment"]

        ])

    # Header formatting
    for cell in sheet[1]:

        cell.font = Font(
            bold=True,
            color="FFFFFF"
        )

        cell.fill = PatternFill(
            start_color="1F4E78",
            end_color="1F4E78",
            fill_type="solid"
        )

        cell.alignment = Alignment(
            horizontal="center",
            vertical="center"
        )

    # Column widths
    widths = [25, 85, 60]

    for index, width in enumerate(widths, 1):

        sheet.column_dimensions[
            get_column_letter(index)
        ].width = width

    # Format data cells
    for row in sheet.iter_rows():

        for cell in row:

            cell.alignment = Alignment(
                vertical="center",
                wrap_text=True
            )

    # Row heights
    sheet.row_dimensions[1].height = 25

    for row_number in range(2, sheet.max_row + 1):

        sheet.row_dimensions[row_number].height = 45

    # Freeze headers
    sheet.freeze_panes = "A2"

    # Add autofilter
    sheet.auto_filter.ref = sheet.dimensions

    workbook.save(filepath)

    print("Excel file saved:", filepath)

    return filepath


# =====================================================
# STEP 5: TAKE SCREENSHOT OF NUMBERS
# =====================================================

def take_screenshot(report):

    print("\n[7] Capturing Numbers screenshot...")

    open_application_with_spotlight("Numbers")

    wait(3)

    filename = (
        f"daily_report_{report['filename_date']}.png"
    )

    screenshot_path = OUTPUT_DIR / filename

    screenshot = pyautogui.screenshot()

    screenshot.save(screenshot_path)

    print("Screenshot saved:", screenshot_path)

    return screenshot_path


# =====================================================
# MAIN EXECUTION
# =====================================================

def main():

    print("=" * 55)
    print("       DAILY NEWS REPORT AUTOMATION")
    print("=" * 55)

    try:

        # STEP 1: Fetch top 10 headlines
        headlines = fetch_news_headlines()

        # STEP 2: Generate report
        report = generate_report(headlines)

        # STEP 3: Populate Numbers
        populate_numbers(report)

        # STEP 4: Save Excel
        excel_path = save_excel(report)

        # STEP 5: Capture screenshot
        screenshot_path = take_screenshot(report)

        print("\n" + "=" * 55)
        print("REPORT GENERATED SUCCESSFULLY!")
        print("=" * 55)

        print("\nDate & Time:", report["date_time"])

        print("\nFetched Headlines:")

        for index, headline in enumerate(
            report["headlines"], 1
        ):

            print(f"{index}. {headline}")

        print("\nTotal Headlines:", len(report["headlines"]))

        print("\nGenerated Files:")

        print("Excel:", excel_path)

        print("Screenshot:", screenshot_path)

    except Exception as error:

        print("\nAUTOMATION FAILED!")
        print("Reason:", error)

        raise


# =====================================================
# APPLICATION ENTRY POINT
# =====================================================

if __name__ == "__main__":

    main()

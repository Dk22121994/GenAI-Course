
import requests
from bs4 import BeautifulSoup

URL = "https://www.bbc.com/news"
HEADERS = {"User-Agent": "Mozilla/5.0"}
LIMIT = 5

# 1. Fetch the page and check the status code before parsing
try:
    print(f"Fetching headlines from {URL}...")
    page = requests.get(URL, headers=HEADERS, timeout=10)
    print(f"Page fetched successfully with status code {page.status_code}.")
    print("-----------------------------------------------")
except requests.RequestException as error:
    raise SystemExit(f"Could not open {URL}: {error}")

if page.status_code != 200:
    raise SystemExit(f"Could not open {URL}: status code {page.status_code}")

# 2. Find the headline tags: <h2 data-testid="card-headline">
soup = BeautifulSoup(page.text, "html.parser")
items = soup.find_all("h2", attrs={"data-testid": "card-headline"})

# 3. Clean the text, skip empty and duplicate headlines, stop at 5
headlines = []
print(f"Extracting up to {LIMIT} headlines...")
for item in items:
    text = " ".join(item.get_text().split())
    if text and text not in headlines:
        headlines.append(text)
        print(f"Headline found: {text}")
    if len(headlines) == LIMIT:
        break
print("-----------------------------------------------")
# 4. Print them
print("Extracted Headlines:")
for number, headline in enumerate(headlines, 1):
    print(f"{number}. {headline}")

if len(headlines) < LIMIT:
    print(f"Only {len(headlines)} of {LIMIT} headlines found. The page layout may have changed.")

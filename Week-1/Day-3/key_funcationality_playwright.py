from playwright.sync_api import sync_playwright

browser = sync_playwright().start().chromium.launch(headless=False)
page = browser.new_page()
page.goto("https://www.accuweather.com/en/in/chennai/206671/weather-forecast/206671")   
page.screenshot(path="weather.png")

page.click("text=Hourly")
page.screenshot(path="hourly_forecast.png")

page.fill("input[name='query']", "New York")
page.press("input[name='query']", "Enter")
page.screenshot(path="new_york_weather.png")

page.wait_for_selector("text=New York, NY Weather")
page.screenshot(path="new_york_weather_details.png")

title = page.title()
print(f"Page title: {title}")
browser.close()
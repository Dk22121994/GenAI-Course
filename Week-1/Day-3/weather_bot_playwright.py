from playwright.sync_api import sync_playwright
from datetime import datetime

print("Starting the script...")
print("Date and Time:", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

# Daily weather report bot
with sync_playwright() as p:
    browser = p.chromium.launch(headless=False)
    page = browser.new_page()

    # Navigate to the weather forecast page
    page.goto("https://www.accuweather.com/en/in/chennai/206671/weather-forecast/206671")
    page.wait_for_load_state("networkidle")
    page.screenshot(path="weather.png")

    print("Extracting weather data...")
    weather_data = page.inner_text("div.current-weather-card")
    print("current weather data:", weather_data)

    print("saving the weather data to a file...")
    with open("weather_data.txt", "w") as f:
        f.write(f"Weather Data as of {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}:\n")
        f.write(weather_data)

    print("Weather data saved to weather_data.txt")
    browser.close()

print("Script completed successfully.")
print("Date and Time:", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))


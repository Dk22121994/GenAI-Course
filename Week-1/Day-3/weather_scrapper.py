import pyautogui
import time
from datetime import datetime

pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.5

print("Starting the script...")

print("Step 1: Open the chrome browser")
time.sleep(2)

pyautogui.hotkey('command', 'space', interval=0.1)
time.sleep(1)

pyautogui.write('chrome')
time.sleep(1)

pyautogui.press('enter')
time.sleep(3)

print("Step 2: Open a new tab")
pyautogui.hotkey('command', 't', interval=0.1)
time.sleep(1)

pyautogui.typewrite('https://www.accuweather.com/en/in/chennai/206671/weather-forecast/206671', interval=0.2)
time.sleep(1)
pyautogui.press('enter')
time.sleep(5)

print("Step 3: Copy the data from the website")
pyautogui.hotkey('command', 'a', interval=0.1)
time.sleep(1)
pyautogui.hotkey('command', 'c', interval=0.1)
time.sleep(1)

print("Step 4: Open notes app")
pyautogui.hotkey('command', 'space', interval=0.1)
time.sleep(1)

pyautogui.write('notes')
time.sleep(1)

pyautogui.press('enter')
time.sleep(3)

print("Step 5: Create a new note")
pyautogui.hotkey('command', 'n', interval=0.1)
time.sleep(1)

print("Step 6: Paste the data into the note")
pyautogui.hotkey('command', 'v', interval=0.1)
time.sleep(1)

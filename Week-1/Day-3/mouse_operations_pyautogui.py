import pyautogui
import time

# pyautogui.moveTo(100, 100, duration=1) #Move the mouse to the coordinates (100, 100) over 1 second
# pyautogui.click(100, 100) #Click the mouse at the coordinates (100, 100)
# pyautogui.rightClick(100, 100) #Right click the mouse at the coordinates (200, 200)
# pyautogui.leftClick(100, 100) #Left click the mouse at the coordinates (200, 200)
# pyautogui.doubleClick(100, 100) #Double click the mouse at the coordinates (300, 300)

# pyautogui.dragTo(200, 200, duration=1) #Drag the mouse to the coordinates (200, 200) over 1 second
time.sleep(2) #Wait for 2 seconds before starting the drag
pyautogui.scroll(-500) #Scroll up 500 units
time.sleep(5) #Wait for 2 seconds before starting the drag
pyautogui.scroll(500) #Scroll down 500 units

import pyautogui
import time

# pyautogui.write('Hello, World!', interval=0.1) #Type 'Hello, World!' with a 0.1 second delay between each character

# #hot key combinations
# pyautogui.hotkey('cmd', 'c') #Select all text (Ctrl + C)
# pyautogui.hotkey('cmd', 'v') #Paste text (Ctrl + V)
# pyautogui.hotkey('cmd', 'z') #Undo action (Ctrl + Z)

# pyautogui.press('enter') #Press the Enter key
# pyautogui.press('tab') #Press the Tab key

pyautogui.keyDown('shift') #Hold down the Shift key
pyautogui.write('This text is in uppercase') #Type text while holding down the Shift key
pyautogui.keyUp('shift') #Release the Shift key
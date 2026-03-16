from pynput import keyboard
from datetime import datetime
import os

# Log storage path
log_file = os.path.join(os.path.expanduser("~"), "keyboard_diagnostic_log.txt")
log_data = []

def get_timestamp():
    now = datetime.now()
    return now.strftime("%H:%M:%S.%f")[:-3]

def format_modifiers(listener):
    mods = []
    if keyboard.Key.ctrl_l in listener._pressed_events or keyboard.Key.ctrl_r in listener._pressed_events:
        mods.append("Ctrl")
    if keyboard.Key.alt_l in listener._pressed_events or keyboard.Key.alt_r in listener._pressed_events:
        mods.append("Alt")
    if keyboard.Key.shift in listener._pressed_events:
        mods.append("Shift")
    if keyboard.Key.cmd in listener._pressed_events:
        mods.append("Meta")
    return "+".join(mods) + "+" if mods else ""

def on_press(key):
    timestamp = get_timestamp()
    try:
        key_name = key.char
    except AttributeError:
        key_name = f"[{key.name}]"
    entry = f"{timestamp} | DOWN | {key_name}"
    log_data.append(entry)

def on_release(key):
    timestamp = get_timestamp()
    try:
        key_name = key.char
    except AttributeError:
        key_name = f"[{key.name}]"
    entry = f"{timestamp} | UP   | {key_name}"
    log_data.append(entry)
    # Stop if ESC pressed
    if key == keyboard.Key.esc:
        return False

# Run listener
with keyboard.Listener(on_press=on_press, on_release=on_release) as listener:
    listener.join()

# Save log
with open(log_file, "a") as f:
    f.write("\n".join(log_data) + "\n")
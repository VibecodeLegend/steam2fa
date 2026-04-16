import hmac
import math
import time
import base64
import hashlib

import json
import tkinter as tk
from tkinter import filedialog

import os

def get_guard_code(key, timestamp=None):
    if timestamp is None:
        timestamp = time.time()
    
    steam_guard_code_table = [50, 51, 52, 53, 54, 55, 56, 57, 66, 67, 68, 70, 71,
                              72, 74, 75, 77, 78, 80, 81, 82, 84, 86, 87, 88, 89]
    decoded_shared_secret = base64.b64decode(bytes(key, "utf-8"))
    time_bytes = int(int(timestamp) / 30).to_bytes(8, byteorder="big")
    time_left = 30 - int(timestamp) % 30
    hmac_generator = hmac.new(decoded_shared_secret, time_bytes, hashlib.sha1)
    hashed_data = hmac_generator.digest()
    b = hashed_data[19] & 0xF
    code_point = (hashed_data[b] & 0x7F) << 24 | \
                 (hashed_data[b + 1] & 0xFF) << 16 | \
                 (hashed_data[b + 2] & 0xFF) << 8 | \
                 (hashed_data[b + 3] & 0xFF)
    code_array = []
    for i in range(5):
        code_array.append(steam_guard_code_table[code_point % len(steam_guard_code_table)])
        code_point = math.floor(code_point / len(steam_guard_code_table))
    return ''.join(chr(i) for i in code_array), time_left

#   UI

active_mafile = None
active_code = None

def file_open():
    global active_mafile
    
    file_path = filedialog.askopenfilename(
        title="Select mafile",
        filetypes=[("Mafiles", "*.mafile")]
    )

    if not file_path:
        return

    try:
        with open(file_path, 'r') as f:
            data = json.load(f)
            active_mafile = data["shared_secret"]

        root.title(data["account_name"])
        
        update_code()

    except Exception as e:
        result_label.config(text="Error reading mafile")
        timer_label.config(text=str(e))

def tick():
    global active_mafile
    
    root.after(1000, tick)
    
    if active_mafile is None:
        return

    now = int(time.time())
    time_left = 30 - (now % 30)

    timer_label.config(text=f"Time left: {time_left}s")

    if time_left == 30 or time_left == 0:
        update_code()
    
def update_code():
    global active_code
    global active_mafile

    if active_mafile is None:
        return

    active_code = get_guard_code(active_mafile)[0]
    result_label.config(text=f"Code: {active_code}")

import os
print("Working directory:", os.getcwd())
print("Script directory:", os.path.dirname(os.path.abspath(__file__)))

def copy_code():
    if active_code is None:
        status_label.config(text="Error copying code")
        return

    root.clipboard_clear()
    root.clipboard_append(active_code)
    root.update()

    status_label.config(text="Code copied to clipboard")

def resource_path(filename):
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), filename)

root = tk.Tk()
root.title("Steam Authenticator")
root.minsize(300, 200)
root.maxsize(300, 200)
root.resizable(False, False)

container = tk.Frame(root)
container.pack(expand=True)

root.iconbitmap(resource_path("icon.ico"))

btn = tk.Button(container, text="Pick mafile", command=file_open)
btn.grid(row = 0, column = 0, pady = (10,5))

copy_btn = tk.Button(container, text="Copy code", command=copy_code)
copy_btn.grid(row = 1, column = 0, pady = 5)

status_label = tk.Label(container, text='')
status_label.grid(row = 4, column = 0, pady = (5,10))

result_label = tk.Label(container, text="Code: -")
result_label.grid(row = 2, column = 0, pady = (15,5))

timer_label = tk.Label(container, text="")
timer_label.grid(row = 3, column = 0)

tick()

root.mainloop()

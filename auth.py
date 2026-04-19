from os import path
import json
import time

from steamcom.client import SteamClient
from steamcom.guard import generate_one_time_code\
     as get_guard_code

import tkinter as tk
from tkinter import filedialog, simpledialog, messagebox

class AppState:
    def __init__(self):
        self.mafile = None
        self.mafile_path = None
        self.client = None
        self.code = None

state = AppState()

def file_open():
    file_path = filedialog.askopenfilename(
        title="Select mafile",
        filetypes=[("Mafiles", "*.mafile")]
    )

    if not file_path:
        return

    try:
        with open(file_path, 'r') as f:
            data = json.load(f)
            state.mafile = data
            state.mafile_path = file_path

        root.title(data["account_name"])
        
        update_code()

    except Exception as e:
        result_label.config(text=f"Error reading mafile ({e})")
        timer_label.config(text=str(e))

def tick():
    root.after(1000, tick)
    
    if not state.mafile:
        return

    now = int(time.time())
    time_left = 30 - (now % 30)
    timer_label.config(text=f"Time left: {time_left}s")

    if time_left == 30 or time_left == 0:
        update_code()
    
def update_code():
    if not state.mafile:
        return

    state.code = get_guard_code(state.mafile["shared_secret"])
    result_label.config(text=f"Code: {state.code}")

def copy_code():
    if not state.code:
        set_status("Error copying code", "error")
        return

    root.clipboard_clear()
    root.clipboard_append(state.code)
    root.update()

    set_status("Code copied to clipboard", "ok")

def make_client(data):
    name = data["account_name"]
    pw = data.get("password")
    secret = data["shared_secret"]
    identity_secret = data["identity_secret"]
    session = data["Session"]

    if not pw:
        pw = ask_password(root)

        if not pw:
            set_status("Password entry cancelled", "info")
            return None

    try:       
        client = SteamClient(
            name, pw,
            secret, identity_secret
            )
        client.login()

        if client.was_login_executed:
            if not data.get("password"):
                save = messagebox.askyesno(
                    "Save",
                    "Save this password to the mafile?"
                )

                if save:
                    data["password"] = pw
                    try:
                        with open(state.mafile_path, "w") as f:
                            json.dump(data, f, indent=4)
                        set_status("Password saved", "ok")
                    except Exception as e:
                        set_status(f"Error saving password ({e})", "error")
            
            return client
        else:
            set_status("Login unsuccessful, try again", "error")
            return None

    except Exception as e:
        set_status(f"Login failed, try again ({e})", "error")
        return None

def ask_password(parent):
    dialog = tk.Toplevel(parent)
    dialog.title("Password required")
    dialog.geometry("100x100")
    dialog.resizable(False, False)
    dialog.transient(parent)
    dialog.grab_set()
    dialog.attributes("-topmost", True)
    dialog.iconbitmap(resource_path("icon.ico"))

    parent.update_idletasks()
    x = parent.winfo_rootx() + parent.winfo_width() // 2 - 100
    y = parent.winfo_rooty() + parent.winfo_height() // 2 - 75
    dialog.geometry(f"200x150+{x}+{y}")

    tk.Label(dialog, text="Enter your password:").pack(pady=10)

    pw_var = tk.StringVar()
    entry = tk.Entry(dialog, textvariable=pw_var, show="*")
    entry.pack(pady=5)
    entry.focus()

    result = {"value": None}

    def submit():
        result["value"] = pw_var.get()
        dialog.destroy()

    def cancel():
        dialog.destroy()

    entry.bind("<Return>", lambda event: submit())

    tk.Button(dialog, text="OK", command=submit).pack(side="left", padx=10, pady=10)
    tk.Button(dialog, text="Cancel", command=cancel).pack(side="right", padx=10, pady=10)

    parent.wait_window(dialog)
    return result["value"]

def show_confirmations():
    if not state.mafile:
        set_status("Select an account first", "error")
        return

    if not state.client or\
       state.client.username != state.mafile["account_name"]:
        state.client = make_client(state.mafile)

    if not state.client:
        return

    confirmations = state.client.confirmations.get_confirmations()
    status = state.client.confirmations\
             .respond_to_confirmations(confirmations)
    if status:
        set_status(f"Approved {len(confirmations)} confirmations", "ok")
    else:
        set_status(f"Error while approving confirmations", "error")

def set_status(message, level="info", duration=6000):
    colors = {"info": "black",  "ok": "green", "warning": "orange","error": "red"}
    status_label.config(text=message, fg=colors.get(level, "black"))

    if hasattr(set_status, "after_id"):
        root.after_cancel(set_status.after_id)
        
    set_status.after_id = root.after(duration, lambda: status_label.config(text=''))
    
def resource_path(filename):
    return path.join(path.dirname(path.abspath(__file__)), filename)

root = tk.Tk()
root.title("Steam Authenticator")
root.minsize(300, 140)
root.maxsize(300, 140)
root.resizable(False, False)

main = tk.Frame(root, padx=6, pady=6)
main.pack(fill="both", expand=True)

root.iconbitmap(resource_path("icon.ico"))

button_frame = tk.Frame(main)
button_frame.pack(pady=(0, 5))

btn = tk.Button(button_frame, text="Load mafile", command=file_open)
btn.pack(side="left", padx=2)

copy_btn = tk.Button(button_frame, text="Copy", command=copy_code)
copy_btn.pack(side="left", padx=2)

confirm_btn = tk.Button(button_frame, text="Confirm trades", command=show_confirmations)
confirm_btn.pack(side="left", padx=2)

code_frame = tk.Frame(main)
code_frame.pack(fill="x", pady=10)

result_label = tk.Label(
    main,
    text="----"
)
result_label.pack(pady=(2, 2))

timer_label = tk.Label(main, text="")
timer_label.pack(anchor="w")

status_label = tk.Label(main, text="")
status_label.pack(anchor="w")

tick()

root.mainloop()

import cv2
import face_recognition
import numpy as np
import tkinter as tk
from tkinter import ttk, messagebox
from PIL import Image, ImageTk
from datetime import datetime
import os

# ==============================
# FILES
# ==============================
ENCODING_NPY = "encodings.npy"
ATTENDANCE_FILE = "attendance.csv"

if not os.path.exists(ATTENDANCE_FILE):
    with open(ATTENDANCE_FILE, "w") as f:
        f.write("name,timestamp\n")

if os.path.exists(ENCODING_NPY):
    data = np.load(ENCODING_NPY, allow_pickle=True).item()
    known_encodings = list(data.get("encodings", []))
    known_names = list(data.get("names", []))
else:
    known_encodings = []
    known_names = []


def save_encodings():
    np.save(ENCODING_NPY, {
        "encodings": np.array(known_encodings, dtype=object),
        "names": np.array(known_names, dtype=object)
    })

# ==============================
# MODERN UI HELPERS
# ==============================

PRIMARY_BG = "#1e1e1e"       # Dark mode
CARD_BG = "#2a2a2a"          # Panels
ACCENT = "#4fc3f7"           # Neon blue accent
TEXT_COLOR = "white"
BUTTON_BG = "#333333"
BUTTON_HOVER = "#4a4a4a"


def style_widget(widget):
    widget.configure(background=PRIMARY_BG)


def create_button(parent, text, command=None):
    btn = tk.Label(parent, text=text, fg="white", bg=BUTTON_BG,
                   font=("Segoe UI", 13), padx=20, pady=10, cursor="hand2")
    btn.bind("<Button-1>", lambda e: command())
    btn.bind("<Enter>", lambda e: btn.config(bg=BUTTON_HOVER))
    btn.bind("<Leave>", lambda e: btn.config(bg=BUTTON_BG))
    return btn


# ==============================
# FACE REGISTRATION
# ==============================

def register_face(name):
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        messagebox.showerror("Error", "Camera not accessible")
        return

    messagebox.showinfo("Instruction", "Press Q to capture your face")

    while True:
        ret, frame = cap.read()
        if not ret:
            continue

        cv2.imshow("Register Face (Press Q)", frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            boxes = face_recognition.face_locations(rgb)

            if len(boxes) == 0:
                messagebox.showwarning("Warning", "No face detected. Try again.")
                continue

            encoding = face_recognition.face_encodings(rgb, boxes)[0]
            known_encodings.append(encoding)
            known_names.append(name)
            save_encodings()

            messagebox.showinfo("Success", f"Face registered for {name}")
            break

    cap.release()
    cv2.destroyAllWindows()


# ==============================
# ATTENDANCE
# ==============================

def take_attendance():
    if len(known_encodings) == 0:
        messagebox.showwarning("Warning", "No registered employees")
        return

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        messagebox.showerror("Error", "Camera not accessible")
        return

    messagebox.showinfo("Instruction", "Press Q to stop attendance")

    marked = set()

    while True:
        ret, frame = cap.read()
        if not ret:
            continue

        small = cv2.resize(frame, (0, 0), fx=0.25, fy=0.25)
        rgb_small = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)

        boxes = face_recognition.face_locations(rgb_small)
        encs = face_recognition.face_encodings(rgb_small, boxes)

        for i, enc in enumerate(encs):
            matches = face_recognition.compare_faces(known_encodings, enc)
            if True in matches:
                idx = matches.index(True)
                name = known_names[idx]

                if name not in marked:
                    with open(ATTENDANCE_FILE, "a") as f:
                        f.write(f"{name},{datetime.now()}\n")
                    marked.add(name)

                t, r, b, l = boxes[i]
                t, r, b, l = t*4, r*4, b*4, l*4
                cv2.rectangle(frame, (l, t), (r, b), (0, 255, 0), 2)
                cv2.putText(frame, name, (l, t-10), cv2.FONT_HERSHEY_SIMPLEX,
                            1, (0, 255, 0), 2)

        cv2.imshow("Attendance (Press Q)", frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()


# ==============================
# SHOW RECORDS
# ==============================

def show_records_window():
    win = tk.Toplevel()
    win.title("Attendance Records")
    win.geometry("700x400")
    win.configure(bg=PRIMARY_BG)

    style = ttk.Style(win)
    style.theme_use("default")
    style.configure("Treeview", background=CARD_BG, foreground="white",
                    fieldbackground=CARD_BG, rowheight=28, font=("Segoe UI", 11))
    style.configure("Treeview.Heading", font=("Segoe UI", 12, "bold"),
                    background=ACCENT, foreground="black")

    table = ttk.Treeview(win, columns=("name", "timestamp"), show="headings")
    table.heading("name", text="Employee Name")
    table.heading("timestamp", text="Timestamp")
    table.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)

    with open(ATTENDANCE_FILE, "r") as f:
        next(f)
        for line in f:
            name, timestamp = line.strip().split(",", 1)
            table.insert("", tk.END, values=(name, timestamp))


# ==============================
# MAIN GUI
# ==============================

def open_register_window():
    win = tk.Toplevel()
    win.title("Register Employee")
    win.geometry("350x200")
    win.configure(bg=PRIMARY_BG)

    label = tk.Label(win, text="Enter Employee Name", bg=PRIMARY_BG,
                     fg=TEXT_COLOR, font=("Segoe UI", 13))
    label.pack(pady=10)

    entry = tk.Entry(win, font=("Segoe UI", 13))
    entry.pack(pady=10)

    def submit():
        name = entry.get().strip()
        if not name:
            messagebox.showerror("Error", "Name cannot be empty")
            return
        win.destroy()
        register_face(name)

    create_button(win, "Register", submit).pack(pady=10)


def main_gui():
    root = tk.Tk()
    root.title("Employee Attendance System")
    root.geometry("600x450")
    root.configure(bg=PRIMARY_BG)

    title = tk.Label(root, text="Employee Attendance System",
                     bg=PRIMARY_BG, fg=ACCENT,
                     font=("Segoe UI", 24, "bold"))
    title.pack(pady=30)

    container = tk.Frame(root, bg=PRIMARY_BG)
    container.pack(pady=20)

    create_button(container, "Register Employee", open_register_window).pack(pady=15)
    create_button(container, "Take Attendance", take_attendance).pack(pady=15)
    create_button(container, "View Attendance Records", show_records_window).pack(pady=15)

    root.mainloop()


if __name__ == "__main__":
    main_gui()

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import json, os, csv

DATA_FILE = "students_data.json"
FONT_HEADING = ("Segoe UI", 14, "bold")
FONT_LABEL = ("Segoe UI", 11)
FONT_ENTRY = ("Segoe UI", 11)
FONT_TABLE = ("Segoe UI", 12)
ROW_HEIGHT = 30

students = []

def load_data():
    global students
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r") as f:
                students = json.load(f)
        except Exception:
            students = []
    else:
        students = []
    # Normalize
    for s in students:
        try:
            s["marks"] = float(s.get("marks", 0))
        except Exception:
            s["marks"] = 0.0
        s["roll"] = str(s.get("roll", ""))
        s["name"] = str(s.get("name", ""))

def save_data():
    with open(DATA_FILE, "w") as f:
        json.dump(students, f, indent=2)

def get_grade(marks):
    marks = float(marks)
    if marks >= 90: return "A"
    if marks >= 80: return "B"
    if marks >= 70: return "C"
    if marks >= 60: return "D"
    return "F"

def fmt_marks(m):
    try:
        m = float(m)
    except Exception:
        return str(m)
    if m.is_integer():
        return str(int(m))
    return str(round(m,2)).rstrip('0').rstrip('.')

def compute_competition_ranks(list_of_students):
    """
    Returns a dict mapping roll -> rank.
    Uses standard competition ranking:
    e.g. marks [95,95,90] -> ranks 1,1,3
    """
    sorted_by_marks = sorted(list_of_students, key=lambda x: (-float(x["marks"]), x["roll"]))
    rank_map = {}
    prev_marks = None
    rank = 0
    count = 0
    for s in sorted_by_marks:
        count += 1
        m = float(s["marks"])
        # treat equality directly; marks are floats from input so exact compare is OK here
        if prev_marks is None or m != prev_marks:
            rank = count
            prev_marks = m
        rank_map[s["roll"]] = rank
    return rank_map

def refresh_table():
    # insert rows sorted by roll (numeric if possible)
    for iid in tree.get_children():
        tree.delete(iid)
    def roll_key(x):
        r = x.get("roll","")
        try: return int(r)
        except:
            try: return float(r)
            except: return r
    sorted_list = sorted(students, key=roll_key)

    rank_map = compute_competition_ranks(students)

    for idx, s in enumerate(sorted_list):
        tag = "odd" if idx%2==0 else "even"
        tree.insert("", "end", values=(s["roll"], s["name"], fmt_marks(s["marks"]), s["grade"], rank_map.get(s["roll"], "-")), tags=(tag,))

    status_var.set(f"{len(students)} records loaded")

def clear_form():
    entry_roll.delete(0, tk.END)
    entry_name.delete(0, tk.END)
    entry_marks.delete(0, tk.END)

def on_add():
    roll = entry_roll.get().strip()
    name = entry_name.get().strip()
    marks_str = entry_marks.get().strip()
    if not roll or not name or not marks_str:
        messagebox.showwarning("Missing Data", "Please fill Roll, Name and Marks.")
        return
    for s in students:
        if s["roll"] == roll:
            messagebox.showerror("Duplicate", "A student with this roll number already exists.")
            return
    try:
        marks = float(marks_str)
    except ValueError:
        messagebox.showerror("Invalid Marks", "Marks must be a number (int or float).")
        return
    grade = get_grade(marks)
    students.append({"roll": roll, "name": name, "marks": marks, "grade": grade})
    save_data()
    refresh_table()
    clear_form()
    status_var.set("Added student.")

def on_update():
    roll = entry_roll.get().strip()
    new_marks_str = entry_marks.get().strip()
    if not roll or not new_marks_str:
        messagebox.showwarning("Missing Data", "Enter Roll and new Marks to update.")
        return
    try:
        new_marks = float(new_marks_str)
    except ValueError:
        messagebox.showerror("Invalid Marks", "Marks must be a number.")
        return
    for s in students:
        if s["roll"] == roll:
            s["marks"] = new_marks
            s["grade"] = get_grade(new_marks)
            save_data()
            refresh_table()
            status_var.set("Marks updated.")
            return
    messagebox.showerror("Not Found", "Student not found.")

def on_search():
    roll = entry_roll.get().strip()
    if not roll:
        messagebox.showwarning("Input Required", "Enter Roll number to search.")
        return
    for s in students:
        if s["roll"] == roll:
            entry_name.delete(0, tk.END); entry_name.insert(0, s["name"])
            entry_marks.delete(0, tk.END); entry_marks.insert(0, fmt_marks(s["marks"]))
            status_var.set("Found student.")
            return
    messagebox.showinfo("Not Found", "Student not found.")

def on_delete():
    roll = entry_roll.get().strip()
    if not roll:
        messagebox.showwarning("Input Required", "Enter Roll number to delete.")
        return
    for s in students:
        if s["roll"] == roll:
            if not messagebox.askyesno("Confirm", f"Delete student {s['name']} ({roll})?"):
                return
            students.remove(s)
            save_data()
            refresh_table()
            clear_form()
            status_var.set("Deleted student.")
            return
    messagebox.showinfo("Not Found", "Student not found.")

def on_export_csv():
    if not students:
        messagebox.showinfo("No Data", "No records to export.")
        return
    fn = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV files","*.csv")])
    if not fn: return
    with open(fn,"w",newline='') as f:
        writer = csv.writer(f)
        writer.writerow(["RollNo","Name","Marks","Grade","Rank"])

        rank_map = compute_competition_ranks(students)

        def roll_sort_key(s):
            r = s["roll"]
            try: return int(r)
            except:
                try: return float(r)
                except: return r
        for s in sorted(students, key=roll_sort_key):
            writer.writerow([s["roll"], s["name"], fmt_marks(s["marks"]), s["grade"], rank_map.get(s["roll"],"-")])
    status_var.set(f"Exported CSV to {os.path.basename(fn)}")
    messagebox.showinfo("Exported", "CSV exported successfully.")

def tree_sort(col):

    col_idx = col
    data = [(convert_for_sort(tree.set(k, col_idx), col_idx), k) for k in tree.get_children("")]
    asc = sort_state.get(col_idx, True)
    data.sort(reverse=not asc, key=lambda t: t[0])
    for idx, (_, k) in enumerate(data):
        tree.move(k, "", idx)

    for idx, iid in enumerate(tree.get_children("")):
        tree.item(iid, tags=("odd",) if idx%2==0 else ("even",))
    sort_state[col_idx] = not asc

def convert_for_sort(val, col):
    if col == "roll":
        try: return int(val)
        except:
            try: return float(val)
            except: return val.lower()
    if col == "marks":
        try: return float(val)
        except: return 0.0
    if col == "rank":
        try: return int(val)
        except: return 999999
    return val.lower()

def on_row_selected(event):
    sel = tree.focus()
    if not sel: return
    vals = tree.item(sel, "values")
    if not vals: return
    entry_roll.delete(0, tk.END); entry_roll.insert(0, vals[0])
    entry_name.delete(0, tk.END); entry_name.insert(0, vals[1])
    entry_marks.delete(0, tk.END); entry_marks.insert(0, vals[2])
    status_var.set("Row selected. You can edit or update marks.")

root = tk.Tk()
root.title("Student Grade Checker")

w, h = 1000, 600
ws = root.winfo_screenwidth(); hs = root.winfo_screenheight()
root.geometry(f"{w}x{h}+{(ws-w)//2}+{(hs-h)//2}")
root.minsize(900,550)

style = ttk.Style(root)
try:
    style.theme_use("clam")
except Exception:
    pass
style.configure("TButton", font=FONT_LABEL, padding=6)
style.configure("TLabel", font=FONT_LABEL)
style.configure("TEntry", font=FONT_ENTRY)
style.configure("Treeview", font=FONT_TABLE, rowheight=ROW_HEIGHT)
style.configure("Treeview.Heading", font=(FONT_TABLE[0], 13, "bold"))

menubar = tk.Menu(root)
file_menu = tk.Menu(menubar, tearoff=0)
file_menu.add_command(label="Export CSV...", command=on_export_csv)
file_menu.add_separator()
file_menu.add_command(label="Exit", command=root.quit)
menubar.add_cascade(label="File", menu=file_menu)

help_menu = tk.Menu(menubar, tearoff=0)
help_menu.add_command(label="About", command=lambda: messagebox.showinfo("About", "Student Grade Checker\nImproved UI"))
menubar.add_cascade(label="Help", menu=help_menu)

root.config(menu=menubar)

container = ttk.Frame(root, padding=(12,12))
container.pack(fill="both", expand=True)

left = ttk.Frame(container)
left.pack(side="left", fill="y", padx=(0,10))

right = ttk.Frame(container)
right.pack(side="right", fill="both", expand=True)

title = ttk.Label(left, text="Add / Edit Student", font=FONT_HEADING)
title.pack(anchor="w", pady=(0,8))

frm = ttk.Frame(left)
frm.pack(fill="y", expand=True)

ttk.Label(frm, text="Roll Number:").grid(row=0, column=0, sticky="w", pady=6)
entry_roll = ttk.Entry(frm, width=20)
entry_roll.grid(row=0, column=1, pady=6, padx=(8,0))

ttk.Label(frm, text="Name:").grid(row=1, column=0, sticky="w", pady=6)
entry_name = ttk.Entry(frm, width=24)
entry_name.grid(row=1, column=1, pady=6, padx=(8,0))

ttk.Label(frm, text="Marks:").grid(row=2, column=0, sticky="w", pady=6)
entry_marks = ttk.Entry(frm, width=12)
entry_marks.grid(row=2, column=1, pady=6, padx=(8,0), sticky="w")

btn_frame = ttk.Frame(left)
btn_frame.pack(pady=(12,0), fill="x")

ttk.Button(btn_frame, text="Add", command=on_add).grid(row=0, column=0, padx=6, pady=6, sticky="ew")
ttk.Button(btn_frame, text="Update Marks", command=on_update).grid(row=0, column=1, padx=6, pady=6, sticky="ew")
ttk.Button(btn_frame, text="Search", command=on_search).grid(row=1, column=0, padx=6, pady=6, sticky="ew")
ttk.Button(btn_frame, text="Delete", command=on_delete).grid(row=1, column=1, padx=6, pady=6, sticky="ew")
ttk.Button(btn_frame, text="Clear", command=clear_form).grid(row=2, column=0, columnspan=2, padx=6, pady=6, sticky="ew")
ttk.Button(btn_frame, text="Export CSV", command=on_export_csv).grid(row=3, column=0, columnspan=2, padx=6, pady=6, sticky="ew")

rtitle = ttk.Label(right, text="Records", font=(FONT_HEADING[0], 18, "bold"))
rtitle.pack(anchor="n", pady=(0,6))

table_frame = ttk.Frame(right)
table_frame.pack(fill="both", expand=True)

cols = ("roll","name","marks","grade","rank")
tree = ttk.Treeview(table_frame, columns=cols, show="headings", selectmode="browse")
tree.pack(side="left", fill="both", expand=True)

vsb = ttk.Scrollbar(table_frame, orient="vertical", command=tree.yview)
vsb.pack(side="left", fill="y")
tree.configure(yscrollcommand=vsb.set)

hsb = ttk.Scrollbar(right, orient="horizontal", command=tree.xview)
hsb.pack(side="bottom", fill="x")
tree.configure(xscrollcommand=hsb.set)

tree.heading("roll", text="RollNo", command=lambda: tree_sort("roll"))
tree.heading("name", text="Name", command=lambda: tree_sort("name"))
tree.heading("marks", text="Marks", command=lambda: tree_sort("marks"))
tree.heading("grade", text="Grade", command=lambda: tree_sort("grade"))
tree.heading("rank", text="Rank", command=lambda: tree_sort("rank"))

tree.column("roll", width=90, anchor="center")
tree.column("name", width=360, anchor="w")
tree.column("marks", width=90, anchor="center")
tree.column("grade", width=90, anchor="center")
tree.column("rank", width=80, anchor="center")

tree.tag_configure("odd", background="#ffffff")
tree.tag_configure("even", background="#f2f6ff")

tree.bind("<<TreeviewSelect>>", on_row_selected)

status_var = tk.StringVar(value="Ready")
status = ttk.Label(root, textvariable=status_var, relief="sunken", anchor="w")
status.pack(side="bottom", fill="x")

sort_state = {"roll": True, "name": True, "marks": True, "grade": True, "rank": True}

load_data()
refresh_table()

root.mainloop()
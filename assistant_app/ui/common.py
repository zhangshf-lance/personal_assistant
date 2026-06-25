import os
import tkinter as tk
import calendar
from datetime import date, datetime
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from ..constants import APP_TITLE
from ..store import parse_date
from .rich_text import RichTextEditor


class FormDialog(tk.Toplevel):
    def __init__(self, app, title, fields, values=None):
        super().__init__(app.root)
        self.app = app
        self.title(title)
        self.resizable(True, True)
        self.result = None
        self.fields = {}
        values = values or {}

        body = ttk.Frame(self, padding=18)
        body.grid(row=0, column=0, sticky="nsew")
        body.columnconfigure(1, weight=1)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        for row, field in enumerate(fields):
            name = field["name"]
            kind = field.get("kind", "entry")
            default = values.get(name, field.get("default", ""))
            ttk.Label(body, text=field["label"]).grid(row=row, column=0, sticky="nw", padx=(0, 12), pady=6)

            if kind == "combo":
                widget = ttk.Combobox(body, values=field["values"], state="readonly", width=34)
                widget.set(default or field["values"][0])
            elif kind == "date":
                widget = DateEntry(body, self, default or "")
            elif kind == "time":
                widget = TimeEntry(body, default or "")
            elif kind == "datetime":
                widget = DateTimeEntry(body, self, default or "")
            elif kind == "text":
                widget = tk.Text(body, width=54, height=field.get("height", 6), wrap="word")
                widget.insert("1.0", default or "")
                app.register_text(widget)
            elif kind == "richtext":
                widget = RichTextEditor(body, app, default or "", height=field.get("height", 14))
            elif kind == "file":
                holder = ttk.Frame(body)
                widget = ttk.Entry(holder, width=46)
                widget.insert(0, default or "")
                widget.pack(side="left", fill="x", expand=True)
                ttk.Button(holder, text="浏览...", command=lambda entry=widget: self.choose_program(entry)).pack(
                    side="left", padx=(8, 0)
                )
                holder.grid(row=row, column=1, sticky="ew", pady=6)
                self.fields[name] = (widget, "entry")
                continue
            else:
                widget = ttk.Entry(body, width=46)
                widget.insert(0, default or "")

            widget.grid(row=row, column=1, sticky="nsew" if kind in ("text", "richtext") else "ew", pady=6)
            if kind in ("text", "richtext"):
                body.rowconfigure(row, weight=1)
            self.fields[name] = (widget, kind)

        actions = ttk.Frame(body)
        actions.grid(row=len(fields), column=0, columnspan=2, sticky="e", pady=(14, 0))
        ttk.Button(actions, text="取消", command=self.destroy).pack(side="right", padx=(8, 0))
        ttk.Button(actions, text="保存", command=self.save).pack(side="right")

        self.bind("<Escape>", lambda _event: self.destroy())
        self.transient(app.root)
        self.attributes("-topmost", True)
        self.grab_set()
        self.geometry("900x700" if any(f.get("kind") == "richtext" for f in fields) else "")
        self.wait_visibility()
        self.lift()
        self.focus_force()
        app.apply_theme()

    def choose_program(self, entry):
        path = filedialog.askopenfilename(
            parent=self,
            title="选择可运行程序",
            filetypes=[("可运行程序", "*.exe *.bat *.cmd *.ps1 *.lnk"), ("所有文件", "*.*")],
        )
        if path:
            entry.delete(0, "end")
            entry.insert(0, path)

    def save(self):
        data = {}
        for name, (widget, kind) in self.fields.items():
            if kind == "text":
                data[name] = widget.get("1.0", "end").strip()
            elif kind == "richtext":
                data[name] = widget.dump()
            else:
                data[name] = widget.get().strip()
        self.result = data
        self.destroy()


class DateEntry(ttk.Frame):
    def __init__(self, master, dialog, value=""):
        super().__init__(master)
        self.dialog = dialog
        self.var = tk.StringVar(value=value)
        ttk.Entry(self, textvariable=self.var, width=18).pack(side="left", fill="x", expand=True)
        ttk.Button(self, text="选择日期", command=self.pick_date).pack(side="left", padx=(8, 0))

    def get(self):
        return self.var.get()

    def pick_date(self):
        DatePicker(self.dialog, self.var)


class TimeEntry(ttk.Frame):
    def __init__(self, master, value=""):
        super().__init__(master)
        parts = (value or "").split(":")
        hour = parts[0] if len(parts) >= 1 and parts[0].isdigit() else ""
        minute = parts[1] if len(parts) >= 2 and parts[1].isdigit() else "00"
        self.hour_var = tk.StringVar(value=hour)
        self.minute_var = tk.StringVar(value=minute)
        hours = [""] + [f"{item:02d}" for item in range(24)]
        minutes = [f"{item:02d}" for item in range(60)]
        ttk.Combobox(self, textvariable=self.hour_var, values=hours, width=5, state="readonly").pack(side="left")
        ttk.Label(self, text=":").pack(side="left", padx=3)
        ttk.Combobox(self, textvariable=self.minute_var, values=minutes, width=5, state="readonly").pack(side="left")

    def get(self):
        hour = self.hour_var.get().strip()
        minute = self.minute_var.get().strip() or "00"
        return f"{hour}:{minute}" if hour else ""


class DateTimeEntry(ttk.Frame):
    def __init__(self, master, dialog, value=""):
        super().__init__(master)
        date_part = ""
        time_part = ""
        if value:
            pieces = value.split()
            date_part = pieces[0]
            if len(pieces) > 1:
                time_part = pieces[1]
        self.date_entry = DateEntry(self, dialog, date_part)
        self.date_entry.pack(side="left", fill="x", expand=True)
        self.time_entry = TimeEntry(self, time_part)
        self.time_entry.pack(side="left", padx=(8, 0))

    def get(self):
        date_part = self.date_entry.get().strip()
        time_part = self.time_entry.get().strip()
        if date_part and time_part:
            return f"{date_part} {time_part}"
        return date_part


class DatePicker(tk.Toplevel):
    def __init__(self, parent, target_var):
        super().__init__(parent)
        self.target_var = target_var
        self.title("选择日期")
        self.resizable(False, False)
        self.transient(parent)
        self.attributes("-topmost", True)
        today = date.today()
        try:
            selected = datetime.strptime(target_var.get(), "%Y-%m-%d").date()
        except ValueError:
            selected = today
        self.year = selected.year
        self.month = selected.month
        self.build()
        self.grab_set()
        self.lift()
        self.focus_force()

    def build(self):
        for child in self.winfo_children():
            child.destroy()
        body = ttk.Frame(self, padding=12)
        body.pack(fill="both", expand=True)
        header = ttk.Frame(body)
        header.grid(row=0, column=0, columnspan=7, sticky="ew", pady=(0, 8))
        ttk.Button(header, text="<", width=3, command=self.prev_month).pack(side="left")
        ttk.Label(header, text=f"{self.year}-{self.month:02d}", style="Section.TLabel").pack(side="left", padx=18)
        ttk.Button(header, text=">", width=3, command=self.next_month).pack(side="left")
        for col, name in enumerate(["一", "二", "三", "四", "五", "六", "日"]):
            ttk.Label(body, text=name).grid(row=1, column=col, padx=4, pady=4)
        for row, week in enumerate(calendar.monthcalendar(self.year, self.month), start=2):
            for col, day in enumerate(week):
                if day == 0:
                    ttk.Label(body, text="").grid(row=row, column=col, padx=3, pady=3)
                else:
                    ttk.Button(body, text=str(day), width=4, command=lambda d=day: self.select_day(d)).grid(
                        row=row, column=col, padx=3, pady=3
                    )

    def prev_month(self):
        self.month -= 1
        if self.month == 0:
            self.month = 12
            self.year -= 1
        self.build()

    def next_month(self):
        self.month += 1
        if self.month == 13:
            self.month = 1
            self.year += 1
        self.build()

    def select_day(self, day):
        self.target_var.set(f"{self.year}-{self.month:02d}-{day:02d}")
        self.destroy()


class CrudPage(ttk.Frame):
    def __init__(self, app, table, title, columns, fields, search_cols, empty_title, runnable=False):
        super().__init__(app.notebook, padding=14)
        self.app = app
        self.store = app.store
        self.table = table
        self.title = title
        self.columns = columns
        self.fields = fields
        self.search_cols = search_cols
        self.empty_title = empty_title
        self.runnable = runnable
        self.tool_icons = {}
        self.build()

    def build(self):
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)
        top = ttk.Frame(self, style="Surface.TFrame", padding=(6, 6, 6, 10))
        top.grid(row=0, column=0, sticky="ew")
        top.columnconfigure(1, weight=1)

        ttk.Label(top, text=self.title, style="PageTitle.TLabel").grid(row=0, column=0, sticky="w")
        self.search_var = tk.StringVar()
        ttk.Entry(top, textvariable=self.search_var).grid(row=0, column=1, sticky="ew", padx=14)
        ttk.Button(top, text="搜索", command=self.refresh).grid(row=0, column=2, padx=(0, 8))
        ttk.Button(top, text="新增", command=self.add).grid(row=0, column=3)

        actions = ttk.Frame(self, style="Toolbar.TFrame", padding=(6, 4))
        actions.grid(row=1, column=0, sticky="ew", pady=(4, 10))
        ttk.Button(actions, text="编辑", command=self.edit).pack(side="left")
        ttk.Button(actions, text="删除", command=self.delete).pack(side="left", padx=8)
        if self.runnable:
            ttk.Button(actions, text="运行", command=self.run_selected).pack(side="left", padx=(0, 8))
        ttk.Button(actions, text="刷新", command=self.refresh).pack(side="left")

        tree_columns = [col[0] for col in self.columns]
        if self.runnable and self.table == "custom_tools":
            tree_columns = [col[0] for col in self.columns if col[0] != "name"]
            self.tree = ttk.Treeview(self, columns=tree_columns, show="tree headings", height=16)
            self.tree.heading("#0", text="工具")
            self.tree.column("#0", width=260, anchor="w")
        else:
            self.tree = ttk.Treeview(self, columns=tree_columns, show="headings", height=16)
        self.tree.grid(row=2, column=0, sticky="nsew")
        for key, label, width in self.columns:
            if key == "name" and self.runnable and self.table == "custom_tools":
                continue
            self.tree.heading(key, text=label)
            self.tree.column(key, width=width, anchor="w")
        self.tree.bind("<Double-1>", lambda _event: self.run_selected() if self.runnable else self.edit())
        scroll = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        scroll.grid(row=2, column=1, sticky="ns")
        self.tree.configure(yscrollcommand=scroll.set)
        self.refresh()

    def build_where(self):
        keyword = self.search_var.get().strip()
        if not keyword:
            return "", ()
        where = " OR ".join(f"{col} LIKE ?" for col in self.search_cols)
        return f"WHERE {where}", tuple(f"%{keyword}%" for _ in self.search_cols)

    def refresh(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        where, params = self.build_where()
        for row in self.store.list_rows(self.table, where, params):
            if self.runnable and self.table == "custom_tools":
                values = [row[col[0]] for col in self.columns if col[0] != "name"]
                self.tree.insert(
                    "",
                    "end",
                    iid=str(row["id"]),
                    text=row["name"],
                    image=self.tool_icon(row["command"]),
                    values=values,
                )
            else:
                self.tree.insert("", "end", iid=str(row["id"]), values=[row[col[0]] for col in self.columns])
        self.app.refresh_home()

    def tool_icon(self, command):
        suffix = Path(command or "").suffix.lower()
        color = {
            ".exe": "#2563eb",
            ".bat": "#7c3aed",
            ".cmd": "#7c3aed",
            ".ps1": "#16a34a",
            ".lnk": "#f59e0b",
        }.get(suffix, "#64748b")
        if color in self.tool_icons:
            return self.tool_icons[color]
        image = tk.PhotoImage(width=24, height=24)
        image.put(color, to=(0, 0, 24, 24))
        image.put("#ffffff", to=(5, 5, 19, 19))
        image.put(color, to=(8, 8, 16, 16))
        self.tool_icons[color] = image
        return image

    def current_id(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showinfo(APP_TITLE, f"请先选择一条{self.empty_title}。")
            return None
        return int(selected[0])

    def add(self):
        dialog = FormDialog(self.app, f"新增{self.empty_title}", self.fields)
        self.wait_window(dialog)
        if dialog.result is not None:
            self.save_dialog(dialog.result)

    def edit(self):
        item_id = self.current_id()
        if not item_id:
            return
        dialog = FormDialog(self.app, f"编辑{self.empty_title}", self.fields, dict(self.store.get(self.table, item_id)))
        self.wait_window(dialog)
        if dialog.result is not None:
            self.save_dialog(dialog.result, item_id)

    def save_dialog(self, result, item_id=None):
        try:
            self.store.save(self.table, self.clean(result), item_id)
            self.refresh()
        except ValueError as exc:
            messagebox.showerror(APP_TITLE, str(exc))

    def delete(self):
        item_id = self.current_id()
        if item_id and messagebox.askyesno(APP_TITLE, "确定删除所选记录吗？"):
            self.store.delete(self.table, item_id)
            self.refresh()

    def run_selected(self):
        item_id = self.current_id()
        if not item_id:
            return
        row = self.store.get(self.table, item_id)
        program_path = (row["command"] or "").strip().strip('"')
        if not Path(program_path).exists():
            messagebox.showerror(APP_TITLE, f"程序路径不存在：\n{program_path}")
            return
        try:
            os.startfile(program_path)
        except OSError as exc:
            messagebox.showerror(APP_TITLE, f"工具调用失败：{exc}")

    def clean(self, data):
        title_key = "title" if "title" in data else "name"
        if not data.get(title_key):
            raise ValueError("名称/标题不能为空")
        if self.table == "custom_tools":
            data["command"] = (data.get("command") or "").strip().strip('"')
            data["args"] = ""
            if not data["command"]:
                raise ValueError("请指定可运行程序路径")
            if not Path(data["command"]).exists():
                raise ValueError("指定的程序路径不存在")
        for key in ("due_date", "event_date"):
            if key in data:
                try:
                    data[key] = parse_date(data[key])
                except ValueError as exc:
                    raise ValueError("日期格式应为 YYYY-MM-DD") from exc
        return data

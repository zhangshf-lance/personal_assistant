import os
import tkinter as tk
from datetime import date, datetime, time
from tkinter import messagebox, ttk

from .constants import (
    APP_TITLE,
    DB_PATH,
    FONT_CANDIDATES,
    NOTE_FORMATS,
    PRIORITIES,
    REPEAT_RULES,
    STATUSES,
)
from .store import Store, today_text
from .theme import THEMES, apply_style, resolve_font
from .tray_bridge import TrayBridge
from .ui.common import CrudPage
from .ui.pages import EyeCarePage, HomePage, ToolsPage


NAV_ITEMS = [
    ("首页", "#2563eb"),
    ("任务", "#16a34a"),
    ("日程", "#f59e0b"),
    ("笔记", "#7c3aed"),
    ("联系人", "#0891b2"),
    ("护眼", "#dc2626"),
    ("工具", "#475569"),
    ("自定义工具", "#be185d"),
]


class AssistantApp:
    def __init__(self, root):
        self.root = root
        self.root.title(APP_TITLE)
        self.root.geometry("1240x800")
        self.root.minsize(1040, 660)
        self.store = Store(DB_PATH)
        self.text_widgets = []
        self.nav_buttons = []
        self.break_job = None
        self.reminder_job = None
        self.reminded_items = set()
        self.exiting = False

        self.style = ttk.Style()
        if "vista" in self.style.theme_names():
            self.style.theme_use("vista")
        self.style.layout("Content.TNotebook.Tab", [])
        self.font_family = resolve_font(root, FONT_CANDIDATES)
        self.apply_theme()

        self.build()
        self.apply_theme()
        self.tray = TrayBridge(APP_TITLE, self.restore_from_tray, self.exit_app)
        self.root.protocol("WM_DELETE_WINDOW", self.minimize_to_tray)
        self.schedule_break()
        self.schedule_due_reminders(initial=True)
        self.poll_tray_bridge()
        if os.environ.get("PERSONAL_ASSISTANT_TRAY_SMOKE") == "1":
            self.root.after(300, self.minimize_to_tray)
            self.root.after(900, self._smoke_restore_signal)
            self.root.after(1800, self.exit_app)

    def build(self):
        self.shell = ttk.Frame(self.root)
        self.shell.pack(fill="both", expand=True)
        self.shell.columnconfigure(1, weight=1)
        self.shell.rowconfigure(0, weight=1)

        self.nav = tk.Frame(self.shell, width=220, bd=0, highlightthickness=0)
        self.nav.grid(row=0, column=0, sticky="ns")
        self.nav.grid_propagate(False)

        self.notebook = ttk.Notebook(self.shell, style="Content.TNotebook")
        self.notebook.grid(row=0, column=1, sticky="nsew")

        self.add_page("首页", HomePage(self))

        task_page = CrudPage(
            self,
            "tasks",
            "任务管理",
            [
                ("title", "标题", 260),
                ("priority", "优先级", 80),
                ("status", "状态", 100),
                ("due_date", "截止日期", 120),
                ("category", "分类/项目", 140),
                ("reminder", "提醒", 140),
            ],
            [
                {"name": "title", "label": "标题"},
                {"name": "priority", "label": "优先级", "kind": "combo", "values": PRIORITIES},
                {"name": "status", "label": "状态", "kind": "combo", "values": STATUSES},
                {"name": "due_date", "label": "截止日期", "kind": "date"},
                {"name": "category", "label": "分类/项目"},
                {"name": "reminder", "label": "提醒时间", "kind": "datetime"},
                {"name": "notes", "label": "备注", "kind": "text"},
            ],
            ["title", "category", "notes"],
            "任务",
        )
        self.add_page("任务", task_page)

        event_page = CrudPage(
            self,
            "events",
            "日程管理",
            [
                ("event_date", "日期", 120),
                ("start_time", "开始", 80),
                ("end_time", "结束", 80),
                ("title", "标题", 260),
                ("repeat_rule", "重复", 100),
                ("location", "地点", 160),
                ("reminder", "提醒", 140),
            ],
            [
                {"name": "title", "label": "标题"},
                {"name": "event_date", "label": "日期", "default": today_text(), "kind": "date"},
                {"name": "start_time", "label": "开始时间", "kind": "time"},
                {"name": "end_time", "label": "结束时间", "kind": "time"},
                {"name": "repeat_rule", "label": "重复", "kind": "combo", "values": REPEAT_RULES},
                {"name": "reminder", "label": "提醒时间", "kind": "datetime"},
                {"name": "location", "label": "地点"},
                {"name": "notes", "label": "备注", "kind": "text"},
            ],
            ["title", "location", "notes"],
            "日程",
        )
        self.add_page("日程", event_page)

        note_page = CrudPage(
            self,
            "notes",
            "笔记管理",
            [
                ("title", "标题", 280),
                ("category", "分类", 150),
                ("format", "格式", 110),
                ("updated_at", "更新时间", 170),
            ],
            [
                {"name": "title", "label": "标题"},
                {"name": "category", "label": "分类/主题"},
                {"name": "format", "label": "格式", "kind": "combo", "values": NOTE_FORMATS},
                {"name": "content", "label": "内容", "kind": "richtext", "height": 16},
            ],
            ["title", "category", "content"],
            "笔记",
        )
        self.add_page("笔记", note_page)

        contact_page = CrudPage(
            self,
            "contacts",
            "联系人",
            [
                ("name", "姓名", 180),
                ("phone", "电话", 140),
                ("email", "邮箱", 220),
                ("company", "公司", 170),
                ("relation_group", "分组", 140),
            ],
            [
                {"name": "name", "label": "姓名"},
                {"name": "phone", "label": "电话"},
                {"name": "email", "label": "邮箱"},
                {"name": "company", "label": "公司"},
                {"name": "relation_group", "label": "分组"},
                {"name": "address", "label": "地址"},
                {"name": "notes", "label": "备注", "kind": "text"},
            ],
            ["name", "phone", "email", "company", "relation_group", "notes"],
            "联系人",
        )
        self.add_page("联系人", contact_page)

        self.add_page("护眼", EyeCarePage(self))
        self.add_page("工具", ToolsPage(self))

        self.custom_tools = CrudPage(
            self,
            "custom_tools",
            "自定义工具",
            [("name", "名称", 180), ("category", "类别", 140), ("command", "程序路径", 560)],
            [
                {"name": "name", "label": "名称"},
                {"name": "category", "label": "类别"},
                {"name": "command", "label": "可运行程序路径", "kind": "file"},
                {"name": "notes", "label": "说明", "kind": "text"},
            ],
            ["name", "category", "command", "notes"],
            "工具",
            runnable=True,
        )
        self.add_page("自定义工具", self.custom_tools)
        self.select_page(0)
        self.refresh_home()

    def add_page(self, title, page):
        index = len(self.notebook.tabs())
        self.notebook.add(page, text=title)
        color = NAV_ITEMS[index][1] if index < len(NAV_ITEMS) else "#64748b"
        button = tk.Button(
            self.nav,
            text=title,
            anchor="w",
            relief="flat",
            bd=0,
            width=12,
            padx=20,
            pady=13,
            command=lambda idx=index: self.select_page(idx),
        )
        button.pack(fill="x", padx=12, pady=5)
        self.nav_buttons.append((button, color, title))

    def select_page(self, index):
        self.notebook.select(index)
        self.update_nav_selection(index)

    def update_nav_selection(self, selected_index=None):
        if selected_index is None:
            selected_index = self.notebook.index(self.notebook.select())
        theme = THEMES.get(self.store.setting("theme", "清爽"), THEMES["清爽"])
        font_size = int(self.store.setting("font_size", "18"))
        for index, (button, color, title) in enumerate(self.nav_buttons):
            if index == selected_index:
                button.configure(
                    text=f"▶ {title}",
                    bg=color,
                    fg="#ffffff",
                    activebackground=color,
                    activeforeground="#ffffff",
                    font=(self.font_family, font_size, "bold"),
                )
            else:
                button.configure(
                    text=f"  {title}",
                    bg=color,
                    fg="#ffffff",
                    activebackground=color,
                    activeforeground="#ffffff",
                    font=(self.font_family, font_size, "bold"),
                )

    def register_text(self, widget):
        self.text_widgets.append(widget)

    def refresh_home(self):
        if hasattr(self, "home"):
            self.home.refresh()

    def apply_theme(self):
        theme = THEMES.get(self.store.setting("theme", "清爽"), THEMES["清爽"])
        size = int(self.store.setting("font_size", "18"))
        self.root.attributes("-topmost", self.store.setting("focus_topmost", "0") == "1")
        apply_style(self.root, self.style, theme, self.font_family, size, self.text_widgets)
        if hasattr(self, "nav"):
            self.nav.configure(bg=theme["bg"])
            self.update_nav_selection()

    def schedule_break(self):
        if self.break_job:
            self.root.after_cancel(self.break_job)
            self.break_job = None
        if self.store.setting("break_enabled", "1") != "1":
            return
        minutes = max(1, int(self.store.setting("break_minutes", "20")))
        self.break_job = self.root.after(minutes * 60 * 1000, self.show_break_reminder)

    def show_break_reminder(self):
        seconds = max(5, int(self.store.setting("break_seconds", "20")))
        self.show_toast("护眼提醒", f"请看向远处，休息 {seconds} 秒。")
        self.schedule_break()

    def schedule_due_reminders(self, initial=False):
        if self.reminder_job:
            self.root.after_cancel(self.reminder_job)
            self.reminder_job = None
        if initial:
            self.root.after(3000, self.check_due_reminders)
        else:
            self.check_due_reminders()
        self.reminder_job = self.root.after(60 * 1000, self.schedule_due_reminders)

    def check_due_reminders(self):
        now = datetime.now()
        today = date.today().strftime("%Y-%m-%d")

        tasks = self.store.conn.execute(
            "SELECT id, title, due_date, reminder FROM tasks WHERE status != '已完成' AND (due_date != '' OR reminder != '')"
        ).fetchall()
        for task in tasks:
            due = False
            if task["due_date"] and task["due_date"] <= today:
                due = True
            if self.reminder_is_due(task["reminder"], now):
                due = True
            key = ("task", task["id"], today if task["due_date"] else task["reminder"])
            if due and key not in self.reminded_items:
                self.reminded_items.add(key)
                when = task["due_date"] or task["reminder"] or "已到期"
                self.show_toast("任务提醒", f"{task['title']}\n时间：{when}")

        events = self.store.conn.execute(
            "SELECT id, title, event_date, start_time, reminder FROM events WHERE event_date != ''"
        ).fetchall()
        for event in events:
            due = self.event_is_due(event, now)
            if self.reminder_is_due(event["reminder"], now):
                due = True
            key = ("event", event["id"], event["event_date"], event["start_time"])
            if due and key not in self.reminded_items:
                self.reminded_items.add(key)
                when = " ".join(part for part in (event["event_date"], event["start_time"]) if part)
                self.show_toast("日程提醒", f"{event['title']}\n时间：{when or '已到期'}")

    def reminder_is_due(self, value, now):
        value = (value or "").strip()
        if not value:
            return False
        formats = ["%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d", "%H:%M"]
        for fmt in formats:
            try:
                parsed = datetime.strptime(value, fmt)
                if fmt == "%H:%M":
                    parsed = datetime.combine(now.date(), parsed.time())
                return parsed <= now
            except ValueError:
                pass
        return False

    def event_is_due(self, event, now):
        try:
            event_day = datetime.strptime(event["event_date"], "%Y-%m-%d").date()
        except ValueError:
            return False
        if event_day < now.date():
            return True
        if event_day > now.date():
            return False
        start_time = (event["start_time"] or "").strip()
        if not start_time:
            return True
        for fmt in ("%H:%M", "%H:%M:%S"):
            try:
                parsed_time = datetime.strptime(start_time, fmt).time()
                return datetime.combine(event_day, parsed_time) <= now
            except ValueError:
                pass
        return True

    def show_toast(self, title, message, duration=8000):
        toast = tk.Toplevel(self.root)
        toast.title(title)
        toast.attributes("-topmost", True)
        toast.overrideredirect(True)
        theme = THEMES.get(self.store.setting("theme", "清爽"), THEMES["清爽"])
        frame = tk.Frame(toast, bg=theme["selected_bg"], padx=16, pady=12)
        frame.pack(fill="both", expand=True)
        tk.Label(
            frame,
            text=title,
            bg=theme["selected_bg"],
            fg=theme["selected_fg"],
            font=(self.font_family, 16, "bold"),
            anchor="w",
        ).pack(fill="x")
        tk.Label(
            frame,
            text=message,
            bg=theme["selected_bg"],
            fg=theme["selected_fg"],
            font=(self.font_family, 14),
            justify="left",
            anchor="w",
            wraplength=320,
        ).pack(fill="x", pady=(8, 0))
        toast.update_idletasks()
        width = 380
        height = max(110, toast.winfo_reqheight())
        screen_width = toast.winfo_screenwidth()
        screen_height = toast.winfo_screenheight()
        x = screen_width - width - 24
        y = screen_height - height - 72
        toast.geometry(f"{width}x{height}+{x}+{y}")
        toast.bind("<Button-1>", lambda _event: toast.destroy())
        toast.after(duration, toast.destroy)

    def minimize_to_tray(self):
        if self.exiting:
            self.root.destroy()
            return
        self.root.withdraw()
        self.tray.show()

    def restore_from_tray(self):
        self.root.after(0, self._restore_from_tray)

    def _restore_from_tray(self):
        if hasattr(self, "tray"):
            self.tray.hide()
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()

    def exit_app(self):
        self.root.after(0, self._exit_app)

    def _exit_app(self):
        self.exiting = True
        if self.reminder_job:
            self.root.after_cancel(self.reminder_job)
        if hasattr(self, "tray"):
            self.tray.hide()
        self.root.destroy()

    def _smoke_restore_signal(self):
        if hasattr(self, "tray"):
            self.tray.restore_file.write_text("restore", encoding="utf-8")

    def poll_tray_bridge(self):
        if self.exiting:
            return
        if hasattr(self, "tray"):
            self.tray.poll()
        self.root.after(300, self.poll_tray_bridge)


def main():
    root = tk.Tk()
    AssistantApp(root)
    root.mainloop()

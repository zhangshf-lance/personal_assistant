import ast
import math
import subprocess
import time
import tkinter as tk
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta
from tkinter import messagebox, ttk

from ..constants import APP_TITLE, DB_PATH
from ..store import today_text
from ..theme import THEMES


class HomePage(ttk.Frame):
    def __init__(self, app):
        super().__init__(app.notebook, padding=16)
        self.app = app
        self.cards = {}
        self.build()

    def build(self):
        self.columnconfigure((0, 1, 2, 3), weight=1)
        ttk.Label(self, text="今天", style="Hero.TLabel").grid(row=0, column=0, columnspan=4, sticky="w")
        ttk.Label(self, text=f"数据文件：{DB_PATH}", style="Muted.TLabel").grid(
            row=1, column=0, columnspan=4, sticky="w", pady=(3, 14)
        )

        items = [
            ("tasks_total", "任务总数"),
            ("tasks_open", "未完成任务"),
            ("tasks_due", "已到期任务"),
            ("events_total", "日程总数"),
            ("events_today", "今日日程"),
            ("events_week", "7天内日程"),
            ("notes_total", "笔记"),
            ("contacts_total", "联系人"),
            ("tools_total", "自定义工具"),
        ]
        for index, (key, label) in enumerate(items):
            card = ttk.Frame(self, style="Card.TFrame", padding=18)
            card.grid(row=2 + index // 4, column=index % 4, sticky="nsew", padx=6, pady=6)
            value = ttk.Label(card, text="0", style="Metric.TLabel")
            value.pack(anchor="w")
            ttk.Label(card, text=label, style="CardMuted.TLabel").pack(anchor="w", pady=(4, 0))
            self.cards[key] = value

        ttk.Label(self, text="近期提醒", style="Section.TLabel").grid(
            row=5, column=0, columnspan=4, sticky="w", pady=(20, 8)
        )
        self.reminders = tk.Text(self, height=10, wrap="word", state="disabled")
        self.reminders.grid(row=6, column=0, columnspan=4, sticky="nsew")
        self.app.register_text(self.reminders)
        self.rowconfigure(6, weight=1)

    def refresh(self):
        data = self.app.store.dashboard()
        for key, label in self.cards.items():
            label.configure(text=str(data.get(key, 0)))

        today = today_text()
        limit = (date.today() + timedelta(days=3)).strftime("%Y-%m-%d")
        upcoming_tasks = self.app.store.list_rows(
            "tasks", "WHERE status != '已完成' AND due_date != '' AND due_date <= ?", (limit,)
        )
        upcoming_events = self.app.store.list_rows("events", "WHERE event_date BETWEEN ? AND ?", (today, limit))
        lines = [f"任务 {task['due_date']} [{task['priority']}] {task['title']}" for task in upcoming_tasks[:8]]
        for event in upcoming_events[:8]:
            when = " ".join(part for part in (event["event_date"], event["start_time"]) if part)
            lines.append(f"日程 {when} {event['title']}")
        if not lines:
            lines.append("未来 3 天暂无到期任务或日程。")

        self.reminders.configure(state="normal")
        self.reminders.delete("1.0", "end")
        self.reminders.insert("1.0", "\n".join(lines))
        self.reminders.configure(state="disabled")


class EyeCarePage(ttk.Frame):
    def __init__(self, app):
        super().__init__(app.notebook, padding=16)
        self.app = app
        self.build()

    def build(self):
        self.columnconfigure(1, weight=1)
        ttk.Label(self, text="护眼保护", style="PageTitle.TLabel").grid(row=0, column=0, columnspan=3, sticky="w")
        self.theme_var = tk.StringVar(value=self.app.store.setting("theme", "清爽"))
        self.font_var = tk.IntVar(value=int(self.app.store.setting("font_size", "18")))
        self.break_var = tk.BooleanVar(value=self.app.store.setting("break_enabled", "1") == "1")
        self.minutes_var = tk.IntVar(value=int(self.app.store.setting("break_minutes", "20")))
        self.seconds_var = tk.IntVar(value=int(self.app.store.setting("break_seconds", "20")))
        self.topmost_var = tk.BooleanVar(value=self.app.store.setting("focus_topmost", "0") == "1")

        self.add_row(1, "界面模式", ttk.Combobox(self, textvariable=self.theme_var, values=list(THEMES), state="readonly"))
        self.add_row(2, "字体大小", ttk.Spinbox(self, from_=12, to=30, textvariable=self.font_var, width=8))
        self.add_row(3, "休息提醒", ttk.Checkbutton(self, text="启用 20-20-20 护眼休息提醒", variable=self.break_var))
        self.add_row(4, "间隔分钟", ttk.Spinbox(self, from_=5, to=120, textvariable=self.minutes_var, width=8))
        self.add_row(5, "休息秒数", ttk.Spinbox(self, from_=5, to=300, textvariable=self.seconds_var, width=8))
        self.add_row(6, "专注模式", ttk.Checkbutton(self, text="窗口置顶，减少切换干扰", variable=self.topmost_var))

        actions = ttk.Frame(self, style="Toolbar.TFrame")
        actions.grid(row=7, column=0, columnspan=3, sticky="w", pady=(12, 20))
        ttk.Button(actions, text="应用设置", command=self.save).pack(side="left")
        ttk.Button(actions, text="立即休息提醒", command=self.app.show_break_reminder).pack(side="left", padx=8)

        note = tk.Text(self, height=6, wrap="word")
        note.insert("1.0", "界面优先使用“思源宋体 CN Heavy”。如果系统未安装，会自动回退到可用字体。")
        note.configure(state="disabled")
        note.grid(row=8, column=0, columnspan=3, sticky="nsew")
        self.app.register_text(note)
        self.rowconfigure(8, weight=1)

    def add_row(self, row, label, widget):
        ttk.Label(self, text=label).grid(row=row, column=0, sticky="w", padx=(0, 12), pady=8)
        widget.grid(row=row, column=1, sticky="w", pady=8)

    def save(self):
        values = {
            "theme": self.theme_var.get(),
            "font_size": self.font_var.get(),
            "break_enabled": "1" if self.break_var.get() else "0",
            "break_minutes": self.minutes_var.get(),
            "break_seconds": self.seconds_var.get(),
            "focus_topmost": "1" if self.topmost_var.get() else "0",
        }
        for key, value in values.items():
            self.app.store.set_setting(key, value)
        self.app.apply_theme()
        self.app.schedule_break()
        messagebox.showinfo(APP_TITLE, "护眼设置已应用。")


class ToolsPage(ttk.Frame):
    def __init__(self, app):
        super().__init__(app.notebook, padding=12)
        self.app = app
        self.build()

    def build(self):
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)
        self.tool_buttons = []
        self.tool_pages = []
        self.menu = tk.Frame(self, width=180, bd=0, highlightthickness=0)
        self.menu.grid(row=0, column=0, sticky="ns", padx=(0, 12))
        self.menu.grid_propagate(False)
        self.content = ttk.Frame(self)
        self.content.grid(row=0, column=1, sticky="nsew")
        self.content.columnconfigure(0, weight=1)
        self.content.rowconfigure(0, weight=1)

        self.tools = [
            ("系统计算器", "#2563eb", self.calculator_tab),
            ("时间戳", "#7c3aed", self.timestamp_tab),
            ("HTTP请求", "#0891b2", self.http_tab),
        ]
        for index, (title, color, factory) in enumerate(self.tools):
            button = tk.Button(
                self.menu,
                text=title,
                anchor="w",
                relief="flat",
                bd=0,
                padx=16,
                pady=12,
                command=lambda idx=index: self.select_tool(idx),
            )
            button.pack(fill="x", pady=5)
            self.tool_buttons.append((button, color))
            page = factory(self.content)
            page.grid(row=0, column=0, sticky="nsew")
            self.tool_pages.append(page)
        self.select_tool(0)

    def calculator_tab(self, parent):
        frame = ttk.Frame(parent, padding=12)
        ttk.Label(frame, text="系统计算器", style="Section.TLabel").grid(row=0, column=0, sticky="w", pady=(0, 12))
        ttk.Button(frame, text="打开 Windows 计算器", command=self.open_system_calculator).grid(row=1, column=0, sticky="w")
        return frame

    def timestamp_tab(self, parent):
        frame = ttk.Frame(parent, padding=12)
        frame.columnconfigure(1, weight=1)
        self.ts_datetime_var = tk.StringVar(value=datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        self.ts_var = tk.StringVar(value=str(int(time.time())))

        ttk.Label(frame, text="指定时间", style="Section.TLabel").grid(row=0, column=0, columnspan=3, sticky="w")
        ttk.Label(frame, text="日期时间").grid(row=1, column=0, sticky="w", pady=8)
        ttk.Entry(frame, textvariable=self.ts_datetime_var).grid(row=1, column=1, sticky="ew", padx=8)
        ttk.Button(frame, text="生成时间戳", command=self.generate_timestamp).grid(row=1, column=2)
        ttk.Button(frame, text="使用当前时间", command=self.use_current_datetime).grid(row=2, column=1, sticky="w", padx=8)

        ttk.Label(frame, text="解析时间戳", style="Section.TLabel").grid(row=3, column=0, columnspan=3, sticky="w", pady=(22, 0))
        ttk.Label(frame, text="时间戳").grid(row=4, column=0, sticky="w", pady=8)
        ttk.Entry(frame, textvariable=self.ts_var).grid(row=4, column=1, sticky="ew", padx=8)
        ttk.Button(frame, text="解析", command=self.parse_timestamp).grid(row=4, column=2)

        self.ts_result = ttk.Label(frame, text="", style="Section.TLabel")
        self.ts_result.grid(row=5, column=0, columnspan=3, sticky="w", pady=16)
        return frame

    def http_tab(self, parent):
        frame = ttk.Frame(parent, padding=12)
        frame.columnconfigure(1, weight=1)
        self.url_var = tk.StringVar(value="https://example.com")
        ttk.Entry(frame, textvariable=self.url_var).grid(row=0, column=1, sticky="ew", padx=8)
        ttk.Button(frame, text="请求", command=self.http_request).grid(row=0, column=2)
        self.http_result = tk.Text(frame, height=16, wrap="word")
        self.http_result.grid(row=1, column=0, columnspan=3, sticky="nsew", pady=8)
        self.app.register_text(self.http_result)
        frame.rowconfigure(1, weight=1)
        return frame

    def open_system_calculator(self):
        try:
            subprocess.Popen(["calc.exe"])
        except OSError as exc:
            messagebox.showerror(APP_TITLE, f"无法打开系统计算器：{exc}")

    def select_tool(self, index):
        theme = THEMES.get(self.app.store.setting("theme", "清爽"), THEMES["清爽"])
        size = int(self.app.store.setting("font_size", "18"))
        for button_index, (button, color) in enumerate(self.tool_buttons):
            if button_index == index:
                button.configure(
                    bg=color,
                    fg="#ffffff",
                    activebackground=color,
                    activeforeground="#ffffff",
                    font=(self.app.font_family, size, "bold"),
                )
            else:
                button.configure(
                    bg=theme["panel"],
                    fg=color,
                    activebackground=theme["select"],
                    activeforeground=color,
                    font=(self.app.font_family, size, "bold"),
                )
        self.tool_pages[index].tkraise()

    def use_current_datetime(self):
        now = datetime.now()
        self.ts_datetime_var.set(now.strftime("%Y-%m-%d %H:%M:%S"))
        self.ts_var.set(str(int(now.timestamp())))
        self.ts_result.configure(text="已填入当前时间。")

    def generate_timestamp(self):
        text = self.ts_datetime_var.get().strip()
        formats = ["%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"]
        for fmt in formats:
            try:
                value = datetime.strptime(text, fmt)
                stamp = int(value.timestamp())
                self.ts_var.set(str(stamp))
                self.ts_result.configure(text=f"{text} -> {stamp}")
                return
            except ValueError:
                pass
        self.ts_result.configure(text="请输入有效时间，例如 2026-06-25 15:30:00。")

    def parse_timestamp(self):
        try:
            stamp = int(float(self.ts_var.get()))
            parsed = datetime.fromtimestamp(stamp).strftime("%Y-%m-%d %H:%M:%S")
            self.ts_datetime_var.set(parsed)
            self.ts_result.configure(text=f"{stamp} -> {parsed}")
        except ValueError:
            self.ts_result.configure(text="请输入有效时间戳。")

    def http_request(self):
        self.http_result.delete("1.0", "end")
        try:
            with urllib.request.urlopen(self.url_var.get().strip(), timeout=10) as resp:
                body = resp.read(5000).decode("utf-8", errors="replace")
                self.http_result.insert("1.0", f"状态：{resp.status}\n\n{body}")
        except (urllib.error.URLError, ValueError) as exc:
            self.http_result.insert("1.0", f"请求失败：{exc}")


def safe_eval(expr):
    allowed_names = {key: getattr(math, key) for key in dir(math) if not key.startswith("_")}
    allowed_names.update({"abs": abs, "round": round, "min": min, "max": max, "pow": pow})
    allowed_nodes = (
        ast.Expression,
        ast.BinOp,
        ast.UnaryOp,
        ast.Num,
        ast.Constant,
        ast.Name,
        ast.Load,
        ast.Call,
        ast.Add,
        ast.Sub,
        ast.Mult,
        ast.Div,
        ast.FloorDiv,
        ast.Mod,
        ast.Pow,
        ast.USub,
        ast.UAdd,
    )
    try:
        tree = ast.parse(expr, mode="eval")
    except SyntaxError as exc:
        raise ValueError("表达式无效。") from exc
    for node in ast.walk(tree):
        if not isinstance(node, allowed_nodes):
            raise ValueError("表达式包含不支持的内容。")
        if isinstance(node, ast.Name) and node.id not in allowed_names:
            raise ValueError(f"未知名称：{node.id}")
    return eval(compile(tree, "<calculator>", "eval"), {"__builtins__": {}}, allowed_names)

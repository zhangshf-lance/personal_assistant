import json
import tkinter as tk
import tkinter.font as tkfont
from tkinter import colorchooser, filedialog, simpledialog, ttk


class RichTextEditor(ttk.Frame):
    def __init__(self, master, app, initial="", height=14):
        super().__init__(master)
        self.app = app
        self.images = []
        self.tag_styles = {}
        self.tag_counter = 0
        self.font_var = tk.StringVar(value=app.font_family)
        self.size_var = tk.IntVar(value=int(app.store.setting("font_size", "18")))
        self.color_var = tk.StringVar(value="#20242a")
        self.wrap_var = tk.BooleanVar(value=True)

        self.build_menu_bar()
        self.text = tk.Text(self, height=height, wrap="word", undo=True, spacing1=3, spacing2=2, spacing3=6)
        self.text.pack(fill="both", expand=True)
        self.text.configure(tabs=("1c", "2c", "3c", "4c", "5c", "6c"))
        self.status = ttk.Label(self, text="Ln 1, Col 1", style="Muted.TLabel")
        self.status.pack(fill="x", pady=(6, 0))
        self.text.bind("<KeyRelease>", self.update_status)
        self.text.bind("<ButtonRelease>", self.update_status)
        app.register_text(self.text)
        self.load(initial)
        self.text.focus_set()

    def build_menu_bar(self):
        menu = ttk.Frame(self, style="Toolbar.TFrame", padding=(0, 0, 0, 6))
        menu.pack(fill="x")
        self.add_menu(
            menu,
            "编辑",
            [
                ("字体...", self.choose_font_dialog),
                ("应用字体/字号", self.apply_font),
                ("字号 +", lambda: self.change_size(1)),
                ("字号 -", lambda: self.change_size(-1)),
                ("粗体", lambda: self.apply_style(weight="bold")),
                ("斜体", lambda: self.apply_style(slant="italic")),
                ("下划线", lambda: self.apply_style(underline=1)),
                ("文字颜色", self.choose_color),
                ("撤销", lambda: self.text.event_generate("<<Undo>>")),
                ("重做", lambda: self.text.event_generate("<<Redo>>")),
                ("剪切", lambda: self.text.event_generate("<<Cut>>")),
                ("复制", lambda: self.text.event_generate("<<Copy>>")),
                ("粘贴", lambda: self.text.event_generate("<<Paste>>")),
                ("全选", self.select_all),
                ("清除", lambda: self.text.delete("1.0", "end")),
            ],
        )
        self.add_menu(
            menu,
            "格式",
            [
                ("左对齐", lambda: self.apply_paragraph(justify="left")),
                ("居中", lambda: self.apply_paragraph(justify="center")),
                ("右对齐", lambda: self.apply_paragraph(justify="right")),
                ("缩进", lambda: self.apply_paragraph(lmargin1=36, lmargin2=36)),
                ("取消缩进", lambda: self.apply_paragraph(lmargin1=0, lmargin2=0)),
            ],
        )
        self.add_menu(
            menu,
            "插入",
            [
                ("图片", self.insert_image),
                ("表格", self.insert_table),
                ("项目符号", self.insert_bullets),
                ("编号", self.insert_numbers),
            ],
        )
        self.add_menu(
            menu,
            "查看",
            [
                ("切换自动换行", self.toggle_wrap),
            ],
        )

    def add_menu(self, parent, title, items):
        button = ttk.Menubutton(parent, text=title)
        menu = tk.Menu(button, tearoff=False)
        for label, command in items:
            menu.add_command(label=label, command=command)
        button.configure(menu=menu)
        button.pack(side="left", padx=(0, 4))

    def choose_font_dialog(self):
        dialog = tk.Toplevel(self.top_window())
        dialog.title("字体")
        dialog.geometry("520x180")
        dialog.transient(self.top_window())
        dialog.attributes("-topmost", True)
        dialog.grab_set()
        fonts = sorted(tkfont.families(self.app.root), key=str.lower)
        if self.app.font_family not in fonts:
            fonts.insert(0, self.app.font_family)
        body = ttk.Frame(dialog, padding=16)
        body.pack(fill="both", expand=True)
        body.columnconfigure(1, weight=1)
        ttk.Label(body, text="字体").grid(row=0, column=0, sticky="w", padx=(0, 10), pady=8)
        ttk.Combobox(body, textvariable=self.font_var, values=fonts, width=34).grid(row=0, column=1, sticky="ew", pady=8)
        ttk.Label(body, text="字号").grid(row=1, column=0, sticky="w", padx=(0, 10), pady=8)
        ttk.Spinbox(body, from_=8, to=72, textvariable=self.size_var, width=8).grid(row=1, column=1, sticky="w", pady=8)
        actions = ttk.Frame(body)
        actions.grid(row=2, column=0, columnspan=2, sticky="e", pady=(12, 0))
        ttk.Button(actions, text="取消", command=dialog.destroy).pack(side="right", padx=(8, 0))
        ttk.Button(actions, text="应用", command=lambda: (self.apply_font(), dialog.destroy())).pack(side="right")
        self.app.apply_theme()
        dialog.lift()
        dialog.focus_force()

    def top_window(self):
        top = self.winfo_toplevel()
        try:
            top.attributes("-topmost", True)
            top.lift()
        except tk.TclError:
            pass
        return top

    def save_dialog(self):
        top = self.top_window()
        if hasattr(top, "save"):
            top.save()

    def select_all(self):
        self.text.tag_add("sel", "1.0", "end-1c")
        self.text.mark_set("insert", "1.0")
        self.text.see("insert")
        return "break"

    def toggle_wrap(self):
        self.wrap_var.set(not self.wrap_var.get())
        self.text.configure(wrap="word" if self.wrap_var.get() else "none")

    def update_status(self, _event=None):
        line, col = self.text.index("insert").split(".")
        self.status.configure(text=f"Ln {line}, Col {int(col) + 1}")

    def selected_range(self):
        try:
            return self.text.index("sel.first"), self.text.index("sel.last")
        except tk.TclError:
            return self.text.index("insert linestart"), self.text.index("insert lineend")

    def selected_lines(self):
        start, end = self.selected_range()
        start_line = int(start.split(".")[0])
        end_line = int(end.split(".")[0])
        return start_line, end_line

    def create_tag(self, **options):
        self.tag_counter += 1
        tag = f"rt_{self.tag_counter}"
        self.text.tag_configure(tag, **options)
        self.tag_styles[tag] = options
        return tag

    def apply_font(self):
        start, end = self.selected_range()
        tag = self.create_tag(font=(self.font_var.get(), int(self.size_var.get())))
        self.text.tag_add(tag, start, end)

    def apply_style(self, **style):
        start, end = self.selected_range()
        tag = self.create_tag(font=(self.font_var.get(), int(self.size_var.get()), *self.font_traits(style)))
        self.text.tag_add(tag, start, end)

    def font_traits(self, style):
        traits = []
        if style.get("weight"):
            traits.append(style["weight"])
        if style.get("slant"):
            traits.append(style["slant"])
        if style.get("underline"):
            traits.append("underline")
        return traits

    def change_size(self, delta):
        self.size_var.set(max(8, min(72, int(self.size_var.get()) + delta)))
        self.apply_font()

    def choose_color(self):
        color = colorchooser.askcolor(parent=self.top_window(), color=self.color_var.get(), title="选择文字颜色")[1]
        if not color:
            return
        self.color_var.set(color)
        start, end = self.selected_range()
        tag = self.create_tag(foreground=color)
        self.text.tag_add(tag, start, end)

    def apply_paragraph(self, **options):
        start_line, end_line = self.selected_lines()
        tag = self.create_tag(**options)
        self.text.tag_add(tag, f"{start_line}.0", f"{end_line}.end")

    def insert_bullets(self):
        start_line, end_line = self.selected_lines()
        for line in range(start_line, end_line + 1):
            if self.text.get(f"{line}.0", f"{line}.end").strip():
                self.text.insert(f"{line}.0", "• ")

    def insert_numbers(self):
        start_line, end_line = self.selected_lines()
        number = 1
        for line in range(start_line, end_line + 1):
            if self.text.get(f"{line}.0", f"{line}.end").strip():
                self.text.insert(f"{line}.0", f"{number}. ")
                number += 1

    def insert_table(self):
        rows = simpledialog.askinteger("插入表格", "行数", minvalue=1, maxvalue=30, parent=self.top_window())
        if not rows:
            return
        cols = simpledialog.askinteger("插入表格", "列数", minvalue=1, maxvalue=10, parent=self.top_window())
        if not cols:
            return
        widths = [10] * cols
        border = "+" + "+".join("-" * width for width in widths) + "+\n"
        lines = [border]
        for _ in range(rows):
            lines.append("|" + "|".join(" " * width for width in widths) + "|\n")
            lines.append(border)
        start = self.text.index("insert")
        self.text.insert("insert", "".join(lines))
        end = self.text.index("insert")
        tag = self.create_tag(font=("Consolas", int(self.size_var.get())))
        self.text.tag_add(tag, start, end)

    def insert_image(self):
        path = filedialog.askopenfilename(
            parent=self.top_window(),
            title="插入图片",
            filetypes=[("图片", "*.png *.gif *.ppm *.pgm"), ("所有文件", "*.*")],
        )
        if path:
            self._insert_image_path(path)

    def _insert_image_path(self, path):
        try:
            image = tk.PhotoImage(file=path)
        except tk.TclError:
            self.text.insert("insert", f"\n[图片无法预览: {path}]\n")
            return
        self.images.append(image)
        self.text.image_create("insert", image=image)
        self.text.insert("insert", f"\n[[image:{path}]]\n")

    def load(self, value):
        self.text.delete("1.0", "end")
        if not value:
            return
        try:
            doc = json.loads(value)
        except (TypeError, json.JSONDecodeError):
            self.text.insert("1.0", value)
            return
        if not isinstance(doc, dict) or doc.get("type") != "rich_text":
            self.text.insert("1.0", value)
            return
        if "text" in doc:
            self.text.insert("1.0", doc.get("text", ""))
            self.load_tags(doc.get("tags", []))
            self.load_images_from_markers()
            return
        for block in doc.get("blocks", []):
            if block.get("type") == "image":
                self._insert_image_path(block.get("path", ""))
            else:
                self.text.insert("end", block.get("text", ""))

    def load_tags(self, tags):
        for item in tags:
            options = item.get("options", {})
            tag = self.create_tag(**options)
            for start, end in item.get("ranges", []):
                try:
                    self.text.tag_add(tag, start, end)
                except tk.TclError:
                    pass

    def load_images_from_markers(self):
        content = self.text.get("1.0", "end-1c")
        if "[[image:" not in content:
            return
        self.text.delete("1.0", "end")
        for line in content.splitlines(True):
            stripped = line.strip()
            if stripped.startswith("[[image:") and stripped.endswith("]]"):
                self._insert_image_path(stripped[8:-2])
            else:
                self.text.insert("end", line)

    def dump(self):
        tags = []
        for tag, options in self.tag_styles.items():
            ranges = self.text.tag_ranges(tag)
            if not ranges:
                continue
            pairs = []
            for index in range(0, len(ranges), 2):
                pairs.append((str(ranges[index]), str(ranges[index + 1])))
            tags.append({"options": options, "ranges": pairs})
        return json.dumps(
            {"type": "rich_text", "version": 2, "text": self.text.get("1.0", "end-1c"), "tags": tags},
            ensure_ascii=False,
        )

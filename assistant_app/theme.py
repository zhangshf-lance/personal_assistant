import tkinter.font as tkfont


THEMES = {
    "清爽": {
        "bg": "#eef2f7",
        "panel": "#ffffff",
        "fg": "#20242a",
        "muted": "#5e6672",
        "field": "#ffffff",
        "accent": "#2166c2",
        "accent_fg": "#ffffff",
        "selected_bg": "#174a8b",
        "selected_fg": "#ffffff",
        "select": "#dceafe",
        "text_bg": "#ffffff",
        "text_fg": "#20242a",
    },
    "夜间": {
        "bg": "#17191d",
        "panel": "#22262c",
        "fg": "#edf0f2",
        "muted": "#aab2bd",
        "field": "#2b3037",
        "accent": "#7db4ff",
        "accent_fg": "#111820",
        "selected_bg": "#4d89d8",
        "selected_fg": "#ffffff",
        "select": "#303947",
        "text_bg": "#1e2228",
        "text_fg": "#edf0f2",
    },
    "阅读": {
        "bg": "#f4f0e6",
        "panel": "#fffaf0",
        "fg": "#25231e",
        "muted": "#6b6255",
        "field": "#fffaf0",
        "accent": "#2f6f5e",
        "accent_fg": "#ffffff",
        "selected_bg": "#24594b",
        "selected_fg": "#ffffff",
        "select": "#e6f1dc",
        "text_bg": "#fffaf0",
        "text_fg": "#25231e",
    },
    "护眼": {
        "bg": "#eef6ee",
        "panel": "#fbfffb",
        "fg": "#1e2b24",
        "muted": "#57675c",
        "field": "#fbfffb",
        "accent": "#2d7a53",
        "accent_fg": "#ffffff",
        "selected_bg": "#246342",
        "selected_fg": "#ffffff",
        "select": "#dceee0",
        "text_bg": "#fbfffb",
        "text_fg": "#1e2b24",
    },
}


def resolve_font(root, candidates):
    families = set(tkfont.families(root))
    for name in candidates:
        if name in families:
            return name
    return candidates[-1]


def apply_style(root, style, theme, font_family, font_size, text_widgets):
    base_font = (font_family, font_size)
    title_font = (font_family, font_size + 2, "bold")
    hero_font = (font_family, font_size + 8, "bold")
    metric_font = (font_family, font_size + 10, "bold")
    tab_font = (font_family, font_size + 1)

    root.configure(bg=theme["bg"])
    root.option_add("*Font", f"{{{font_family}}} {font_size}")
    root.option_add("*TCombobox*Listbox.font", f"{{{font_family}}} {font_size}")

    for font_name in (
        "TkDefaultFont",
        "TkTextFont",
        "TkFixedFont",
        "TkMenuFont",
        "TkHeadingFont",
        "TkCaptionFont",
        "TkSmallCaptionFont",
        "TkIconFont",
        "TkTooltipFont",
    ):
        try:
            named_font = tkfont.nametofont(font_name)
            named_font.configure(family=font_family, size=font_size)
        except Exception:
            pass
    try:
        tkfont.nametofont("TkHeadingFont").configure(family=font_family, size=font_size + 2, weight="bold")
    except Exception:
        pass

    for name in ("TFrame", "TNotebook", "TLabelframe"):
        style.configure(name, background=theme["bg"], foreground=theme["fg"])
    style.configure("Content.TNotebook", background=theme["bg"], borderwidth=0)
    style.configure("TLabel", background=theme["bg"], foreground=theme["fg"], font=base_font)
    style.configure("Surface.TFrame", background=theme["bg"])
    style.configure("Toolbar.TFrame", background=theme["bg"])
    style.configure("Card.TFrame", background=theme["panel"], relief="solid", borderwidth=1)
    style.configure("Hero.TLabel", background=theme["bg"], foreground=theme["fg"], font=hero_font)
    style.configure("PageTitle.TLabel", background=theme["bg"], foreground=theme["fg"], font=title_font)
    style.configure("Section.TLabel", background=theme["bg"], foreground=theme["fg"], font=title_font)
    style.configure("Metric.TLabel", background=theme["panel"], foreground=theme["accent"], font=metric_font)
    style.configure("Muted.TLabel", background=theme["bg"], foreground=theme["muted"], font=base_font)
    style.configure("CardMuted.TLabel", background=theme["panel"], foreground=theme["muted"], font=base_font)
    style.configure("TButton", padding=(14, 7), font=base_font)
    style.configure("TCheckbutton", background=theme["bg"], foreground=theme["fg"], font=base_font)
    style.configure("TEntry", fieldbackground=theme["field"], foreground=theme["fg"], font=base_font, padding=(8, 6))
    style.configure("TCombobox", fieldbackground=theme["field"], foreground=theme["fg"], font=base_font, padding=(8, 6))
    style.configure("TSpinbox", fieldbackground=theme["field"], foreground=theme["fg"], font=base_font, padding=(8, 6))
    style.configure("TNotebook.Tab", background=theme["bg"], foreground=theme["fg"], font=tab_font, padding=(18, 14))
    style.map(
        "TNotebook.Tab",
        background=[("selected", theme["selected_bg"]), ("active", theme["select"])],
        foreground=[("selected", theme["selected_fg"]), ("active", theme["fg"])],
    )
    style.configure(
        "Treeview",
        background=theme["panel"],
        fieldbackground=theme["panel"],
        foreground=theme["fg"],
        font=base_font,
        rowheight=max(34, font_size * 3),
        borderwidth=0,
    )
    style.configure("Treeview.Heading", background=theme["panel"], foreground=theme["fg"], font=title_font)
    style.map("Treeview", background=[("selected", theme["selected_bg"])], foreground=[("selected", theme["selected_fg"])])

    for widget in list(text_widgets):
        try:
            widget.configure(
                background=theme["text_bg"],
                foreground=theme["text_fg"],
                insertbackground=theme["fg"],
                font=base_font,
            )
        except Exception:
            text_widgets.remove(widget)

from pathlib import Path


APP_TITLE = "个人助手"
BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "assistant.db"
DATE_FMT = "%Y-%m-%d"

FONT_CANDIDATES = [
    "思源宋体 CN Heavy",
    "Source Han Serif CN Heavy",
    "Source Han Serif SC Heavy",
    "Noto Serif CJK SC Black",
    "Microsoft YaHei UI",
]

PRIORITIES = ["高", "中", "低"]
STATUSES = ["待办", "进行中", "已完成"]
REPEAT_RULES = ["不重复", "每日", "每周", "每月", "自定义"]
NOTE_FORMATS = ["富文本", "Markdown", "纯文本"]

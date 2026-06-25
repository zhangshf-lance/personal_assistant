import ctypes
from ctypes import wintypes


WM_DESTROY = 0x0002
WM_COMMAND = 0x0111
WM_USER = 0x0400
WM_TRAY = WM_USER + 20
WM_LBUTTONUP = 0x0202
WM_LBUTTONDBLCLK = 0x0203
WM_RBUTTONUP = 0x0205

NIM_ADD = 0x00000000
NIM_MODIFY = 0x00000001
NIM_DELETE = 0x00000002
NIF_MESSAGE = 0x00000001
NIF_ICON = 0x00000002
NIF_TIP = 0x00000004
NIF_INFO = 0x00000010
NIIF_INFO = 0x00000001

IDI_APPLICATION = 32512
MF_STRING = 0x00000000
TPM_RIGHTBUTTON = 0x0002
PM_REMOVE = 0x0001

RESTORE_ID = 1001
EXIT_ID = 1002


class NOTIFYICONDATA(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("hWnd", wintypes.HWND),
        ("uID", wintypes.UINT),
        ("uFlags", wintypes.UINT),
        ("uCallbackMessage", wintypes.UINT),
        ("hIcon", wintypes.HICON),
        ("szTip", wintypes.WCHAR * 128),
        ("dwState", wintypes.DWORD),
        ("dwStateMask", wintypes.DWORD),
        ("szInfo", wintypes.WCHAR * 256),
        ("uTimeoutOrVersion", wintypes.UINT),
        ("szInfoTitle", wintypes.WCHAR * 64),
        ("dwInfoFlags", wintypes.DWORD),
        ("guidItem", ctypes.c_byte * 16),
        ("hBalloonIcon", wintypes.HICON),
    ]


LRESULT = ctypes.c_ssize_t
WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)


class WNDCLASS(ctypes.Structure):
    _fields_ = [
        ("style", wintypes.UINT),
        ("lpfnWndProc", WNDPROC),
        ("cbClsExtra", ctypes.c_int),
        ("cbWndExtra", ctypes.c_int),
        ("hInstance", wintypes.HINSTANCE),
        ("hIcon", wintypes.HICON),
        ("hCursor", wintypes.HCURSOR),
        ("hbrBackground", wintypes.HBRUSH),
        ("lpszMenuName", wintypes.LPCWSTR),
        ("lpszClassName", wintypes.LPCWSTR),
    ]


class POINT(ctypes.Structure):
    _fields_ = [("x", wintypes.LONG), ("y", wintypes.LONG)]


class MSG(ctypes.Structure):
    _fields_ = [
        ("hwnd", wintypes.HWND),
        ("message", wintypes.UINT),
        ("wParam", wintypes.WPARAM),
        ("lParam", wintypes.LPARAM),
        ("time", wintypes.DWORD),
        ("pt", POINT),
    ]


user32 = ctypes.windll.user32
shell32 = ctypes.windll.shell32
kernel32 = ctypes.windll.kernel32
user32.DefWindowProcW.restype = LRESULT
user32.DefWindowProcW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user32.PeekMessageW.argtypes = [ctypes.POINTER(MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT, wintypes.UINT]
user32.PeekMessageW.restype = wintypes.BOOL


class TrayIcon:
    def __init__(self, title, on_restore, on_exit):
        self.title = title
        self.on_restore = on_restore
        self.on_exit = on_exit
        self.visible = False
        self.class_name = "PersonalAssistantTrayWindow"
        self._wndproc = WNDPROC(self._window_proc)
        self.hinst = kernel32.GetModuleHandleW(None)
        self.hwnd = None
        self.icon = user32.LoadIconW(None, IDI_APPLICATION)
        self._create_window()

    def _create_window(self):
        wc = WNDCLASS()
        wc.lpfnWndProc = self._wndproc
        wc.hInstance = self.hinst
        wc.lpszClassName = self.class_name
        try:
            user32.RegisterClassW(ctypes.byref(wc))
        except OSError:
            pass
        self.hwnd = user32.CreateWindowExW(
            0,
            self.class_name,
            self.title,
            0,
            0,
            0,
            0,
            0,
            None,
            None,
            self.hinst,
            None,
        )

    def _notify_data(self, flags=NIF_MESSAGE | NIF_ICON | NIF_TIP):
        data = NOTIFYICONDATA()
        data.cbSize = ctypes.sizeof(NOTIFYICONDATA)
        data.hWnd = self.hwnd
        data.uID = 1
        data.uFlags = flags
        data.uCallbackMessage = WM_TRAY
        data.hIcon = self.icon
        data.szTip = self.title
        return data

    def show(self):
        if self.visible:
            return
        data = self._notify_data()
        shell32.Shell_NotifyIconW(NIM_ADD, ctypes.byref(data))
        self.visible = True

    def hide(self):
        if not self.visible:
            return
        data = self._notify_data()
        shell32.Shell_NotifyIconW(NIM_DELETE, ctypes.byref(data))
        self.visible = False

    def notify(self, message):
        if not self.visible:
            self.show()
        data = self._notify_data(NIF_MESSAGE | NIF_ICON | NIF_TIP | NIF_INFO)
        data.szInfoTitle = self.title
        data.szInfo = message
        data.dwInfoFlags = NIIF_INFO
        shell32.Shell_NotifyIconW(NIM_MODIFY, ctypes.byref(data))

    def _show_menu(self):
        menu = user32.CreatePopupMenu()
        user32.AppendMenuW(menu, MF_STRING, RESTORE_ID, "Restore")
        user32.AppendMenuW(menu, MF_STRING, EXIT_ID, "Exit")
        point = POINT()
        user32.GetCursorPos(ctypes.byref(point))
        user32.SetForegroundWindow(self.hwnd)
        user32.TrackPopupMenu(menu, TPM_RIGHTBUTTON, point.x, point.y, 0, self.hwnd, None)
        user32.DestroyMenu(menu)

    def pump_messages(self):
        msg = MSG()
        while user32.PeekMessageW(ctypes.byref(msg), None, 0, 0, PM_REMOVE):
            user32.TranslateMessage(ctypes.byref(msg))
            user32.DispatchMessageW(ctypes.byref(msg))

    def _window_proc(self, hwnd, msg, wparam, lparam):
        if msg == WM_TRAY:
            if lparam in (WM_LBUTTONUP, WM_LBUTTONDBLCLK):
                self.on_restore()
            elif lparam == WM_RBUTTONUP:
                self._show_menu()
            return 0
        if msg == WM_COMMAND:
            command = wparam & 0xFFFF
            if command == RESTORE_ID:
                self.on_restore()
            elif command == EXIT_ID:
                self.on_exit()
            return 0
        if msg == WM_DESTROY:
            self.hide()
            return 0
        return user32.DefWindowProcW(hwnd, msg, wparam, lparam)

import base64
import calendar
import copy
import csv
import hashlib
import importlib.util
import io
import ipaddress
import json
import math
import os
import re
import shutil
import socket
import sqlite3
import ssl
import struct
import subprocess
import sys
import threading
import time
import traceback
import urllib.error
import urllib.request
import zipfile
from collections import deque
from datetime import datetime, timedelta
from urllib.parse import quote

from PySide6.QtCore import (
    QAbstractTableModel,
    QDate,
    QDateTime,
    QEvent,
    QIODevice,
    QModelIndex,
    QObject,
    QRect,
    QRectF,
    QSettings,
    QSize,
    QTime,
    Qt,
    QThread,
    QTimer,
    QUrl,
    Signal,
)
from PySide6.QtGui import (
    QBrush,
    QColor,
    QDesktopServices,
    QIcon,
    QImage,
    QIntValidator,
    QPainter,
    QPalette,
    QPen,
    QPixmap,
)
from PySide6.QtWidgets import (
    QAbstractButton,
    QAbstractItemView,
    QApplication,
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QDateEdit,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QGraphicsScene,
    QGraphicsView,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMenu,
    QMessageBox,
    QProgressBar,
    QProgressDialog,
    QPushButton,
    QRadioButton,
    QScrollArea,
    QSizePolicy,
    QSlider,
    QSpinBox,
    QSplitter,
    QStackedWidget,
    QStatusBar,
    QStyle,
    QStyleOptionButton,
    QStyleOptionProgressBar,
    QStyleOptionViewItem,
    QStyledItemDelegate,
    QTableView,
    QTableWidget,
    QTextBrowser,
    QTableWidgetItem,
    QTabWidget,
    QTimeEdit,
    QToolButton,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

HERE = os.path.dirname(os.path.abspath(__file__))
_REAL_HERE = os.path.dirname(os.path.realpath(__file__))


def _private_dirs():
    """Directories private files may live in, most specific first.

    Resolve symlinks so a desktop shortcut that links to the real executable
    still finds files beside the real application, not beside the shortcut.
    """
    candidates = []
    if getattr(sys, "frozen", False):
        exe = os.path.abspath(sys.executable)
        candidates.extend((os.path.realpath(exe), exe))
        candidates.append(getattr(sys, "_MEIPASS", ""))
    candidates.extend((os.path.realpath(__file__), __file__))
    result = []
    seen = set()
    for candidate in candidates:
        if not candidate:
            continue
        path = (candidate if os.path.isdir(candidate)
                else os.path.dirname(candidate))
        path = os.path.abspath(path)
        for value in (path, os.path.realpath(path)):
            if not value or value in seen:
                continue
            seen.add(value)
            result.append(value)
    return result


PRIVATE_DIRS = _private_dirs()
APP_DIR = PRIVATE_DIRS[0] if PRIVATE_DIRS else (
    os.path.dirname(os.path.abspath(sys.executable))
    if getattr(sys, "frozen", False) else HERE)
# Private modules next to the real executable/script win; bundled locations
# remain as fallbacks for PyInstaller's one-dir layout.
for _module_dir in reversed(PRIVATE_DIRS):
    if _module_dir not in sys.path:
        sys.path.insert(0, _module_dir)


def application_file(name):
    """Locate a private file next to the real executable or script."""
    for base in PRIVATE_DIRS:
        candidate = os.path.join(base, name)
        if os.path.isfile(candidate):
            return candidate
    return ""

from i18n import (
    load_language,
    resolve_language,
    set_language,
    tr,
)



GITHUB_REPO = "dimerr/xmdms"
GITHUB_PROFILE = "https://github.com/dimerr"
BASE_VERSION = "1.0"


def _detect_build_info():
    # A source checkout always reflects its own HEAD; build_info.py is for
    # frozen builds (or source archives) where .git is not available.
    if os.path.isdir(os.path.join(HERE, ".git")):
        try:
            count = subprocess.check_output(
                ["git", "rev-list", "--count", "HEAD"],
                cwd=HERE, text=True, timeout=3).strip()
            commit = subprocess.check_output(
                ["git", "rev-parse", "--short", "HEAD"],
                cwd=HERE, text=True, timeout=3).strip()
            date = subprocess.check_output(
                ["git", "show", "-s", "--format=%cs", "HEAD"],
                cwd=HERE, text=True, timeout=3).strip()
            timestamp = subprocess.check_output(
                ["git", "show", "-s", "--format=%cI", "HEAD"],
                cwd=HERE, text=True, timeout=3).strip()
            if count.isdigit():
                return ("%s.%d" % (BASE_VERSION, int(count)), commit, date,
                        timestamp)
        except Exception:
            pass
    try:
        import build_info
        version = str(getattr(build_info, "VERSION", "") or "").strip()
        if version:
            return (
                version,
                str(getattr(build_info, "COMMIT", "") or "").strip(),
                str(getattr(build_info, "BUILD_DATE", "") or "").strip(),
                str(getattr(build_info, "COMMIT_DATE", "") or "").strip(),
            )
    except ImportError:
        pass
    return "%s.0" % BASE_VERSION, "", "", ""


APP_VERSION, BUILD_COMMIT, BUILD_DATE, BUILD_TIMESTAMP = _detect_build_info()

try:
    import psutil
except ImportError:
    psutil = None

try:
    from dvrip import DVRIPCam
except ImportError:
    DVRIPCam = None

try:
    import qrcode
except ImportError:
    qrcode = None

try:
    from Crypto.Cipher import Blowfish as _Blowfish
except ImportError:
    _Blowfish = None

try:
    import pymysql
except ImportError:
    pymysql = None

try:
    from PySide6.QtMultimedia import (
        QAudioFormat,
        QAudioSink,
        QMediaDevices,
        QMediaPlayer,
    )
    from PySide6.QtMultimediaWidgets import QGraphicsVideoItem, QVideoWidget
    QT_MULTIMEDIA = True
except Exception:
    QAudioFormat = None
    QAudioSink = None
    QMediaDevices = None
    QMediaPlayer = None
    QGraphicsVideoItem = None
    QVideoWidget = None
    QT_MULTIMEDIA = False

try:
    import av
    AV_AVAILABLE = True
except Exception:
    av = None
    AV_AVAILABLE = False

FFMPEG_BINARY = shutil.which("ffmpeg")

DISCOVERY_PORT = 34569
IPSEARCH_REQ = 1530
IPSEARCH_RSP = 1531
IP_SET_REQ = 1532
IP_SET_RSP = 1533
PROBE_INTERVAL = 1.0
SET_TIMEOUT = 3.0
MAX_PARALLEL_UPLOADS = 4
CONNECTED_BRUSH = QBrush(QColor("#43A047"))
CONNECTED_TEXT = QColor("#10240F")
STATUS_ERROR_STYLE = (
    "background-color: #C62828; color: white;"
    " border-radius: 3px; padding: 1px 4px;")
CONNECTION_GREEN_STYLE = (
    "background-color: #2E7D32; color: white;"
    " border-radius: 3px; padding: 1px 5px;")
CONNECTION_RED_STYLE = (
    "background-color: #C62828; color: white;"
    " border-radius: 3px; padding: 1px 5px;")
PROVISION_OK_BRUSH = QBrush(QColor("#A5D6A7"))
PROVISION_FAILED_BRUSH = QBrush(QColor("#EF9A9A"))
PROVISION_ACTIVE_BRUSH = QBrush(QColor("#FFF59D"))
THIN_SCROLLBAR_STYLE = (
    "QScrollBar:vertical {"
    " background: transparent;"
    " width: 6px;"
    " margin: 0;"
    "}"
    "QScrollBar::handle:vertical {"
    " background: rgba(128, 128, 128, 0.45);"
    " min-height: 24px;"
    " border-radius: 3px;"
    "}"
    "QScrollBar::handle:vertical:hover {"
    " background: rgba(128, 128, 128, 0.7);"
    "}"
    "QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {"
    " height: 0;"
    "}"
    "QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {"
    " background: transparent;"
    "}"
)
GROUP_BOX_STYLE = (
    "QGroupBox {"
    " border: 1px solid palette(mid);"
    " border-radius: 6px;"
    " margin-top: 7px;"
    " padding-top: 4px;"
    "}"
    "QGroupBox::title {"
    " subcontrol-origin: margin;"
    " subcontrol-position: top left;"
    " left: 10px;"
    " padding: 0 3px;"
    "}"
)
SET_COPY_FIELDS = (
    "HostName",
    "HttpPort",
    "MAC",
    "MaxBps",
    "MonMode",
    "SSLPort",
    "TCPMaxConn",
    "TCPPort",
    "TransferPlan",
    "UDPPort",
    "UseHSDownLoad",
)
SYSTEM_GENERAL_KEYS = {
    "tv_standard": ("VideoStandard", "VideoFormat", "TVStandard"),
    "language": ("Language",),
    "timezone": ("TimeZone", "TimeZoneOffset"),
    "date_format": ("DateFormat",),
    "separator": ("Separator", "DateSeparator"),
    "time_format": ("TimeFormat", "HourFormat"),
}
TIME_ZONE_CHOICES = (
    ("UTC-12:00", -720),
    ("UTC-11:00", -660),
    ("UTC-10:00", -600),
    ("UTC-09:00", -540),
    ("UTC-08:00", -480),
    ("UTC-07:00", -420),
    ("UTC-06:00", -360),
    ("UTC-05:00", -300),
    ("UTC-04:00", -240),
    ("UTC-03:30", -210),
    ("UTC-03:00", -180),
    ("UTC-02:00", -120),
    ("UTC-01:00", -60),
    ("UTC+00:00", 0),
    ("UTC+01:00", 60),
    ("UTC+02:00", 120),
    ("UTC+03:00", 180),
    ("UTC+03:30", 210),
    ("UTC+04:00", 240),
    ("UTC+04:30", 270),
    ("UTC+05:00", 300),
    ("UTC+05:30", 330),
    ("UTC+05:45", 345),
    ("UTC+06:00", 360),
    ("UTC+06:30", 390),
    ("UTC+07:00", 420),
    ("UTC+08:00", 480),
    ("UTC+09:00", 540),
    ("UTC+09:30", 570),
    ("UTC+10:00", 600),
    ("UTC+11:00", 660),
    ("UTC+12:00", 720),
    ("UTC+13:00", 780),
)
GUI_SET_KEYS = (
    "AlarmGlint", "AlarmStateEnable", "CarInfo", "ChanStateBitRateEnable",
    "ChanStateLckEnable", "ChanStateMtdEnable", "ChanStateRecEnable",
    "ChanStateVlsEnable", "ChanWindowGridEnable", "ChannelTitleEnable",
    "Deflick", "GPSInfo", "QRcodeEnable", "RecordStateEnable",
    "RemoteEnable", "TimeTitleEnable",
)
ENCODE_CODECS = ("H.264", "H.265")
ENCODE_RESOLUTIONS = ("4K", "6M", "5M", "4M", "3M", "1080P", "1080N", "960P",
                      "720P", "960H", "D1", "HD1", "CIF", "QCIF", "VGA", "QVGA",
                      "2.5M", "NHD", "WSVGA", "4K-N", "5M-N", "4M-N", "3M-N")
ENCODE_RATE_CONTROL = ("CBR", "VBR")
ENCODE_IFRAME_EQ_PFRAME = 10
ENCODE_RESOLUTION_ALIASES = {
    "960H": "650TVL", "650TVL": "650TVL",
    "960P": "1_3M", "1.3M": "1_3M", "1_3M": "1_3M",
    "2.5M": "2_5M", "2_5M": "2_5M",
    "3M-N": "3M_N", "3M_N": "3M_N",
    "4M-N": "4M_N", "4M_N": "4M_N",
    "5M-N": "5M_N", "5M_N": "5M_N",
    "4K-N": "4K_N", "4K_N": "4K_N",
}
SERIAL_BAUD_RATES = ("1200", "2400", "4800", "9600", "19200", "38400", "57600", "115200")
SERIAL_DATA_BITS = ("5", "6", "7", "8")
SERIAL_STOP_BITS = ("1", "2")
SERIAL_PARITY = ("None", "Odd", "Even", "Mark", "Space")
TAB_FETCH_KEYS = (
    ("Network", ("common", "dhcp", "adaptive", "dns", "smartnet", "wifi", "rtsp",
                 "online_upgrade", "upnp", "onvif_pwd", "pms", "ntp", "pubcfg",
                 "caps", "force_dhcp", "disable_xm_server", "nat", "ability",
                 "oemcfg")),
    ("System", ("system", "system_time", "common", "general",
                "system_timezone", "languages",
                "max_preview", "ability", "device_desc", "nat_info",
                "chn_status")),
    ("Display", ("video_out", "gui_set", "vga_resolution", "ability", "device_desc")),
    ("Encode", ("system", "general", "chn_status", "encode_channels",
                "encode_smart", "encode_ability", "av_encode")),
    ("Camera", ("camera_param", "camera_ex_param", "white_light")),
    ("Storage", ("storage_info",)),
    ("RS232/485/PTZ", ("uart_comm", "uart_ptz", "uart_rs485", "com_protocol",
                       "ptz_protocol", "uart_protocol")),
    ("Users", ("users", "groups", "authority_list")),
)
STORAGE_COLUMNS = ("Disk", "Type", "Status", "Capacity", "Free", "Start", "End")
STORAGE_DRIVE_TYPES = {0: "RW", 1: "RO", 2: "Event",
                       3: "Redundant", 4: "Snapshot"}
CAMERA_FIELD_PATHS = {
    "ExposureLevel": ("ExposureParam", "Level"),
    "AutoGain": ("GainParam", "AutoGain"),
    "Gain": ("GainParam", "Gain"),
}
CAMERA_EX_FIELD_PATHS = {
    "AutomaticAdjustment": (None, "AutomaticAdjustment"),
    "DayNightSwitch": ("DayNightSwitch", "SwitchMode"),
    "Style": (None, "Style"),
    "DWDR": ("BroadTrends", "AutoGain"),
    "DWDRGain": ("BroadTrends", "Gain"),
}
WHITE_LIGHT_FIELD_PATHS = {
    "MoveTrigLevel": ("MoveTrigLight", "Level"),
    "MoveTrigDuration": ("MoveTrigLight", "Duration"),
    "PeriodEnable": ("WorkPeriod", "Enable"),
    "StartHour": ("WorkPeriod", "SHour"),
    "StartMinute": ("WorkPeriod", "SMinute"),
    "EndHour": ("WorkPeriod", "EHour"),
    "EndMinute": ("WorkPeriod", "EMinute"),
}
ENCODE_RESOLUTION_BITS = (
    "D1", "HD1", "BCIF", "CIF", "QCIF", "VGA", "QVGA", "SVCD",
    "QQVGA", "ND1", "650TVL", "720P", "1_3M", "UXGA", "1080P", "WUXGA",
    "2_5M", "3M", "5M", "1080N", "4M", "6M", "8M", "12M",
    "4K", "720N", "WSVGA", "NHD", "3M_N", "4M_N", "5M_N", "4K_N",
)
ENCODE_BITRATE_TABLES = {
    "h264": {
        "D1": (512, 768, 1024, 1536, 2048, 2560),
        "HD1": (384, 512, 768, 1024, 1536, 2048),
        "BCIF": (384, 512, 768, 1024, 1536, 2048),
        "CIF": (64, 192, 384, 512, 768, 1024),
        "QCIF": (64, 128, 192, 384, 448, 512),
        "VGA": (512, 768, 896, 1280, 1536, 2048),
        "QVGA": (256, 384, 512, 640, 768, 1024),
        "SVCD": (512, 768, 896, 1280, 1536, 2048),
        "QQVGA": (64, 128, 192, 384, 448, 512),
        "ND1": (64, 128, 256, 448, 512, 768),
        "650TVL": (896, 1024, 1536, 2048, 3072, 4096),
        "720P": (1024, 1536, 2048, 2560, 3072, 4096),
        "1_3M": (1024, 1536, 2048, 3072, 4096, 5120),
        "UXGA": (1024, 2048, 3072, 4096, 6144, 8192),
        "1080P": (1024, 2048, 3072, 4096, 6144, 8192),
        "WUXGA": (1177, 2355, 3532, 4710, 7065, 10240),
        "2_5M": (1280, 2560, 3840, 5120, 7680, 10240),
        "3M": (1536, 3072, 4096, 6144, 8192, 10240),
        "5M": (2048, 3072, 4096, 6144, 8192, 10240),
        "1080N": (1024, 1536, 2048, 2560, 3072, 4096),
        "4M": (1536, 3072, 4096, 6144, 8192, 10240),
        "6M": (1536, 3072, 4096, 6144, 8192, 10240),
        "8M": (1536, 3072, 4096, 6144, 8192, 10240),
        "12M": (1536, 3072, 4096, 6144, 8192, 10240),
        "4K": (2048, 4096, 6144, 8192, 11264, 13312),
        "720N": (512, 768, 1024, 1536, 2048, 2560),
        "WSVGA": (1024, 1536, 2048, 2560, 3072, 4096),
        "NHD": (512, 768, 896, 1280, 1536, 2048),
        "3M_N": (1024, 1536, 2048, 3072, 4096, 5120),
        "4M_N": (1024, 2048, 3072, 4096, 6144, 8192),
        "5M_N": (1280, 2560, 3840, 5120, 7680, 10240),
        "4K_N": (1536, 3072, 4096, 6144, 8192, 10240),
    },
    "h265": {
        "D1": (332, 499, 665, 998, 1331, 1664),
        "HD1": (249, 332, 499, 665, 998, 1331),
        "BCIF": (249, 332, 499, 665, 998, 1331),
        "CIF": (41, 124, 249, 332, 499, 665),
        "QCIF": (41, 83, 124, 249, 291, 332),
        "VGA": (332, 499, 582, 832, 998, 1331),
        "QVGA": (166, 249, 332, 416, 499, 665),
        "SVCD": (332, 499, 582, 832, 998, 1331),
        "QQVGA": (41, 83, 124, 249, 291, 332),
        "ND1": (41, 83, 166, 291, 332, 499),
        "650TVL": (582, 665, 998, 1331, 1996, 2662),
        "720P": (665, 998, 1331, 1664, 1996, 2662),
        "1_3M": (665, 998, 1331, 1996, 2662, 3328),
        "UXGA": (665, 1331, 1996, 2662, 3993, 5324),
        "1080P": (665, 1331, 1996, 2662, 3993, 5324),
        "WUXGA": (765, 1530, 2295, 3061, 4592, 6656),
        "2_5M": (832, 1664, 2496, 3328, 4992, 6656),
        "3M": (998, 1996, 2662, 3993, 5324, 6656),
        "5M": (1331, 1996, 2662, 3993, 5324, 6656),
        "1080N": (665, 998, 1331, 1664, 1996, 2662),
        "4M": (998, 1996, 2662, 3993, 5324, 6656),
        "6M": (998, 1996, 2662, 3993, 5324, 6656),
        "8M": (998, 1996, 2662, 3993, 5324, 6656),
        "12M": (998, 1996, 2662, 3993, 5324, 6656),
        "4K": (1331, 2662, 3993, 5324, 7321, 8652),
        "720N": (332, 499, 665, 998, 1331, 1664),
        "WSVGA": (582, 665, 998, 1331, 1996, 2662),
        "NHD": (332, 499, 582, 832, 998, 1327),
        "3M_N": (665, 998, 1331, 1996, 2662, 3328),
        "4M_N": (665, 1331, 1996, 2662, 3993, 5324),
        "5M_N": (832, 1664, 2496, 3328, 4992, 6656),
        "4K_N": (1331, 1996, 2665, 3993, 5324, 6656),
    },
}


def encode_vbr_bitrate(resolution, compression, quality, fps, gop, max_fps):
    table = ENCODE_BITRATE_TABLES["h265" if "265" in str(compression) else "h264"]
    name = str(resolution or "").strip().upper()
    name = ENCODE_RESOLUTION_ALIASES.get(name, name)
    values = table.get(name)
    if not values:
        return None
    try:
        index = int(quality) - 1
        fps = int(fps)
        gop = int(gop)
        max_fps = int(max_fps)
    except (TypeError, ValueError):
        return None
    index = max(0, min(len(values) - 1, index))
    if fps < 1 or gop < 1 or max_fps < 1:
        return None
    base = values[index]
    return base * (gop * fps + ENCODE_IFRAME_EQ_PFRAME - 1) // (
        gop * max_fps + ENCODE_IFRAME_EQ_PFRAME - 1)
SOFIA_ALPHABET = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
RESULT_CODES = {
    0: "OK",
    9: "Upgrade start failed",
    100: "OK",
    101: "Unknown error",
    102: "Version not supported",
    103: "Illegal request",
    105: "User is not logged in",
    106: "Username or password is incorrect",
    107: "Insufficient permission",
    108: "Timeout",
    117: "Message is malformed",
    150: "Success, device restart required",
    202: "User is not logged in",
    203: "Password is incorrect",
    204: "User is illegal",
    205: "User is locked",
    208: "Invalid input",
    502: "Illegal command",
    518: "Cloud check failed",
    528: "Cloud service is not available",
    529: "Cloud service is busy",
    530: "Cloud service returned an error",
    602: "Need to restart the application",
    603: "Need to restart the system",
    604: "Error writing file",
    605: "Feature not supported",
    606: "Verification failed",
    607: "Configuration does not exist",
    608: "Configuration parsing error",
}


def results_need_reboot(results):
    """True if any command reply in an applied-results mapping asks for a reboot."""
    if not isinstance(results, dict):
        return False
    for reply in results.values():
        if not isinstance(reply, dict):
            continue
        if reply.get("Ret") in (150, 603):
            return True
    return False


APP_ICON_SVG_B64 = (
    "PD94bWwgdmVyc2lvbj0iMS4wIiBlbmNvZGluZz0iVVRGLTgiIHN0YW5kYWxvbmU9Im5vIj8+Cjwh"
    "LS0gQ3JlYXRlZCB3aXRoIElua3NjYXBlIChodHRwOi8vd3d3Lmlua3NjYXBlLm9yZy8pIC0tPgoK"
    "PHN2ZwogICB2ZXJzaW9uPSIxLjEiCiAgIGlkPSJzdmcyIgogICB3aWR0aD0iNjAzLjg0ODQ1Igog"
    "ICBoZWlnaHQ9IjE2MiIKICAgdmlld0JveD0iMCAwIDYwMy44NDg0NSAxNjIiCiAgIHhtbG5zPSJo"
    "dHRwOi8vd3d3LnczLm9yZy8yMDAwL3N2ZyIKICAgeG1sbnM6c3ZnPSJodHRwOi8vd3d3LnczLm9y"
    "Zy8yMDAwL3N2ZyI+CiAgPGRlZnMKICAgICBpZD0iZGVmczYiIC8+CiAgPGcKICAgICBpZD0iZzgi"
    "CiAgICAgdHJhbnNmb3JtPSJ0cmFuc2xhdGUoLTU3LjkyNTMwMiwtNjMuODc3Mjg5KSI+CiAgICA8"
    "cGF0aAogICAgICAgc3R5bGU9ImZpbGw6I2M5MjkxYztmaWxsLW9wYWNpdHk6MSIKICAgICAgIGQ9"
    "Im0gNTguMTM3MTk1LDIyNS4zODA1NCBjIDAsLTAuNDQyNzEgMTQuOTIyOTQzLC0yNC43MzM3NCAy"
    "OS45MjY5MTgsLTQ4LjcxMzk2IDMuODkzODQ4LC02LjIyMzM3IDEyLjAwMDA1NywtMTkuMjc1NTEg"
    "MjIuMzI3MjE3LC0zNS45NDk5NyBsIDYuNjAyNTgsLTEwLjY2MDY4IC0yMi41NzMyODksLTI1LjMz"
    "OTMyIEMgODIuMDA1MzE2LDkwLjc3OTk3OSA2OC43MTQ4OCw3NS44ODk3ODkgNjQuODg2MzIsNzEu"
    "NjI3Mjg5IGwgLTYuOTYxMDE4LC03Ljc1IDQ3Ljg1NTk0OCwxLjdlLTQgNDcuODU1OTUsMS42ZS00"
    "IDMzLjU4ODI4LDM3Ljc0OTg0MSBjIDE4LjQ3MzU1LDIwLjc2MjQxIDQ0LjQ1MjE1LDUwLjAxMDA4"
    "IDU3LjczMDIyLDY0Ljk5NDgzIDIzLjQwMDIzLDI2LjQwNzk1IDI0LjE4NTIxLDI3LjE3NjAzIDI1"
    "LjU1MDI3LDI1IDEuOTM3MTQsLTMuMDg3OTggMTAuODYzOSwtMTguMDkyNzggMjYuNjE5OTksLTQ0"
    "Ljc0NSA0NC4wNjY3NCwtNzQuNTQxMTIxIDQwLjE4MjQ5LC02OS4wNzAwNTEgNTMuNTExMjQsLTc1"
    "LjM3MjA1MSAxMi40NDg5OSwtNS44ODYwMyAxOS4wMDA0MiwtNy4xMjkzMyAzNy41LC03LjExNjU3"
    "IDE4LjA5ODcxLDAuMDEyNSAyNC4xMjQ4MywxLjI0Mjc4IDM3Ljg0OTU3LDcuNzI3NDEgMTAuMDgw"
    "OTUsNC43NjMwMiAxMy40NzMxNyw4LjkxMjkxIDI5LjY0MDc0LDM2LjI2MTIxMSA4LjEyODYzLDEz"
    "Ljc1IDE2LjY4MTQyLDI4LjE1IDE5LjAwNjIsMzIgMi4zMjQ3OSwzLjg1IDEyLjY3MywyMS40IDIy"
    "Ljk5NjA0LDM5IDEwLjMyMzAzLDE3LjYgMjAuNTEwMjcsMzQuODM4NDkgMjIuNjM4MywzOC4zMDc3"
    "NSAyLjEyODAzLDMuNDY5MjcgMy44NjkxNSw2LjczMTc3IDMuODY5MTUsNy4yNSAwLDAuNTc2Mzcg"
    "LTE3Ljc2NTA4LDAuOTMwNyAtNDUuNzUsMC45MTI1MSBsIC00NS43NSwtMC4wMjk3IC0zLjU2OTcz"
    "LC02LjIyMDI2IGMgLTEuOTYzMzYsLTMuNDIxMTggLTEwLjIzNTQzLC0xNy40NzAzIC0xOC4zODIz"
    "OSwtMzEuMjIwMyAtMTYuNDkyNTEsLTI3LjgzNTE4IC0yMy4zNDE1OSwtMzkuNDI4MTkgLTM1LjQ0"
    "NzYxLC02MCAtNC41MzEyNywtNy43IC04LjYyMTk4LC0xNC4zOTE5NCAtOS4wOTA0NSwtMTQuODcw"
    "OTggLTAuODk0MTYsLTAuOTE0MzIgLTIuNzI2MDYsMS44Njk3MiAtMTYuMzY1MDksMjQuODcwOTgg"
    "LTQuNTY1ODYsNy43IC0xNC44NTI3NiwyNS4wMjUgLTIyLjg1OTc3LDM4LjUgLTguMDA3MDEsMTMu"
    "NDc1IC0xNy44MjcsMzAuMDEyNSAtMjEuODIyMTksMzYuNzUgbCAtNy4yNjQsMTIuMjUgaCAtNDcu"
    "ODAzNzIgLTQ3LjgwMzcyIGwgLTE2Ljc5NTY3LC0xOC44MDY4NCBjIC05LjIzNzYxLC0xMC4zNDM3"
    "NiAtMjEuOTI0NzEsLTI0LjYzMTI2IC0yOC4xOTM1NiwtMzEuNzUgLTYuMjY4ODQsLTcuMTE4NzQg"
    "LTExLjY2ODg0LC0xMy4wNTI2MyAtMTIsLTEzLjE4NjQzIC0wLjMzMTE1LC0wLjEzMzgxIC05LjQy"
    "MTI3LDE0LjA0MTE5IC0yMC4yMDAyNSwzMS41IGwgLTE5LjU5ODE0LDMxLjc0MzI3IC0yMy42NTE4"
    "NjEsMC4yNjgxIGMgLTEzLjAwODUyLDAuMTQ3NDUgLTIzLjY1MTg1NCwwLjAyODMgLTIzLjY1MTg1"
    "NCwtMC4yNjQ4NSB6IE0gNTM4LjE0NzQsMTcxLjYwNTY5IGMgLTE3Ljg2OTQsLTI5LjgyNTYyIC0z"
    "OC4wMDY5LC02My4zMjYxNyAtNDQuNzUsLTc0LjQ0NTY3MSAtNi43NDMxMSwtMTEuMTE5NSAtMTIu"
    "MjYwMiwtMjAuNjM5MDUgLTEyLjI2MDIsLTIxLjE1NDU0IDAsLTEuNTY0NjEgMTAuMTYxODQsLTYu"
    "Nzg1NzQgMTguMDU5MDYsLTkuMjc4NjkgNi42Mjc3NCwtMi4wOTIyMiA5LjM1MzQ2LC0yLjM0ODk1"
    "IDI0Ljk0MDk0LC0yLjM0OTIxIDE4Ljc0MDMxLC0zLjFlLTQgMjUuMzczNTgsMS4yMDQ4NCAzOC4y"
    "MzI4Miw2Ljk0NjI4IDEyLjEzNDkyLDUuNDE4MDMgMTMuNDQzODQsNi45NzA5NCAzMC44MTAwNSwz"
    "Ni41NTM0MzEgNS42NTAzLDkuNjI1IDEyLjE3MDg5LDIwLjY1IDE0LjQ5MDE5LDI0LjUgMi4zMTkz"
    "MSwzLjg1IDguODI5NDMsMTQuODc1IDE0LjQ2Njk0LDI0LjUgNS42Mzc1MSw5LjYyNSAxMi4xNTIz"
    "OSwyMC42NSAxNC40Nzc1MiwyNC41IDEwLjA4ODQ5LDE2LjcwNDc2IDI0LjUzMzAyLDQxLjM2Mzg5"
    "IDI1LjEwOTI0LDQyLjg2NTQ5IDAuNTc0OTIsMS40OTgyMyAtMy4xOTYyNiwxLjYzMjcxIC00NS4y"
    "Mjk3NywxLjYxMjkxIGwgLTQ1Ljg1Njk5LC0wLjAyMTYgeiBNIDIxNy4xMzcyLDExOS4yMTU3NSBj"
    "IDAsLTEuMzU2OTkgMzIuMzQ1MjIsLTU0LjUzMzcxMSAzMy40MjE5NCwtNTQuOTQ2ODgxIDAuNjE2"
    "NzQsLTAuMjM2NjcgMTEuMzQ3MDIsLTAuMzA5MDkgMjMuODQ1MDcsLTAuMTYwOTQgbCAyMi43MjM3"
    "MywwLjI2OTM2IC0xNy4xNDExNCwyNy43NSAtMTcuMTQxMTMsMjcuNzUwMDAxIGggLTIyLjg1NDI0"
    "IGMgLTEyLjU2OTgzLDAgLTIyLjg1NDIzLC0wLjI5NzY5IC0yMi44NTQyMywtMC42NjE1NCB6Igog"
    "ICAgICAgaWQ9InBhdGgxNzIiIC8+CiAgPC9nPgo8L3N2Zz4K"
)


def _dark_palette():
    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window, QColor(53, 53, 53))
    palette.setColor(QPalette.ColorRole.WindowText, Qt.GlobalColor.white)
    palette.setColor(QPalette.ColorRole.Base, QColor(35, 35, 35))
    palette.setColor(QPalette.ColorRole.AlternateBase, QColor(53, 53, 53))
    palette.setColor(QPalette.ColorRole.ToolTipBase, QColor(25, 25, 25))
    palette.setColor(QPalette.ColorRole.ToolTipText, Qt.GlobalColor.white)
    palette.setColor(QPalette.ColorRole.Text, Qt.GlobalColor.white)
    palette.setColor(QPalette.ColorRole.Button, QColor(53, 53, 53))
    palette.setColor(QPalette.ColorRole.ButtonText, Qt.GlobalColor.white)
    palette.setColor(QPalette.ColorRole.BrightText, Qt.GlobalColor.red)
    palette.setColor(QPalette.ColorRole.Link, QColor(42, 130, 218))
    palette.setColor(QPalette.ColorRole.Highlight, QColor(42, 130, 218))
    palette.setColor(QPalette.ColorRole.HighlightedText, Qt.GlobalColor.black)
    palette.setColor(QPalette.ColorRole.PlaceholderText, QColor(150, 150, 150))
    palette.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.Text,
                     QColor(120, 120, 120))
    palette.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.ButtonText,
                     QColor(120, 120, 120))
    palette.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText,
                     QColor(120, 120, 120))
    return palette


def apply_theme(app, theme):
    theme = str(theme or "auto").strip().lower()
    if theme == "auto":
        scheme = app.styleHints().colorScheme()
        theme = "dark" if scheme == Qt.ColorScheme.Dark else "light"
    app.setStyle("Fusion")
    if theme == "dark":
        app.setPalette(_dark_palette())
    else:
        app.setPalette(app.style().standardPalette())


def app_icon():
    try:
        from PySide6.QtSvg import QSvgRenderer
    except ImportError:
        return QIcon()
    data = base64.b64decode(APP_ICON_SVG_B64)
    renderer = QSvgRenderer(data)
    if not renderer.isValid():
        return QIcon()
    source = renderer.defaultSize()
    if source.isEmpty():
        source = QSize(603, 162)
    icon = QIcon()
    for size in (16, 24, 32, 48, 64, 128, 256):
        height = max(1, round(size * source.height() / source.width())+5)
        target = QRectF(0.0, (size - height) / 2.0, float(size), float(height))
        pixmap = QPixmap(size, size)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        renderer.render(painter, target)
        painter.end()
        icon.addPixmap(pixmap)
    return icon


def build_probe():
    header = bytearray(20)
    header[0] = 0xFF
    header[14:16] = IPSEARCH_REQ.to_bytes(2, "little")
    return bytes(header)


PROBE = build_probe()

CLOUD_PATCH_FILES = ("xmcloud.py",)
CLOUD_DISPATCH_METHODS = ("connect", "send", "reassemble_bin_payload", "upgrade", "keep_alive")
_cloud_patch = None


def _import_cloud_patch():
    override = str(os.environ.get("XM_CLOUD_PATCH") or "").strip()
    if override:
        override = os.path.expanduser(override)
        if not os.path.isabs(override):
            override = os.path.join(APP_DIR, override)
        path = os.path.abspath(override)
    else:
        path = application_file(CLOUD_PATCH_FILES[0])
    if not path or not os.path.isfile(path):
        raise RuntimeError(
            "xmcloud.py was not found next to the application — cloud/RPS "
            "support is not available.")
    spec = importlib.util.spec_from_file_location("xm_cloud_patch", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules.setdefault("xm_cloud_patch", module)
    spec.loader.exec_module(module)
    return module


def cloud_patch_available():
    """True when xmcloud.py sits next to the application."""
    override = str(os.environ.get("XM_CLOUD_PATCH") or "").strip()
    if override:
        override = os.path.expanduser(override)
        if not os.path.isabs(override):
            override = os.path.join(APP_DIR, override)
        return os.path.isfile(os.path.abspath(override))
    return bool(application_file(CLOUD_PATCH_FILES[0]))


def _cloud_dispatch(original, patched):
    def method(self, *args, **kwargs):
        if getattr(self, "_cloud_device", False):
            return patched(self, *args, **kwargs)
        return original(self, *args, **kwargs)
    return method


def load_cloud_patch():
    """Import the xmcloud-style monkey patch for cloud (SN) devices.

    Cameras marked with ``_cloud_device`` use the patched transport
    (RPS tunnel when the RPS environment variable is set, P2P otherwise);
    direct cameras keep the original dvrip methods.  The patch file can be
    overridden with the ``XM_CLOUD_PATCH`` environment variable.
    """
    global _cloud_patch
    if isinstance(_cloud_patch, Exception):
        raise _cloud_patch
    if _cloud_patch is not None:
        return _cloud_patch
    if DVRIPCam is None:
        raise RuntimeError("python-dvr (dvrip.py) is not available")
    uninstall_query_logger()
    originals = {
        name: getattr(DVRIPCam, name)
        for name in CLOUD_DISPATCH_METHODS
        if hasattr(DVRIPCam, name)
    }
    try:
        module = _import_cloud_patch()
    except Exception as error:
        _cloud_patch = error
        install_query_logger()
        raise
    for name, original in originals.items():
        patched = getattr(DVRIPCam, name)
        if patched is not original:
            setattr(DVRIPCam, name, _cloud_dispatch(original, patched))
    install_query_logger()
    _cloud_patch = module
    return module


def load_private_extension(window):
    """Load the optional local ``priv.py`` next to the application.

    The file is deliberately not imported statically: PyInstaller never
    collects it, so it cannot leak into a public build.  It is also
    gitignored and local-only.  ``priv.py`` must define
    ``install(window, app)`` where ``app`` is this running module.  The
    extension can add its own tabs with ``window.add_tab(...)``.
    """
    path = application_file("priv.py")
    if not path:
        return
    private_dir = os.path.dirname(path)
    if private_dir and private_dir not in sys.path:
        sys.path.insert(0, private_dir)
    try:
        spec = importlib.util.spec_from_file_location("xmdms_priv", path)
        if spec is None or spec.loader is None:
            raise ImportError("cannot load %s" % path)
        module = importlib.util.module_from_spec(spec)
        sys.modules["xmdms_priv"] = module
        spec.loader.exec_module(module)
        install = getattr(module, "install", None)
        if not callable(install):
            raise RuntimeError("priv.py does not define install(window, app)")
        install(window, sys.modules[__name__])
    except Exception as error:
        traceback.print_exc()
        try:
            window._message("Private extension error: %s" % error)
        except Exception:
            pass


class QueryLogBus(QObject):
    record = Signal(str, object)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.history = deque(maxlen=500)

    def add(self, header, payload):
        self.history.append((header, payload))
        self.record.emit(header, payload)


_query_bus = None


def query_log_bus():
    return _query_bus


def _log_payload(value):
    if isinstance(value, (bytes, bytearray)):
        if len(value) > 4000:
            return "<%d bytes>" % len(value)
        return bytes(value).decode("utf-8", "replace")
    return value


def _ipc_debug(message):
    if not os.environ.get("XM_IPC_DEBUG"):
        return
    text = "IPC %s" % message
    try:
        print(text, file=sys.stderr, flush=True)
    except Exception:
        pass
    try:
        path = os.path.join(
            os.path.expanduser("~"), "xmdms_ipc_debug.log")
        with open(path, "a", encoding="utf-8") as log:
            log.write("%s %s\n" % (
                time.strftime("%Y-%m-%d %H:%M:%S"), text))
    except OSError:
        pass


def install_query_logger():
    global _query_bus
    if _query_bus is None:
        _query_bus = QueryLogBus()
    if DVRIPCam is None:
        return
    if getattr(DVRIPCam.send, "_xm_query_wrapper", False):
        return
    underlying = DVRIPCam.send

    def send(self, *args, **kwargs):
        code = args[0] if args else kwargs.get("msg", kwargs.get("cmd_id"))
        body = args[1] if len(args) > 1 else kwargs.get("data")
        name = body.get("Name") if isinstance(body, dict) else ""
        label = (" %s" % name) if name else ""
        _query_bus.add("→ %s%s" % (code, label), _log_payload(body))
        reply = underlying(self, *args, **kwargs)
        _query_bus.add("← %s%s" % (code, label), _log_payload(reply))
        return reply

    send._xm_query_wrapper = True
    send._xm_query_underlying = underlying
    DVRIPCam.send = send


def uninstall_query_logger():
    if DVRIPCam is None:
        return
    current = DVRIPCam.send
    if getattr(current, "_xm_query_wrapper", False):
        DVRIPCam.send = current._xm_query_underlying


def parse_header(data):
    if len(data) < 20 or data[0] != 0xFF:
        return None
    return {
        "response": data[1] == 0x01,
        "session": int.from_bytes(data[4:8], "little"),
        "sequence": int.from_bytes(data[8:12], "little"),
        "total": data[12],
        "current": data[13],
        "msg_id": int.from_bytes(data[14:16], "little"),
        "length": int.from_bytes(data[16:20], "little"),
    }


def format_ipv4(value):
    if value is None:
        return ""
    text = str(value).strip()
    if not text:
        return ""
    try:
        if text.lower().startswith("0x"):
            number = int(text, 16)
        elif text.isdigit():
            number = int(text)
        else:
            return text
    except ValueError:
        return text
    number &= 0xFFFFFFFF
    return ".".join(str((number >> (8 * index)) & 0xFF) for index in range(4))


def ip_sort_key(address):
    try:
        parts = [int(part) for part in str(address).split(".")]
        if len(parts) == 4:
            return tuple(parts)
    except ValueError:
        pass
    return (999, 999, 999, 999)


def sofia_hash(password):
    digest = hashlib.md5(password.encode("utf-8")).digest()
    return "".join(SOFIA_ALPHABET[sum(pair) % 62] for pair in zip(digest[::2], digest[1::2]))


def format_ip_set(address):
    return "0x%08X" % int.from_bytes(socket.inet_aton(address), "little")


def next_ip_address(value):
    text = str(value or "").strip()
    if not text or text == "0.0.0.0":
        return ""
    try:
        number = int(ipaddress.IPv4Address(text))
    except (ipaddress.AddressValueError, ValueError):
        return ""
    if number >= 0xFFFFFFFF:
        return ""
    return str(ipaddress.IPv4Address(number + 1))


def device_host_kind(value):
    """Classify a CloudID/host entry as an IPv4 address, domain or serial."""
    text = str(value or "").strip()
    if not text:
        return ""
    try:
        ipaddress.IPv4Address(text)
        return "ip"
    except (ipaddress.AddressValueError, ValueError):
        pass
    if "." in text and " " not in text:
        return "domain"
    return "sn"


def build_port_edit(value):
    edit = QLineEdit(str(value))
    edit.setValidator(QIntValidator(1, 65535, edit))
    return edit


def port_value(edit, default):
    try:
        return int(edit.text().strip())
    except (TypeError, ValueError):
        return default


LOGIN_PASSWORD_CODES = {
    106: "wrong username or password",
    203: "wrong password",
}


CONNECTION_ERROR_HINTS = (
    "cannot connect", "login failed", "connection reset", "connection aborted",
    "connection refused", "broken pipe", "timed out", "timeout", "socket",
    "closed", "eof", "not connected", "nonetype",
)

PASSWORD_FIELD_PROPERTY = "xmdms_password_field"


def passwords_visible():
    """Whether password fields are shown as plain text (default: shown)."""
    return QSettings("xmdm3", "xmdms").value(
        "show_passwords", True, type=bool)


def configure_password_edit(edit):
    """Mark a QLineEdit as a password field and apply the current mode."""
    edit.setProperty(PASSWORD_FIELD_PROPERTY, True)
    edit.setEchoMode(
        QLineEdit.EchoMode.Normal if passwords_visible()
        else QLineEdit.EchoMode.Password)
    return edit


def apply_password_visibility(visible=None):
    """Update every known password field, including open dialogs."""
    if visible is None:
        visible = passwords_visible()
    mode = (QLineEdit.EchoMode.Normal if visible
            else QLineEdit.EchoMode.Password)
    for widget in QApplication.allWidgets():
        if (isinstance(widget, QLineEdit)
                and bool(widget.property(PASSWORD_FIELD_PROPERTY))):
            widget.setEchoMode(mode)


I18N_SOURCE_ROLE = Qt.ItemDataRole.UserRole + 120
I18N_LAST_ROLE = Qt.ItemDataRole.UserRole + 121


def _translate_property(obj, prefix, current, setter):
    if not isinstance(current, str) or not current:
        return
    source_key = prefix + "_source"
    last_key = prefix + "_last"
    source = obj.property(source_key)
    last = obj.property(last_key)
    if not isinstance(source, str) or (isinstance(last, str)
                                       and current != last):
        source = current
        obj.setProperty(source_key, source)
    translated = tr(source)
    obj.setProperty(last_key, translated)
    if current != translated:
        setter(translated)


def _translate_table_header(item):
    current = item.text()
    source = item.data(I18N_SOURCE_ROLE)
    last = item.data(I18N_LAST_ROLE)
    if not isinstance(source, str) or (isinstance(last, str)
                                       and current != last):
        source = current
        item.setData(I18N_SOURCE_ROLE, source)
    translated = tr(source)
    item.setData(I18N_LAST_ROLE, translated)
    if current != translated:
        item.setText(translated)


def _translate_tabs(tabs):
    sources = tabs.property("_i18n_tabs_sources")
    if not isinstance(sources, list) or len(sources) != tabs.count():
        sources = [tabs.tabText(index) for index in range(tabs.count())]
        tabs.setProperty("_i18n_tabs_sources", sources)
    for index, source in enumerate(sources):
        translated = tr(str(source))
        if tabs.tabText(index) != translated:
            tabs.setTabText(index, translated)


def retranslate_widgets(root):
    """Translate static widget texts, keeping English source strings."""
    if root is None:
        return
    widgets = []
    if isinstance(root, QWidget):
        widgets.append(root)
    if hasattr(root, "findChildren"):
        widgets.extend(root.findChildren(QWidget))
    for widget in widgets:
        if isinstance(widget, QLabel) and not widget.property("i18nDynamic"):
            _translate_property(
                widget, "_i18n_label", widget.text(), widget.setText)
        if isinstance(widget, QAbstractButton):
            _translate_property(
                widget, "_i18n_button", widget.text(), widget.setText)
        if isinstance(widget, QGroupBox):
            _translate_property(
                widget, "_i18n_group", widget.title(), widget.setTitle)
        if isinstance(widget, QTabWidget):
            _translate_tabs(widget)
        if isinstance(widget, QTableWidget):
            for column in range(widget.columnCount()):
                item = widget.horizontalHeaderItem(column)
                if item is not None:
                    _translate_table_header(item)
        if isinstance(widget, QLineEdit):
            _translate_property(
                widget, "_i18n_placeholder",
                widget.placeholderText(), widget.setPlaceholderText)
        if isinstance(widget, QMenu):
            for action in widget.actions():
                _translate_property(
                    action, "_i18n_action", action.text(), action.setText)
        _translate_property(
            widget, "_i18n_tooltip", widget.toolTip(), widget.setToolTip)
        if widget.isWindow():
            _translate_property(
                widget, "_i18n_window",
                widget.windowTitle(), widget.setWindowTitle)


def retranslate_windows():
    for widget in QApplication.topLevelWidgets():
        if widget.isVisible():
            retranslate_widgets(widget)


class RetranslateFilter(QObject):
    def eventFilter(self, obj, event):
        if (event.type() == QEvent.Type.Show
                and isinstance(obj, QWidget)
                and (obj.isWindow() or isinstance(obj, QMenu))):
            retranslate_widgets(obj)
        return False

AUTH_ERROR_CODES = frozenset((106, 203, 204, 205))
TIMEOUT_ERROR_CODES = frozenset((108,))
AUTH_ERROR_HINTS = (
    "wrong password", "password is incorrect", "wrong username or password",
    "user is illegal", "user is locked",
)
TIMEOUT_ERROR_HINTS = (
    "timed out", "timeout", "no response", "unreachable", "cannot connect",
    "connection refused", "connection reset", "connection aborted",
    "broken pipe", "socket", "closed", "eof", "not connected",
)


def is_connection_error(text):
    """True when an error text means the NETIP socket/connection is gone."""
    lowered = str(text or "").lower()
    return any(hint in lowered for hint in CONNECTION_ERROR_HINTS)


def login_failure_text(camera):
    """Describe a failed NETIP login, flagging password errors explicitly."""
    code = getattr(camera, "session", None)
    if not isinstance(code, int):
        return "Login failed"
    if code in LOGIN_PASSWORD_CODES:
        return "Login failed — %s (Ret=%d)" % (LOGIN_PASSWORD_CODES[code], code)
    text = None
    if DVRIPCam is not None:
        codes = getattr(DVRIPCam, "CODES", None)
        if isinstance(codes, dict):
            text = codes.get(code)
    if text:
        return "Login failed: %s (Ret=%d)" % (text, code)
    return "Login failed"


UIMAGE_MAGIC = 0x27051956
UIMAGE_HEADER_SIZE = 64
DUMP_SIZE_STEPS = (8, 16, 32, 64, 128, 256, 512, 1024, 2048, 4096)


def parse_uimage_header(data):
    """Parse a U-Boot uImage header; None when the blob is not a uImage."""
    if not data or len(data) < UIMAGE_HEADER_SIZE:
        return None
    (magic, _hcrc, timestamp, size, load, entry,
     _dcrc) = struct.unpack(">IIIIIII", bytes(data[:28]))
    if magic != UIMAGE_MAGIC:
        return None
    name = bytes(data[32:64]).split(b"\x00", 1)[0].decode(
        "ascii", "replace").strip()
    return {
        "size": int(size),
        "load": int(load),
        "entry": int(entry),
        "timestamp": int(timestamp),
        "os": int(data[28]),
        "arch": int(data[29]),
        "type": int(data[30]),
        "comp": int(data[31]),
        "name": name,
    }


def tcp_reachable(address, port, timeout=3.0):
    """Fast TCP reachability probe.

    dvrip's connect() applies its timeout only after the blocking connect()
    call, so unreachable hosts can stall for minutes; probe first.
    """
    if not address:
        return False
    try:
        with socket.create_connection(
                (address, int(port or 34567)), timeout=timeout):
            return True
    except OSError:
        return False


def table_cell_text(table, index):
    """Displayed value of a table cell (item, cell widget or model data)."""
    if index is None or not index.isValid():
        return ""
    widget = table.indexWidget(index)
    if widget is not None:
        if hasattr(widget, "currentText"):
            return str(widget.currentText())
        if hasattr(widget, "text"):
            return str(widget.text())
    if hasattr(table, "item"):
        item = table.item(index.row(), index.column())
        if item is not None:
            if item.text():
                return item.text()
            if item.flags() & Qt.ItemFlag.ItemIsUserCheckable:
                return "1" if item.checkState() == Qt.CheckState.Checked else "0"
            return ""
    value = table.model().data(index, Qt.ItemDataRole.DisplayRole)
    if value in (None, ""):
        state = table.model().data(index, Qt.ItemDataRole.CheckStateRole)
        if state is not None:
            return "1" if Qt.CheckState(state) == Qt.CheckState.Checked else "0"
    return "" if value is None else str(value)


def install_copy_menu(table, label="Copy"):
    """Add a context menu that copies the clicked cell's value."""
    table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)

    def show_menu(point):
        index = table.indexAt(point)
        if not index.isValid():
            return
        text = table_cell_text(table, index)
        menu = QMenu(table)
        action = menu.addAction(label)
        action.setEnabled(bool(text))
        action.triggered.connect(
            lambda: QApplication.clipboard().setText(text))
        menu.exec(table.viewport().mapToGlobal(point))

    table.customContextMenuRequested.connect(show_menu)


def default_route_source_ip():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("1.1.1.1", 53))
        return sock.getsockname()[0]
    except OSError:
        return ""
    finally:
        sock.close()


def parse_json_payload(data):
    header = parse_header(data)
    if header is None:
        return None, None
    if header["length"] and header["length"] <= len(data) - 20:
        payload = data[20:20 + header["length"]]
    else:
        payload = data[20:]
    text = payload.decode("utf-8", "replace").strip("\x00 \r\n\t")
    start = text.find("{")
    end = text.rfind("}")
    if start < 0 or end <= start:
        return header, None
    try:
        return header, json.loads(text[start:end + 1])
    except json.JSONDecodeError:
        return header, None


def parse_reply(data, source_ip):
    header, message = parse_json_payload(data)
    if header is None or message is None:
        return None
    common = message.get("NetWork.NetCommon")
    if not isinstance(common, dict):
        if any(key in message for key in ("HostIP", "MAC", "SN", "HostName")):
            common = message
        else:
            return None
    ip = format_ipv4(common.get("HostIP")) or source_ip
    return {
        "ip": ip,
        "mac": str(common.get("MAC") or ""),
        "sn": str(common.get("SN") or ""),
        "device_type": common.get("DeviceType"),
        "version": str(common.get("Version") or ""),
        "http_port": common.get("HttpPort"),
        "tcp_port": common.get("TCPPort"),
        "udp_port": common.get("UDPPort"),
        "host_name": str(common.get("HostName") or ""),
        "build_date": normalize_build_time(common.get("BuildDate")),
        "gateway": format_ipv4(common.get("GateWay")),
        "subnet": format_ipv4(common.get("Submask")),
        "source_ip": source_ip,
        "last_seen": time.time(),
        "raw": common,
    }


def build_ip_set_packet(device, address, submask, gateway, username, password, new_password,
                        http_port=None, tcp_port=None, host_name=None):
    raw = device.get("raw") or {}
    config = {}
    for field in SET_COPY_FIELDS:
        if field in raw:
            config[field] = raw[field]
    if http_port is not None:
        config["HttpPort"] = int(http_port)
    if tcp_port is not None:
        config["TCPPort"] = int(tcp_port)
    if host_name:
        config["HostName"] = host_name
    config["DvrMac"] = raw.get("MAC") or device.get("mac") or ""
    config["EncryptType"] = 1
    config["GateWay"] = format_ip_set(gateway)
    config["HostIP"] = format_ip_set(address)
    config["Submask"] = format_ip_set(submask)
    config["Username"] = username
    config["Password"] = sofia_hash(password)
    if new_password:
        config["NewPassWord"] = sofia_hash(new_password)
    body = json.dumps(
        config, ensure_ascii=False, sort_keys=True, separators=(", ", " : ")
    ).encode("utf-8") + b"\x0a\x00"
    header = bytearray(20)
    header[0] = 0xFF
    header[1] = 0x00
    header[2] = 0xFE
    header[14:16] = IP_SET_REQ.to_bytes(2, "little")
    header[16:20] = len(body).to_bytes(4, "little")
    return bytes(header) + body


def normalize_build_time(value):
    text = str(value or "").strip()
    if not text:
        return ""
    match = re.match(
        r"\s*(\d{4})\D+(\d{1,2})\D+(\d{1,2})"
        r"(?:\D+(\d{1,2})\D+(\d{1,2})(?:\D+(\d{1,2}))?)?", text)
    if not match:
        return text
    year, month, day = (int(match.group(index)) for index in (1, 2, 3))
    hour = int(match.group(4) or 0)
    minute = int(match.group(5) or 0)
    second = int(match.group(6) or 0)
    if not (1 <= month <= 12 and 1 <= day <= 31 and 0 <= hour <= 23
            and 0 <= minute <= 59 and 0 <= second <= 59):
        return text
    return "%04d-%02d-%02d %02d:%02d:%02d" % (
        year, month, day, hour, minute, second)


def format_device_age(build_time, now=None):
    try:
        built = datetime.strptime(
            normalize_build_time(build_time), "%Y-%m-%d %H:%M:%S")
    except (TypeError, ValueError):
        return ""
    current = now or datetime.now()
    built_date = built.date()
    current_date = current.date()
    if built_date > current_date:
        return "0d"
    total = ((current_date.year - built_date.year) * 12
             + current_date.month - built_date.month)
    year = built_date.year + (built_date.month - 1 + total) // 12
    month = (built_date.month - 1 + total) % 12 + 1
    day = min(built_date.day, calendar.monthrange(year, month)[1])
    candidate = built_date.replace(year=year, month=month, day=day)
    if candidate > current_date:
        total -= 1
        year = built_date.year + (built_date.month - 1 + total) // 12
        month = (built_date.month - 1 + total) % 12 + 1
        day = min(built_date.day, calendar.monthrange(year, month)[1])
        candidate = built_date.replace(year=year, month=month, day=day)
    years, months = divmod(total, 12)
    days = (current_date - candidate).days
    if years < 0:
        years, months, days = 0, 0, 0
    parts = []
    if years:
        parts.append("%dy" % years)
    if months:
        parts.append("%dm" % months)
    parts.append("%dd" % days)
    return " ".join(parts)


def format_device_runtime(value):
    try:
        if isinstance(value, str):
            text = value.strip()
            minutes = int(text, 16) if text.lower().startswith("0x") else int(text)
        else:
            minutes = int(value)
    except (TypeError, ValueError):
        return ""
    if minutes < 0:
        return ""
    days, remainder = divmod(minutes, 1440)
    hours = remainder // 60
    years, days = divmod(days, 365)
    months, days = divmod(days, 30)
    parts = []
    if years:
        parts.append("%dy" % years)
    if months:
        parts.append("%dm" % months)
    if years or months or days:
        parts.append("%dd" % days)
    else:
        parts.append("%dh" % hours)
    return " ".join(parts)


def manual_device(address, port, username, password, cloud_id=None, rps=True):
    return {
        "ip": address,
        "cloud_id": cloud_id or "",
        "rps": bool(rps),
        "no_md5": False,
        "tcp_port": int(port) if port else 34567,
        "username": username or "admin",
        "password": password or "",
        "sn": "",
        "mac": "",
        "device_type": None,
        "version": "",
        "http_port": None,
        "udp_port": None,
        "host_name": "",
        "build_date": "",
        "gateway": "",
        "subnet": "",
        "source_ip": "",
        "last_seen": time.time(),
        "raw": {},
        "manual": True,
    }


def build_rtsp_url(device, username, password, channel, stream):
    user = quote(username or "", safe="")
    secret = quote(sofia_hash(password or ""), safe="")
    ip = device.get("ip") or ""
    return "rtsp://%s:%s@%s:554/user=%s_password=%s_channel=%d_stream=%d.sdp?real_stream" % (
        user, secret, ip, user, secret, channel, stream)


def build_snapshot_url(device, username, password, channel):
    user = quote(username or "", safe="")
    secret = quote(password or "", safe="")
    ip = device.get("ip") or ""
    return "http://%s:%s@%s/webcapture.jpg?command=snap&channel=%d" % (
        user, secret, ip, channel)


def devices_to_csv(devices):
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["number", "ip", "mac", "sn", "version", "build_date", "host_name"])
    for index, device in enumerate(devices):
        writer.writerow([
            index + 1,
            device.get("ip") or "",
            device.get("mac") or "",
            device.get("sn") or "",
            device.get("version") or "",
            device.get("build_date") or "",
            device.get("host_name") or "",
        ])
    return buffer.getvalue()


def broadcast_address(ip, netmask):
    try:
        ip_value = struct.unpack("!I", socket.inet_aton(ip))[0]
        mask_value = struct.unpack("!I", socket.inet_aton(netmask))[0]
    except OSError:
        return "255.255.255.255"
    return socket.inet_ntoa(struct.pack("!I", ip_value | (~mask_value & 0xFFFFFFFF)))


def list_interfaces():
    interfaces = []
    default_ip = default_route_source_ip()
    if psutil is not None:
        try:
            addresses = psutil.net_if_addrs()
            stats = psutil.net_if_stats()
        except Exception:
            addresses = {}
            stats = {}
        for name in sorted(addresses):
            stat = stats.get(name)
            if stat is not None and not stat.isup:
                continue
            for entry in addresses.get(name, []):
                if entry.family != socket.AF_INET or not entry.address:
                    continue
                if entry.address.startswith("127."):
                    continue
                interfaces.append({
                    "name": name,
                    "ip": entry.address,
                    "broadcast": broadcast_address(entry.address, entry.netmask) if entry.netmask else "255.255.255.255",
                    "default": bool(default_ip) and entry.address == default_ip,
                })
    interfaces.append({"name": "All interfaces", "ip": "", "broadcast": "255.255.255.255", "default": False})
    if not any(interface["default"] for interface in interfaces):
        interfaces[0]["default"] = True
    return interfaces


class DiscoveryThread(QThread):
    device_found = Signal(dict)
    status_changed = Signal(str)
    failed = Signal(str)

    def __init__(self, interface_ip, broadcast_ip, port=DISCOVERY_PORT,
                 duration=5.0, min_probes=3, parent=None):
        super().__init__(parent)
        self._interface_ip = interface_ip
        self._broadcast_ip = broadcast_ip
        self._port = port
        self._duration = max(0.1, float(duration))
        self._min_probes = max(1, int(min_probes))
        self._stop = False

    def stop(self):
        self._stop = True

    def run(self):
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 1 << 20)
            except OSError:
                pass
            targets = []
            for target in (self._broadcast_ip, "255.255.255.255"):
                if target and target != "0.0.0.0" and target not in targets:
                    targets.append(target)
            candidates = []
            for address in ("", self._interface_ip or ""):
                for port in (self._port, 0):
                    candidate = (address, port)
                    if candidate not in candidates:
                        candidates.append(candidate)
            bound = None
            last_error = None
            for candidate in candidates:
                try:
                    sock.bind(candidate)
                    bound = sock.getsockname()
                    break
                except OSError as error:
                    last_error = error
            if bound is None:
                self.failed.emit(f"Cannot bind UDP socket: {last_error}")
                return
            sock.settimeout(0.25)
            grace = min(1.0, self._duration / 3.0)
            span = max(0.0, self._duration - grace)
            if self._min_probes > 1:
                interval = min(PROBE_INTERVAL, span / (self._min_probes - 1))
            else:
                interval = min(PROBE_INTERVAL, span)
            interval = max(interval, 0.05)
            started = time.monotonic()
            probe_until = started + span
            deadline = started + self._duration
            self.status_changed.emit("Searching %.0fs on %s:%d via %s (probe every %.2fs)" % (
                self._duration, bound[0] or "0.0.0.0", bound[1], ", ".join(targets), interval))
            next_probe = started
            probes_sent = 0
            while not self._stop and time.monotonic() < deadline:
                now = time.monotonic()
                if now >= next_probe and (probes_sent < self._min_probes or now <= probe_until + 0.001):
                    for target in targets:
                        try:
                            sock.sendto(PROBE, (target, self._port))
                        except OSError:
                            pass
                    probes_sent += 1
                    next_probe = now + interval
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    break
                try:
                    sock.settimeout(min(0.25, max(0.01, remaining)))
                    data, address = sock.recvfrom(65535)
                except socket.timeout:
                    continue
                except OSError as error:
                    if not self._stop:
                        self.failed.emit(str(error))
                    break
                device = parse_reply(data, address[0])
                if device is not None:
                    self.device_found.emit(device)
        finally:
            sock.close()


class ProbeThread(QThread):
    device_found = Signal(dict)
    failed = Signal(str)

    def __init__(self, target_ip, interface_ip="", port=DISCOVERY_PORT, timeout=2.5, parent=None):
        super().__init__(parent)
        self._target_ip = target_ip
        self._interface_ip = interface_ip
        self._port = port
        self._timeout = timeout

    def run(self):
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 1 << 20)
            except OSError:
                pass
            candidates = []
            for address in ("", self._interface_ip or ""):
                for port in (self._port, 0):
                    candidate = (address, port)
                    if candidate not in candidates:
                        candidates.append(candidate)
            bound = None
            last_error = None
            for candidate in candidates:
                try:
                    sock.bind(candidate)
                    bound = sock.getsockname()
                    break
                except OSError as error:
                    last_error = error
            if bound is None:
                self.failed.emit("Cannot bind UDP socket: %s" % last_error)
                return
            sock.settimeout(0.25)
            deadline = time.monotonic() + self._timeout
            next_probe = 0.0
            while time.monotonic() < deadline:
                now = time.monotonic()
                if now >= next_probe:
                    try:
                        sock.sendto(PROBE, (self._target_ip, self._port))
                    except OSError:
                        pass
                    next_probe = now + 0.5
                try:
                    data, address = sock.recvfrom(65535)
                except socket.timeout:
                    continue
                except OSError as error:
                    self.failed.emit(str(error))
                    return
                device = parse_reply(data, address[0])
                if device is not None and address[0] == self._target_ip:
                    self.device_found.emit(device)
                    return
            self.failed.emit("No reply from %s" % self._target_ip)
        finally:
            sock.close()


class IpSetThread(QThread):
    result = Signal(dict)
    failed = Signal(str)

    def __init__(self, device, address, submask, gateway, username, password, new_password,
                 interface_ip, broadcast_ip, http_port=None, tcp_port=None, host_name=None,
                 port=DISCOVERY_PORT, timeout=SET_TIMEOUT, parent=None):
        super().__init__(parent)
        self._packet = build_ip_set_packet(
            device, address, submask, gateway, username, password, new_password,
            http_port=http_port, tcp_port=tcp_port, host_name=host_name)
        self._interface_ip = interface_ip
        self._broadcast_ip = broadcast_ip
        self._port = port
        self._timeout = timeout

    def run(self):
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 1 << 20)
            except OSError:
                pass
            candidates = []
            for address in ("", self._interface_ip or ""):
                for port in (self._port, 0):
                    candidate = (address, port)
                    if candidate not in candidates:
                        candidates.append(candidate)
            bound = None
            last_error = None
            for candidate in candidates:
                try:
                    sock.bind(candidate)
                    bound = sock.getsockname()
                    break
                except OSError as error:
                    last_error = error
            if bound is None:
                self.failed.emit("Cannot bind UDP socket: %s" % last_error)
                return
            sock.settimeout(0.25)
            targets = []
            for target in (self._broadcast_ip, "255.255.255.255"):
                if target and target != "0.0.0.0" and target not in targets:
                    targets.append(target)
            for target in targets:
                try:
                    sock.sendto(self._packet, (target, self._port))
                except OSError:
                    pass
            deadline = time.monotonic() + self._timeout
            while time.monotonic() < deadline:
                try:
                    data, address = sock.recvfrom(65535)
                except socket.timeout:
                    continue
                except OSError as error:
                    self.failed.emit(str(error))
                    return
                header, message = parse_json_payload(data)
                if header is None or message is None:
                    continue
                if header["msg_id"] == IP_SET_RSP:
                    self.result.emit(message)
                    return
            self.failed.emit("No response from the device (timeout)")
        finally:
            sock.close()


def query_device_logs(camera, begin, end):
    """Read every page of device logs for the given time range.

    NETIP returns at most 128 records per OPLogQuery response.  Continue
    from the Position after the final record of each page until the device
    returns no more entries.
    """
    entries = []
    position = 0
    for _ in range(1000):
        reply = camera.send(1442, {
            "Name": "OPLogQuery",
            "OPLogQuery": {
                "BeginTime": str(begin),
                "EndTime": str(end),
                "LogPosition": position,
                "Type": "LogAll",
            },
        })
        if not isinstance(reply, dict):
            break
        page = reply.get("OPLogQuery")
        if not isinstance(page, list) or not page:
            break
        page_entries = [item for item in page if isinstance(item, dict)]
        if not page_entries:
            break
        entries.extend(page_entries)
        try:
            next_position = int(page_entries[-1].get("Position")) + 1
        except (TypeError, ValueError):
            break
        if next_position <= position:
            break
        position = next_position
    return entries


class NetipThread(QThread):
    fetched = Signal(dict)
    applied = Signal(dict)
    failed = Signal(str)
    progress = Signal(str)
    ipc_progress = Signal(dict)
    connected = Signal(str)

    def __init__(self, action, address, username, password, cloud_id=None,
                 rps=True, changes=None, port=34567, timeout=8.0, parent=None,
                 no_md5=False):
        super().__init__(parent)
        self._action = action
        self._address = address
        self._username = username
        self._password = password
        self._no_md5 = bool(no_md5)
        self._cloud_id = cloud_id or ""
        self._rps = bool(rps)
        self._changes = changes or {}
        self._port = int(port or 34567)
        self._timeout = timeout
        self._camera = None
        self._cancelled = False

    def cancel(self):
        self._cancelled = True
        camera = self._camera
        if camera is not None:
            try:
                camera.close()
            except Exception:
                pass

    @staticmethod
    def _camera_config_value(camera, command, list_command=None):
        try:
            value = camera.get_command(command, 1042)
        except Exception:
            value = None
        if not (isinstance(value, dict) and "Ret" not in value):
            if list_command:
                try:
                    reply = camera.get_command(list_command, 1042)
                except Exception:
                    reply = None
                if (isinstance(reply, list) and reply
                        and isinstance(reply[0], dict)):
                    value = reply[0]
        return value

    @staticmethod
    def _ipc_payload(camera, name, channel):
        """Build a NETIP request for one IPC channel.

        The 2250/2252/2260/2262 handlers read SessionID from the JSON body,
        not only from the packet header, so include it explicitly.
        """
        body = {"Channel": int(channel)}
        try:
            session = int(getattr(camera, "session", 0) or 0)
        except (TypeError, ValueError):
            session = 0
        return {
            "Name": name,
            name: body,
            "SessionID": "0x%08X" % session,
        }

    @staticmethod
    def _ipc_session_matches(camera, reply):
        if not isinstance(reply, dict):
            return True
        value = reply.get("SessionID")
        if value is None:
            return True
        try:
            return int(str(value), 0) == int(
                getattr(camera, "session", -1) or -1)
        except (TypeError, ValueError):
            return True

    @staticmethod
    def _ipc_number(value):
        try:
            return int(value)
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _terminal_state(state):
        if state is None:
            return False
        try:
            number = int(state)
        except (TypeError, ValueError):
            text = str(state).lower()
            return any(word in text for word in (
                "complete", "success", "done", "finish"))
        return number in (5, 6, 8) or number > 8

    @staticmethod
    def _ipc_progress_fields(reply):
        if not isinstance(reply, dict):
            return False
        return any(
            reply.get(key) is not None for key in (
                "State", "DownloadFile", "DownloadProgress", "Progress",
                "UpgradeProcess", "BurnProgress", "Process", "Percent",
                "Percentage"))

    @classmethod
    def _ipc_progress_object(cls, reply):
        """Find the dict carrying progress fields in a possibly nested reply."""
        keys = ("State", "DownloadFile", "DownloadProgress", "Progress",
                "UpgradeProcess", "BurnProgress", "Process", "Percent",
                "Percentage")
        if not isinstance(reply, dict):
            return {}
        if any(reply.get(key) is not None for key in keys):
            return reply
        for value in reply.values():
            if isinstance(value, dict):
                found = cls._ipc_progress_object(value)
                if any(found.get(key) is not None for key in keys):
                    return found
            elif isinstance(value, list):
                for item in value:
                    if isinstance(item, dict):
                        found = cls._ipc_progress_object(item)
                        if any(found.get(key) is not None for key in keys):
                            return found
            elif isinstance(value, str) and value.lstrip().startswith("{"):
                try:
                    parsed = json.loads(value)
                except (TypeError, ValueError):
                    continue
                found = cls._ipc_progress_object(parsed)
                if any(found.get(key) is not None for key in keys):
                    return found
        return reply

    @classmethod
    def _ipc_progress_payload(cls, channel, msgid, reply):
        data = cls._ipc_progress_object(reply)
        download = data.get("DownloadFile")
        if download is None:
            download = data.get("DownloadProgress")
        if download is None:
            download = data.get("Progress")
        upgrade = data.get("UpgradeProcess")
        if upgrade is None:
            upgrade = data.get("BurnProgress")
        process = data.get("Process")
        if process is None:
            process = data.get("Percent")
        if process is None:
            process = data.get("Percentage")
        state = data.get("State")
        state_code = cls._ipc_number(state)
        if state_code is None:
            state_code = state
        reply_channel = cls._ipc_number(data.get("Channel"))
        if reply_channel is None:
            reply_channel = cls._ipc_number(reply.get("Channel"))
        ret = data.get("Ret")
        if ret is None:
            ret = reply.get("Ret")
        return {
            "channel": channel if reply_channel is None else reply_channel,
            "msgid": msgid,
            "state": state_code,
            "download": download,
            "upgrade": upgrade,
            "process": process,
            "ret": ret,
        }

    @staticmethod
    def _ipc_set_timeout(camera, value):
        try:
            camera.timeout = float(value)
        except (TypeError, ValueError):
            pass
        sock = getattr(camera, "socket", None)
        if sock is not None:
            try:
                sock.settimeout(value)
            except Exception:
                pass

    @staticmethod
    def _ipc_send_no_wait(camera, msg, payload):
        """Send a request and leave its reply queued for the caller.

        dvrip's ``send(wait_response=False)`` keeps its busy lock held, so
        release it here.  Camera classes without the flag fall back to a
        normal send and the consumed reply is returned instead.
        """
        try:
            camera.send(msg, payload, wait_response=False)
        except TypeError:
            return camera.send(msg, payload)
        finally:
            busy = getattr(camera, "busy", None)
            release = getattr(busy, "release", None)
            if callable(release):
                try:
                    release()
                except Exception:
                    pass
        return None

    @staticmethod
    def _guard_camera_send(camera):
        """Release dvrip's busy lock when a send loses the connection.

        dvrip's send() returns None on a dead socket without releasing its
        busy condition, so the next command would block forever.
        """
        original = getattr(camera, "send", None)
        if not callable(original) or getattr(original, "_xm_busy_guard", False):
            return

        def guarded(*args, **kwargs):
            wait = kwargs.get("wait_response", True)
            if len(args) >= 3:
                wait = args[2]
            try:
                return original(*args, **kwargs)
            finally:
                if wait is not False:
                    busy = getattr(camera, "busy", None)
                    release = getattr(busy, "release", None)
                    if callable(release):
                        try:
                            release()
                        except (RuntimeError, AttributeError):
                            pass

        guarded._xm_busy_guard = True
        camera.send = guarded

    @staticmethod
    def _channel_map_matches(expected, actual):
        if not isinstance(actual, list) or len(actual) < len(expected):
            return False

        def decoder(entry):
            value = entry.get("Decoder") if isinstance(entry, dict) else None
            if isinstance(value, list):
                value = value[0] if value and isinstance(value[0], dict) else None
            return value if isinstance(value, dict) else None

        for want, have in zip(expected, actual):
            if not isinstance(want, dict) or not isinstance(have, dict):
                return False
            if bool(want.get("Enable")) != bool(have.get("Enable")):
                return False
            want_decoder = decoder(want)
            have_decoder = decoder(have)
            if want_decoder is None or have_decoder is None:
                if want_decoder is None and have_decoder is None:
                    continue
                return False
            for key in ("IPAddress", "Port", "Channel"):
                want_value = want_decoder.get(key)
                have_value = have_decoder.get(key)
                if key == "IPAddress":
                    want_value = format_ipv4(want_value)
                    have_value = format_ipv4(have_value)
                if str(want_value) != str(have_value):
                    return False
        return True

    def _reconnect_camera(self, camera):
        self.progress.emit("NVR connection lost; reconnecting...")
        try:
            camera.close()
        except Exception:
            pass
        camera.session = 0
        camera.packet_count = 0
        try:
            camera._traffic = None
        except Exception:
            pass
        delay = 2.0
        for attempt in range(6):
            if self._cancelled:
                return False
            self.progress.emit(
                "Reconnecting to the NVR (%d/6)..." % (attempt + 1))
            time.sleep(delay)
            try:
                camera.connect(timeout=self._timeout)
                if camera.login():
                    try:
                        camera.alive.cancel()
                    except Exception:
                        pass
                    self._guard_camera_send(camera)
                    self.progress.emit("Reconnected to the NVR")
                    return True
            except Exception:
                pass
            try:
                camera.close()
            except Exception:
                pass
            delay = min(delay * 2.0, 10.0)
        return False

    @staticmethod
    def _ipc_send_raw(camera, packet):
        encrypt = getattr(camera, "_crypto_encrypt_packet", None)
        if callable(encrypt):
            try:
                packet = encrypt(packet)
            except Exception:
                pass
        camera.socket_send(packet)

    @classmethod
    def _ipc_recv_raw_details(cls, camera, rcvd):
        receive = getattr(camera, "receive_json", None)
        read = getattr(camera, "receive_with_timeout", None)
        if callable(receive) and callable(read):
            header = read(20)
            if not header or len(header) < 20:
                return None, 0
            try:
                _, _, _, _, msgid, length = struct.unpack(
                    "BB2xII2xHI", header)
            except struct.error:
                return None, 0
            reply = receive(length, msgid)
            _ipc_debug("raw msgid=%s type=%s reply=%r" % (
                msgid, type(reply).__name__, reply))
            if isinstance(reply, list):
                for item in reply:
                    if isinstance(item, dict) and item:
                        reply = item
                        break
            if isinstance(reply, dict) and reply:
                return reply, msgid
            return None, msgid
        reply, remaining = camera.recv_json(rcvd)
        if isinstance(rcvd, bytearray) and isinstance(
                remaining, (bytes, bytearray)):
            rcvd[:] = remaining
        return reply, 0

    @classmethod
    def _ipc_recv_raw(cls, camera, rcvd):
        reply, _ = cls._ipc_recv_raw_details(camera, rcvd)
        return reply

    @staticmethod
    def _ipc_timeout(camera, minimum=15.0):
        try:
            current = float(getattr(camera, "timeout", 0) or 0)
        except (TypeError, ValueError):
            current = 0.0
        value = max(current, minimum)
        camera.timeout = value
        sock = getattr(camera, "socket", None)
        if sock is not None:
            try:
                sock.settimeout(value)
            except Exception:
                pass
        return value

    @classmethod
    def _ipc_version_fields(cls, value, keys=None):
        if keys is None:
            keys = ("SoftWareVersion", "SoftwareVersion",
                    "FirmwareVersion", "Version", "BuildTime",
                    "BuildDate")
        if isinstance(value, dict):
            for key in keys:
                if value.get(key):
                    return True
            for child in value.values():
                if cls._ipc_version_fields(child, keys):
                    return True
        elif isinstance(value, list):
            return any(cls._ipc_version_fields(child, keys)
                       for child in value)
        return False

    def _ipc_info_reply(self, camera, channel):
        reply = camera.send(2260, self._ipc_payload(
            camera, "OPFileUpgradeIPCReq", channel))
        has_version = self._ipc_version_fields(
            reply, ("SoftWareVersion", "SoftwareVersion",
                    "FirmwareVersion", "Version"))
        if (isinstance(reply, dict) and reply.get("Ret") == 100
                and not has_version):
            # A few NVRs expose the per-channel SystemInfo instead.
            try:
                fallback = camera.get_command(
                    "SystemInfo.[%d]" % int(channel), 1020)
            except Exception:
                fallback = None
            if (isinstance(fallback, dict)
                    and self._ipc_version_fields(fallback)):
                reply["OPFileUpgradeIPCReq"] = fallback
        return reply

    def _ipc_info(self, camera, channel):
        self.progress.emit("Reading IPC channel %d" % (int(channel) + 1))
        return self._ipc_info_reply(camera, channel)

    def _ipc_cloud_start(self, camera, channel, rcvd):
        """Send 2252 and classify the first reply.

        Returns ``(kind, reply, msgid)`` where *kind* is ``progress`` (the
        reply is the first 2256/2257 packet), ``started`` (2253 accepted),
        ``finish`` (a result arrived first), ``retry`` (transient start
        failure) or ``start-error``.
        """
        self._ipc_set_timeout(camera, 4.0)
        payload = self._ipc_payload(
            camera, "OPCloudUpgradeIPCReq", channel)
        _ipc_debug("cloud start channel=%s session=%s payload=%r" % (
            channel, getattr(camera, "session", None), payload))
        immediate = self._ipc_send_no_wait(camera, 2252, payload)
        pending = []
        if isinstance(immediate, dict):
            pending.append((immediate, 0))
        ack = None
        last = None
        deadline = time.time() + 20
        while not self._cancelled and time.time() < deadline:
            if pending:
                reply, msgid = pending.pop(0)
            else:
                reply, msgid = self._ipc_recv_raw_details(camera, rcvd)
            if not isinstance(reply, dict):
                time.sleep(0.2)
                continue
            last = reply
            data = self._ipc_progress_object(reply)
            ret = self._ipc_number(data.get("Ret"))
            if ret is None:
                ret = self._ipc_number(reply.get("Ret"))
            state = data.get("State")
            if state is None:
                state = reply.get("State")
            terminal = self._terminal_state(state)
            if msgid == 2253:
                if ret in (0, 100, 515):
                    # The NVR acknowledges before it actually starts the
                    # cloud task; wait briefly for progress or a failure.
                    ack = reply
                    deadline = min(deadline, time.time() + 8)
                    continue
                if ret == 0x206:
                    return "finish", reply, 2258
                if ret in (9, 0x1FF):
                    return "retry", reply, 2253
                return "start-error", reply, 2253
            if msgid == 2258:
                if (ret in (0, 100, 515) or terminal or ret == 0x206):
                    return "finish", reply, 2258
                if ret == 9:
                    return "retry", reply, 2258
                return "start-error", reply, 2258
            if msgid in (2256, 2257):
                return "progress", reply, msgid
            if ret == 0x206:
                return "finish", reply, 2258
            if self._ipc_progress_fields(reply):
                return "progress", reply, msgid or 2257
            if ret in (0, 100, 515):
                ack = reply
                deadline = min(deadline, time.time() + 8)
                continue
            if ret == 9:
                return "retry", reply, 0
            if isinstance(ret, int) and not 0 <= ret <= 100:
                return "start-error", reply, 0
            # A bare percentage without a message id is ambiguous; keep
            # listening instead of failing the start.
        if ack is not None:
            return "started", ack, 2253
        return "retry", last, 0

    def _ipc_cloud_upgrade(self, camera, channel):
        channel = int(channel)
        self._ipc_timeout(camera, 30.0)
        self.progress.emit(
            "Starting cloud upgrade on channel %d" % (channel + 1))
        rcvd = bytearray()
        pending = []
        attempts = 4
        retry_delays = (4.0, 10.0, 20.0)
        start_reply = None
        start_msgid = 2253
        for attempt in range(attempts):
            if self._cancelled:
                return
            if attempt:
                delay = retry_delays[
                    min(attempt - 1, len(retry_delays) - 1)]
                self.progress.emit(
                    "Cloud upgrade on channel %d is not ready; retrying "
                    "in %d s" % (channel + 1, int(delay)))
                pause_until = time.time() + delay
                while not self._cancelled and time.time() < pause_until:
                    time.sleep(0.2)
                if self._cancelled:
                    return
                rcvd = bytearray()
                pending = []
            kind, reply, msgid = self._ipc_cloud_start(
                camera, channel, rcvd)
            if kind == "retry":
                start_reply = reply or start_reply
                start_msgid = msgid
                continue
            if kind == "start-error":
                self.applied.emit({"ipc_cloud_upgrade": {
                    "channel": channel, "reply": reply,
                    "stage": "start", "msgid": msgid}})
                return
            if kind == "finish":
                data = self._ipc_progress_object(reply)
                ret = self._ipc_number(data.get("Ret"))
                if ret is None:
                    ret = self._ipc_number(reply.get("Ret"))
                state = data.get("State")
                if state is None:
                    state = reply.get("State")
                if ret != 0x206 and isinstance(reply, dict):
                    self.ipc_progress.emit(
                        self._ipc_progress_payload(channel, 2258, reply))
                self.applied.emit({"ipc_cloud_upgrade": {
                    "channel": channel, "reply": reply,
                    "ret": ret, "state": state,
                    "stage": "finish", "msgid": 2258}})
                return
            if kind == "progress":
                pending.append((reply, msgid))
            start_reply = reply
            start_msgid = msgid
            break
        else:
            self.applied.emit({"ipc_cloud_upgrade": {
                "channel": channel,
                "reply": start_reply or {"Ret": None},
                "stage": "start", "msgid": start_msgid}})
            return
        self.ipc_progress.emit({"channel": channel, "stage": "started"})
        last = start_reply
        last_msgid = start_msgid
        stage = "finish"
        finished = False
        last_data = time.time()
        last_ret = None
        last_state = None
        download_done_at = None
        waiting = False
        deadline = time.time() + 15 * 60
        try:
            alive_time = float(getattr(camera, "alive_time", 20) or 20)
        except (TypeError, ValueError):
            alive_time = 20.0
        keep_interval = max(10.0, alive_time - 2.0)
        self._ipc_set_timeout(camera, min(30.0, max(5.0, keep_interval)))
        last_keepalive = time.time()
        while not self._cancelled and time.time() < deadline:
            if (time.time() - last_data >= keep_interval
                    and time.time() - last_keepalive >= keep_interval):
                self._ipc_send_no_wait(camera, 1006, {
                    "Name": "KeepAlive",
                    "SessionID": "0x%08X" % (self._ipc_number(
                        getattr(camera, "session", 0)) or 0),
                })
                last_keepalive = time.time()
            if pending:
                reply, msgid = pending.pop(0)
            else:
                reply, msgid = self._ipc_recv_raw_details(camera, rcvd)
            if msgid == 1006:
                continue
            if not isinstance(reply, dict):
                if not waiting and time.time() - last_data >= 30:
                    waiting = True
                    self.ipc_progress.emit({
                        "channel": channel, "stage": "waiting"})
                if (download_done_at is not None
                        and time.time() - download_done_at >= 20):
                    finished = True
                    break
                if time.time() - last_data >= 600:
                    stage = "timeout"
                    break
                time.sleep(0.2)
                continue
            last_data = time.time()
            waiting = False
            last = reply
            last_msgid = msgid
            payload = self._ipc_progress_payload(channel, msgid, reply)
            download = payload["download"]
            upgrade = payload["upgrade"]
            process = payload["process"]
            state_code = payload["state"]
            reply_ret = self._ipc_number(payload.get("ret"))
            terminal_state = self._terminal_state(state_code)
            success_ret = reply_ret in (100, 515)
            last_ret = reply_ret
            last_state = state_code
            self.ipc_progress.emit(payload)
            if terminal_state:
                finished = True
                break
            if msgid == 2258:
                finished = True
                break
            if msgid in (2256, 2257):
                if msgid == 2256:
                    if success_ret:
                        # Download finished; give the NVR a short grace
                        # period to report the upgrade stage.
                        download_done_at = time.time()
                    continue
                download_done_at = None
                if success_ret:
                    finished = True
                    break
                if (isinstance(process, (int, float))
                        and process >= 100):
                    finished = True
                    break
                if (isinstance(upgrade, (int, float))
                        and upgrade >= 100):
                    finished = True
                    break
                continue
            has_progress = any(
                value is not None
                for value in (download, upgrade, process))
            if not has_progress:
                # Keep-alives and unrelated replies are not results.
                continue
            if success_ret:
                finished = True
                break
            if (isinstance(reply_ret, int)
                    and reply_ret not in (0, 100, 515)
                    and not (0 <= reply_ret <= 100)):
                finished = True
                break
            if (isinstance(upgrade, (int, float))
                    and upgrade >= 100):
                finished = True
                break
        if not finished and not self._cancelled:
            stage = "timeout"
        self.applied.emit({"ipc_cloud_upgrade": {
            "channel": channel, "reply": last, "stage": stage,
            "ret": last_ret, "state": last_state,
            "msgid": last_msgid}})

    def _ipc_file_upgrade(self, camera, channel, filename):
        channel = int(channel)
        self._ipc_timeout(camera)
        try:
            size = os.path.getsize(filename)
        except OSError as error:
            self.failed.emit("Cannot read firmware file: %s" % error)
            return
        info = self._ipc_info(camera, channel)
        ret = info.get("Ret") if isinstance(info, dict) else None
        if ret != 100:
            self.applied.emit({"ipc_file_upgrade": {
                "channel": channel, "reply": info, "stage": "info"}})
            return
        payload = self._ipc_payload(
            camera, "OPFileUpgradeIPCReq", channel)
        self.progress.emit("Starting IPC upgrade on channel %d" % (channel + 1))
        start = camera.send(2262, payload)
        ret = start.get("Ret") if isinstance(start, dict) else None
        if ret != 100:
            self.applied.emit({"ipc_file_upgrade": {
                "channel": channel, "reply": start, "stage": "start"}})
            return
        packet_size = 0x8000
        block = 0
        sent = 0
        digest = hashlib.md5()
        rcvd = bytearray()
        with open(filename, "rb") as handle:
            while True:
                if self._cancelled:
                    return
                chunk = handle.read(packet_size)
                if not chunk:
                    break
                digest.update(chunk)
                header = struct.pack(
                    "BB2xIIxBHI", 255, 0, camera.session, block, 0,
                    2264, len(chunk))
                self._ipc_send_raw(camera, header + chunk)
                block += 1
                sent += len(chunk)
                self.progress.emit("Uploading IPC channel %d: %d%%" % (
                    channel + 1, int(sent * 100 / max(1, size))))
                reply = self._ipc_recv_raw(camera, rcvd)
                if isinstance(reply, dict):
                    reply_ret = reply.get("Ret")
                    if (isinstance(reply_ret, int)
                            and reply_ret not in (100, 515)):
                        self.applied.emit({"ipc_file_upgrade": {
                            "channel": channel, "reply": reply,
                            "stage": "data", "sent": sent}})
                        return
        self.progress.emit("Finalizing IPC upgrade on channel %d" % (channel + 1))
        header = struct.pack(
            "BB2xIIxBHI", 255, 0, camera.session, block, 1,
            2264, 16)
        self._ipc_send_raw(camera, header + digest.digest())
        final = None
        try:
            final = self._ipc_recv_raw(camera, rcvd)
        except Exception:
            final = None
        self.applied.emit({"ipc_file_upgrade": {
            "channel": channel, "reply": final or start,
            "stage": "finish", "sent": sent, "size": size}})

    def run(self):
        if DVRIPCam is None:
            self.failed.emit("python-dvr (dvrip.py) is not available")
            return
        camera = None
        try:
            address = self._cloud_id or self._address
            camera = DVRIPCam(address, user=self._username,
                              password=self._password, port=self._port)
            if self._no_md5:
                camera.hash_pass = self._password
            self._camera = camera
            if self._cloud_id:
                load_cloud_patch()
                if self._rps:
                    os.environ["RPS"] = "1"
                else:
                    os.environ.pop("RPS", None)
                camera._cloud_device = True
            if not self._cloud_id and not tcp_reachable(self._address, self._port):
                if not self._cancelled:
                    self.failed.emit("Cannot connect to %s:%s (unreachable)" % (
                        self._address, self._port))
                return
            camera.connect(timeout=self._timeout)
            if self._cancelled:
                return
            if not camera.login():
                if not self._cancelled:
                    self.failed.emit(login_failure_text(camera))
                return
            # dvrip starts a background keep-alive timer after login.  It
            # reads packets with camera.send(), which would steal upgrade
            # progress notifications from this thread.
            try:
                camera.alive.cancel()
            except Exception:
                pass
            self._guard_camera_send(camera)
            if not self._cancelled:
                self.connected.emit(self._cloud_id or self._address)
            action = self._action
            if action == "fetch":
                keys = self._changes.get("keys")
                keys = set(keys) if keys else None

                def want(name):
                    return keys is None or name in keys

                payload = {}

                def read(name, label, source=None, command=None, code=1042):
                    if not want(name):
                        return None
                    self.progress.emit("Fetching %s" % label)
                    try:
                        if source is not None:
                            value = source()
                        else:
                            value = camera.get_command(command, code)
                    except Exception:
                        value = None
                    payload[name] = value
                    return value

                loop_keys = ("encode_channels", "encode_smart", "encode_ability",
                             "camera_param", "camera_ex_param", "white_light")
                need_loop = any(want(name) for name in loop_keys)
                need_channels = want("chn_status") or need_loop
                system_info = None
                if want("system") or need_channels:
                    if want("system"):
                        system_info = read("system", "SystemInfo",
                                           source=camera.get_system_info)
                    else:
                        self.progress.emit("Fetching SystemInfo")
                        try:
                            system_info = camera.get_system_info()
                        except Exception:
                            system_info = None
                chn_status = []
                dig_channels = 0
                if need_channels:
                    if want("chn_status"):
                        chn_status = read(
                            "chn_status", "NetWork.ChnStatus",
                            source=lambda: self._read_list(
                                camera, "NetWork.ChnStatus", 1042)) or []
                    else:
                        self.progress.emit("Fetching NetWork.ChnStatus")
                        chn_status = self._read_list(
                            camera, "NetWork.ChnStatus", 1042)
                    try:
                        dig_channels = int((system_info or {}).get("DigChannel") or 0)
                    except (AttributeError, TypeError, ValueError):
                        dig_channels = 0
                if need_loop:
                    smart_v1 = []
                    smart_v2 = []
                    if want("encode_smart"):
                        smart_v1 = self._read_list(
                            camera, "ChannelSystemFunction@SmartH264.[0]]", 1362)
                        smart_v2 = self._read_list(
                            camera, "ChannelSystemFunction@SmartH264V2.[0]", 1362)
                    encode_channels = []
                    encode_smart = []
                    encode_ability = []
                    camera_param = []
                    camera_ex_param = []
                    white_light = []
                    for chn in range(dig_channels):
                        status = chn_status[chn] if chn < len(chn_status) else None
                        connected = (isinstance(status, dict)
                                     and status.get("Status") == "Connected")
                        if not connected:
                            encode_channels.append(None)
                            encode_smart.append(None)
                            encode_ability.append(None)
                            camera_param.append(None)
                            camera_ex_param.append(None)
                            white_light.append(None)
                            continue
                        if want("encode_channels"):
                            encode_channels.append(self._read_encode(
                                camera, "NetUse.DigitalEncode.[%d]" % chn))
                        if want("encode_ability"):
                            try:
                                self.progress.emit(
                                    "Fetching NetUse.DigitalAbility.[%d]" % chn)
                                encode_ability.append(camera.get_command(
                                    "NetUse.DigitalAbility.[%d]" % chn, 1042))
                            except Exception:
                                encode_ability.append(None)
                        if want("camera_param"):
                            try:
                                self.progress.emit(
                                    "Fetching Camera.Param.[%d]" % chn)
                                camera_param.append(camera.get_command(
                                    "Camera.Param.[%d]" % chn, 1042))
                            except Exception:
                                camera_param.append(None)
                        if want("camera_ex_param"):
                            try:
                                self.progress.emit(
                                    "Fetching Camera.ParamEx.[%d]" % chn)
                                camera_ex_param.append(camera.get_command(
                                    "Camera.ParamEx.[%d]" % chn, 1042))
                            except Exception:
                                camera_ex_param.append(None)
                        if want("white_light"):
                            try:
                                self.progress.emit(
                                    "Fetching Camera.WhiteLight.[%d]" % chn)
                                white_light.append(camera.get_command(
                                    "Camera.WhiteLight.[%d]" % chn, 1042))
                            except Exception:
                                white_light.append(None)
                        if want("encode_smart"):
                            has_v2 = chn < len(smart_v2) and smart_v2[chn] == 1
                            has_v1 = chn < len(smart_v1) and smart_v1[chn] == 1
                            if has_v2 and has_v1:
                                self.progress.emit(
                                    "Fetching AVEnc.SmartH264V2.[%d]" % chn)
                                encode_smart.append({
                                    "mode": "v2",
                                    "config": camera.get_command(
                                        "AVEnc.SmartH264V2.[%d]" % chn, 1042),
                                    "plus": has_v2,
                                    "legacy": has_v1})
                            elif has_v1:
                                self.progress.emit(
                                    "Fetching AVEnc.SmartH264.[%d]" % chn)
                                encode_smart.append({
                                    "mode": "v1",
                                    "config": camera.get_command(
                                        "AVEnc.SmartH264.[%d]" % chn, 1042),
                                    "plus": False,
                                    "legacy": has_v1})
                            else:
                                encode_smart.append(None)
                    def has_valid(values):
                        return any(
                            isinstance(item, dict) and "Ret" not in item
                            for item in values)

                    if not dig_channels:
                        if want("encode_ability"):
                            try:
                                self.progress.emit("Fetching EncodeCapability")
                                reply = camera.get_command("EncodeCapability", 1360)
                                if (isinstance(reply, dict)
                                        and reply.get("Ret") in (None, 100)):
                                    encode_ability = [reply]
                            except Exception:
                                encode_ability = []
                        if want("encode_smart"):
                            has_v2 = bool(smart_v2) and smart_v2[0] == 1
                            has_v1 = bool(smart_v1) and smart_v1[0] == 1
                            plus_ability = None
                            legacy_ability = None
                            try:
                                codec_ability = camera.get_command(
                                    "Encode264ability", 1360)
                            except Exception:
                                codec_ability = None

                            def smart_bit(values):
                                if (isinstance(values, list) and values):
                                    values = values[0]
                                try:
                                    return bool(int(str(values), 0) & 1)
                                except (TypeError, ValueError):
                                    return None

                            if isinstance(codec_ability, dict):
                                plus_ability = smart_bit(
                                    codec_ability.get("uIntel264Plus"))
                                legacy_ability = smart_bit(
                                    codec_ability.get("uIntel264"))
                            if plus_ability is not None or legacy_ability is not None:
                                has_v2 = bool(plus_ability)
                                has_v1 = bool(legacy_ability)
                            elif not has_v2 and not has_v1:
                                # Some IPCs do not implement the per-channel
                                # smart flags, but advertise SmartH264V2 in
                                # SystemFunction and support AVEnc directly.
                                try:
                                    functions = camera.get_command(
                                        "SystemFunction", 1360)
                                except Exception:
                                    functions = None
                                encode_function = (
                                    functions.get("EncodeFunction")
                                    if isinstance(functions, dict) else None)
                                if isinstance(encode_function, dict):
                                    has_v2 = bool(
                                        encode_function.get("SmartH264V2"))
                                    has_v1 = bool(
                                        encode_function.get("SmartH264"))
                            if plus_ability is None and legacy_ability is None:
                                plus_ability = has_v2
                                legacy_ability = has_v1
                            smart_state = None
                            if has_v2:
                                self.progress.emit(
                                    "Fetching AVEnc.SmartH264V2")
                                try:
                                    config = camera.get_command(
                                        "AVEnc.SmartH264V2", 1042)
                                except Exception:
                                    config = None
                                if (isinstance(config, list) and config
                                        and isinstance(config[0], dict)):
                                    config = config[0]
                                if (isinstance(config, dict)
                                        and "Ret" not in config):
                                    smart_state = {
                                        "mode": "v2", "config": config,
                                        "plus": bool(plus_ability),
                                        "legacy": bool(legacy_ability)}
                            elif has_v1:
                                self.progress.emit(
                                    "Fetching AVEnc.SmartH264")
                                try:
                                    config = camera.get_command(
                                        "AVEnc.SmartH264", 1042)
                                except Exception:
                                    config = None
                                if (isinstance(config, list) and config
                                        and isinstance(config[0], dict)):
                                    config = config[0]
                                if (isinstance(config, dict)
                                        and "Ret" not in config):
                                    smart_state = {
                                        "mode": "v1", "config": config,
                                        "plus": False,
                                        "legacy": True}
                            encode_smart.append(smart_state)

                    # Some direct IP cameras report DigChannel=1 but do not
                    # implement NetWork.ChnStatus, leaving camera_param as
                    # [None].  Fall back to channel 0 whenever no usable
                    # camera config was returned.
                    if want("camera_param") and not has_valid(camera_param):
                        value = self._camera_config_value(
                            camera, "Camera.Param.[0]", "Camera.Param")
                        if camera_param:
                            camera_param[0] = value
                        else:
                            camera_param.append(value)
                    if want("camera_ex_param") and not has_valid(camera_ex_param):
                        value = self._camera_config_value(
                            camera, "Camera.ParamEx.[0]", "Camera.ParamEx")
                        if camera_ex_param:
                            camera_ex_param[0] = value
                        else:
                            camera_ex_param.append(value)
                    if want("white_light") and not has_valid(white_light):
                        value = self._camera_config_value(
                            camera, "Camera.WhiteLight")
                        if white_light:
                            white_light[0] = value
                        else:
                            white_light.append(value)

                    if want("encode_channels"):
                        payload["encode_channels"] = encode_channels
                    if want("encode_smart"):
                        payload["encode_smart"] = encode_smart
                    if want("encode_ability"):
                        payload["encode_ability"] = encode_ability
                    if want("camera_param"):
                        payload["camera_param"] = camera_param
                    if want("camera_ex_param"):
                        payload["camera_ex_param"] = camera_ex_param
                    if want("white_light"):
                        payload["white_light"] = white_light
                for name, command, code in (
                        ("common", "NetWork.NetCommon", 1042),
                        ("dhcp", "NetWork.NetDHCP", 1042),
                        ("adaptive", "NetWork.IPAdaptive", 1042),
                        ("dns", "NetWork.NetDNS", 1042),
                        ("smartnet", "NetWork.SmartNetAutoConnect", 1042),
                        ("wifi", "NetWork.Wifi", 1042),
                        ("rtsp", "NetWork.RTSP", 1042),
                        ("online_upgrade", "NetWork.OnlineUpgrade", 1042),
                        ("upnp", "NetWork.Upnp", 1042),
                        ("onvif_pwd", "NetWork.OnvifPwdCheckout", 1042),
                        ("pms", "NetWork.PMS", 1042),
                        ("ntp", "NetWork.NetNTP", 1042),
                        ("pubcfg", "NetWork.NetPubCfgDomain", 1042),
                        ("caps", "NetWork.NetCapsDomain", 1042),
                        ("force_dhcp", "NetWork.ForceNetDHCP", 1042),
                        ("disable_xm_server", "NetWork.DisableXmServerConn", 1042),
                        ("nat", "NetWork.Nat", 1042),
                        ("ability", "Ability.FunctionEnable", 1042),
                        ("device_desc", "Ability.DeviceDesc", 1042),
                        ("max_preview", "fVideo.MaxPreviewNum", 1042),
                        ("system_time", "OPTimeQuery", 1452),
                        ("system_timezone", "System.TimeZone", 1042),
                        ("nat_info", "Status.NatInfo", 1042),
                        ("video_out", "fVideo.VideoOut", 1042),
                        ("gui_set", "fVideo.GUISet", 1042),
                        ("vga_resolution", "Ability.VGAResolution", 1042),
                        ("general", "General", 1042),
                        ("storage_info", "StorageInfo", 1020),
                        ("oemcfg", "OEMcfg.Correspondent", 1042),
                        ("uart_comm", "Uart.Comm", 1042),
                        ("uart_ptz", "Uart.PTZ", 1042),
                        ("uart_rs485", "Uart.RS485", 1042),
                        ("com_protocol", "ComProtocol", 1360),
                        ("ptz_protocol", "PTZProtocol", 1360),
                        ("uart_protocol", "UartProtocol", 1360)):
                    read(name, command, command=command, code=code)
                read("languages", "MultiLanguage", command="MultiLanguage", code=1360)
                read("channel_titles", "ChannelTitle",
                     source=lambda: camera.get_channel_titles())
                read("users", "GetAllUser",
                     source=lambda: camera.send(1472, {"Name": "GetAllUser"}))
                read("groups", "GetAllGroup",
                     source=lambda: camera.send(1474, {"Name": "GetAllGroup"}))
                read("authority_list", "GetFullAuthoritylist",
                     source=lambda: camera.send(1470, {"Name": "GetFullAuthoritylist"}))
                read("av_encode", "Simplify.Encode",
                     source=lambda: None if dig_channels else camera.get_command(
                         "Simplify.Encode", 1042))
                payload["login_device_type"] = getattr(camera, "devtype", None)
                self.fetched.emit(payload)
                return
            if action == "set_channel_title":
                camera.channel_title(self._changes.get("titles") or [])
                self.applied.emit({"ChannelTitle": True})
                return
            if action == "apply":
                self.applied.emit(self._apply_general(camera, self._changes))
                return
            if action == "network_config":
                self.applied.emit(self._apply_network_config(camera, self._changes))
                return
            if action == "upgrade":
                filename = self._changes.get("filename") or ""
                if not filename:
                    self.failed.emit("No firmware file selected")
                    return
                result = camera.upgrade(
                    filename,
                    vprint=lambda *args, **kwargs: self.progress.emit(
                        " ".join(str(arg) for arg in args)))
                self.applied.emit({"Upgrade": result})
                return
            if action == "cloud_upgrade_list":
                self.fetched.emit({
                    "version_list": camera.send(2000, {"Name": "OPVersionList"}),
                })
                return
            if action == "cloud_upgrade_apply":
                self.applied.emit({
                    "OPReqVersion": camera.send(
                        2002, {"Name": "OPReqVersion",
                               "OPReqVersion": self._changes.get("version")}),
                })
                return
            if action == "ipc_versions":
                channels = self._changes.get("channels") or []
                results = {}
                total = max(1, len(channels))
                for index, channel in enumerate(channels):
                    if self._cancelled:
                        return
                    try:
                        number = int(channel)
                    except (TypeError, ValueError):
                        continue
                    self.progress.emit(
                        "Reading IPC channel %d (%d/%d)" % (
                            number + 1, index + 1, total))
                    try:
                        reply = self._ipc_info_reply(camera, number)
                    except Exception as error:
                        reply = {"Ret": None, "Error": str(error)}
                    results[number] = reply
                self.fetched.emit({"ipc_versions": results})
                return
            if action == "ipc_cloud_check":
                channels = self._changes.get("channels") or []
                results = {}
                total = max(1, len(channels))
                for index, channel in enumerate(channels):
                    if self._cancelled:
                        return
                    try:
                        number = int(channel)
                    except (TypeError, ValueError):
                        continue
                    self.progress.emit(
                        "Checking cloud firmware for channel %d (%d/%d)" % (
                            number + 1, index + 1, total))
                    self._ipc_timeout(camera)
                    try:
                        reply = camera.send(2250, self._ipc_payload(
                            camera, "OPVersionReq", number))
                    except Exception as error:
                        reply = {"Ret": None, "Error": str(error)}
                    results[number] = {"mode": "2250", "reply": reply}
                self.fetched.emit({"ipc_cloud": results})
                return
            if action == "ipc_cloud_upgrade":
                channel = int(self._changes.get("channel") or 0)
                try:
                    self._ipc_cloud_upgrade(camera, channel)
                except Exception as error:
                    self.failed.emit(
                        "Cloud upgrade failed: %s: %s" % (
                            type(error).__name__, error))
                return
            if action == "ipc_file_upgrade":
                channel = int(self._changes.get("channel") or 0)
                filename = str(self._changes.get("filename") or "")
                if not filename:
                    self.failed.emit("No firmware file selected")
                    return
                if not os.path.isfile(filename):
                    self.failed.emit("Firmware file not found: %s" % filename)
                    return
                try:
                    self.progress.emit("Connecting to NVR for IPC upgrade")
                    self._ipc_file_upgrade(camera, channel, filename)
                except Exception as error:
                    self.failed.emit("IPC upgrade failed: %s: %s" % (
                        type(error).__name__, error))
                return
            if action == "logs":
                end = self._changes.get("end")
                begin = self._changes.get("begin")
                if not end:
                    end = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                if not begin:
                    begin = (datetime.now() - timedelta(days=3)).strftime(
                        "%Y-%m-%d %H:%M:%S")
                logs = query_device_logs(camera, begin, end)
                self.fetched.emit({"logs": {"OPLogQuery": logs}})
                return
            if action == "erase_logs":
                self.applied.emit({"EraseLogs": camera.send(1450, {
                    "Name": "OPLogManager", "OPLogManager": {"Action": "RemoveAll"}})})
                return
            if action == "reset_config":
                self.applied.emit({"OPDefaultConfig": camera.send(1450, {
                    "Name": "OPDefaultConfig",
                    "OPDefaultConfig": self._changes.get("config") or {}})})
                return
            if action == "sync_time":
                self.applied.emit({"SyncTime": camera.set_time()})
                return
            if action == "capabilities":
                self.progress.emit("Fetching SystemFunction")
                try:
                    value = camera.get_command("SystemFunction", 1360)
                except Exception as error:
                    value = {"Error": str(error)}
                self.fetched.emit({"system_function": value})
                return
            if action == "ptz_control":
                command = str(self._changes.get("command") or "").strip()
                if not command:
                    self.failed.emit("No PTZ command selected")
                    return
                def number(name, default):
                    try:
                        return int(self._changes.get(name, default))
                    except (TypeError, ValueError):
                        return default
                channel = number("channel", 0)
                step = number("step", 5)
                preset = number("preset", -1)
                tour = number("tour", 0)

                def send_ptz(preset_value):
                    return camera.set_command("OPPTZControl", {
                        "Command": command,
                        "Parameter": {
                            "AUX": {"Number": 0, "Status": "On"},
                            "Channel": channel,
                            "MenuOpts": "Enter",
                            "POINT": {"bottom": 0, "left": 0, "right": 0,
                                      "top": 0},
                            "Pattern": "SetBegin",
                            "Preset": preset_value,
                            "Step": step,
                            "Tour": tour,
                        },
                    })

                if bool(self._changes.get("pulse")):
                    first = send_ptz(65535)
                    time.sleep(0.25)
                    second = send_ptz(-1)
                    reply = second
                    if not (isinstance(reply, dict)
                            and reply.get("Ret") in camera.OK_CODES):
                        reply = first
                else:
                    reply = send_ptz(preset)
                self.applied.emit({"PTZ": reply})
                return
            if action == "keyboard":
                key = str(self._changes.get("key") or "").strip()
                if not key:
                    self.failed.emit("No keyboard key selected")
                    return
                down = camera.keyDown(key)
                time.sleep(0.2)
                up = camera.keyUp(key)
                self.applied.emit(
                    {"Keyboard": up if isinstance(up, dict) else down})
                return
            if action == "remote_devices":
                try:
                    system = camera.get_system_info()
                except Exception:
                    system = {}
                self.fetched.emit({
                    "system": system,
                    "remote_devices": camera.get_command("NetWork.RemoteDeviceV3", 1042),
                    "channel_titles": self._read_list(camera, "ChannelTitle", 1048),
                    "time_syn": self._read_list(camera, "NetWork.DigTimeSyn", 1042),
                    "decode_param": self._read_list(camera, "Media.DecodeParam", 1042),
                })
                return
            if action == "ipc_channels":
                self.progress.emit("Loading IPC channels")
                try:
                    system = camera.get_system_info()
                except Exception:
                    system = {}
                self.fetched.emit({
                    "system": system,
                    "remote_devices": camera.get_command(
                        "NetWork.RemoteDeviceV3", 1042),
                    "channel_titles": self._read_list(
                        camera, "ChannelTitle", 1048),
                    "chn_status": self._read_list(
                        camera, "NetWork.ChnStatus", 1042),
                })
                return
            if action == "set_remote_devices":
                changes = self._changes
                results = {}

                def set_config(name, data, code):
                    if os.environ.get("XM_IPC_DEBUG"):
                        try:
                            size = len(json.dumps(data, ensure_ascii=False))
                        except (TypeError, ValueError):
                            size = -1
                        _ipc_debug("config set %s code=%s bytes=%s" % (
                            name, code, size))
                    try:
                        return camera.set_command(name, data, code)
                    except Exception as error:
                        return {"Ret": None, "Error": str(error)}

                def set_config_retry(name, data, code):
                    reply = set_config(name, data, code)
                    ret = (reply.get("Ret")
                           if isinstance(reply, dict) else None)
                    if ret is None and not self._cancelled:
                        if self._reconnect_camera(camera):
                            reply = set_config(name, data, code)
                    return reply

                items = changes.get("channel_items")
                map_ret = 100
                if items is not None:
                    for index, entry in items:
                        if self._cancelled:
                            return
                        full_name = "NetWork.RemoteDeviceV3.[%d]" % int(index)
                        reply = set_config(full_name, entry, 1040)
                        ret = (reply.get("Ret")
                               if isinstance(reply, dict) else None)
                        if ret is None:
                            results["RemoteDeviceV3"] = {
                                "Ret": None, "Channel": index}
                            map_ret = None
                            break
                        results[full_name] = reply
                        if ret not in (100, 150, 515):
                            map_ret = ret
                            break
                else:
                    results["RemoteDeviceV3"] = set_config(
                        "NetWork.RemoteDeviceV3",
                        changes.get("channels") or [], 1040)
                    map_reply = results["RemoteDeviceV3"]
                    map_ret = (map_reply.get("Ret")
                               if isinstance(map_reply, dict) else None)
                if map_ret is None:
                    # Many recorders restart the digital-channel manager
                    # right after saving this key and drop the socket.
                    if (self._cancelled
                            or not self._reconnect_camera(camera)):
                        self.applied.emit(results)
                        return
                    try:
                        current = camera.get_command(
                            "NetWork.RemoteDeviceV3", 1042)
                    except Exception:
                        current = None
                    if (isinstance(current, list)
                            and not self._channel_map_matches(
                                changes.get("channels") or [], current)):
                        results["RemoteDeviceV3"] = {
                            "Ret": 108,
                            "Error": "channel map did not persist",
                        }
                        results["Verify"] = current
                        self.applied.emit(results)
                        return
                elif map_ret not in (100, 150, 515):
                    self.applied.emit(results)
                    return
                if changes.get("titles") is not None:
                    results["ChannelTitle"] = set_config_retry(
                        "ChannelTitle", changes["titles"], 1046)
                if changes.get("time_syn") is not None:
                    results["NetWork.DigTimeSyn"] = set_config_retry(
                        "NetWork.DigTimeSyn", changes["time_syn"], 1040)
                if changes.get("decode_param") is not None:
                    results["Media.DecodeParam"] = set_config_retry(
                        "Media.DecodeParam", changes["decode_param"], 1040)
                try:
                    results["Verify"] = camera.get_command(
                        "NetWork.RemoteDeviceV3", 1042)
                except Exception as error:
                    results["Verify"] = {"Ret": None, "Error": str(error)}
                self.applied.emit(results)
                return
            if action == "wifi_scan":
                self.fetched.emit({
                    "wifi_scan": camera.get_command("WifiAP", 1020)})
                return
            if action == "dig_set_ip":
                reply = camera.send(1652, self._changes.get("payload") or {})
                self.applied.emit({"OPDIGSetIP": reply})
                return
            if action == "snapshot":
                channel = int(self._changes.get("channel") or 0)
                self.fetched.emit({"snapshot": camera.snapshot(channel=channel)})
                return
            if action == "local_search":
                protocol = str(self._changes.get("protocol") or "NETIP").upper()
                if protocol == "ONVIF":
                    reply = camera.send(1634, {
                        "Name": "NetLocalSearch",
                        "OPLocalSearch": {"SearchProtocol": "ONVIF"}})
                else:
                    reply = camera.get_command("NetLocalSearch", 1634)
                devices = reply.get("OPLocalSearch", reply.get("NetLocalSearch", [])) \
                    if isinstance(reply, dict) else reply
                self.fetched.emit({"local_search": devices})
                return
            if action == "users_info":
                self.fetched.emit({
                    "users": camera.send(1472, {"Name": "GetAllUser"}),
                    "groups": camera.send(1474, {"Name": "GetAllGroup"}),
                    "authority_list": camera.send(
                        1470, {"Name": "GetFullAuthoritylist"})})
                return
            if action in ("user_add", "user_modify", "user_delete", "user_password",
                          "group_add", "group_modify", "group_delete"):
                values = self._changes.get("values") or {}
                if action == "user_delete":
                    reply = camera.send(1486, {"Name": values.get("name")})
                elif action == "user_password":
                    reply = camera.send(1488, {
                        "EncryptType": "MD5",
                        "UserName": values.get("name"),
                        "PassWord": sofia_hash(values.get("old") or ""),
                        "NewPassWord": sofia_hash(values.get("new") or "")})
                elif action == "group_delete":
                    reply = camera.send(1480, {"Name": values.get("name")})
                elif action in ("group_add", "group_modify"):
                    group = {
                        "Name": values.get("name"),
                        "Memo": values.get("memo") or "",
                        "AuthorityList": values.get("authority") or [],
                    }
                    if action == "group_add":
                        reply = camera.send(1476, {"Name": "AddGroup", "Group": group})
                    else:
                        reply = camera.send(1478, {
                            "Name": "ModifyGroup", "Group": group,
                            "GroupName": self._changes.get("original")
                            or values.get("name")})
                else:
                    user = dict(self._changes.get("user") or {})
                    user.update({
                        "Name": values.get("name"),
                        "Group": values.get("group"),
                        "Memo": values.get("memo") or "",
                        "Sharable": bool(values.get("sharable")),
                        "AuthorityList": values.get("authority")
                        or user.get("AuthorityList") or [],
                    })
                    if action == "user_add":
                        user["Password"] = sofia_hash(
                            values.get("password") or "")
                        user["Reserved"] = False
                        reply = camera.send(1482, {
                            "Name": "AddUser", "EncryptType": "MD5",
                            "User": user})
                    else:
                        reply = camera.send(1484, {
                            "Name": "ModifyUser", "User": user,
                            "UserName": self._changes.get("original")
                            or values.get("name")})
                results = {action: reply}
                if isinstance(reply, dict) and reply.get("Ret") == 100:
                    try:
                        results["users"] = camera.send(1472, {"Name": "GetAllUser"})
                        results["groups"] = camera.send(1474, {"Name": "GetAllGroup"})
                    except Exception:
                        pass
                self.applied.emit(results)
                return
            if action == "config_export":
                self.applied.emit({
                    "config_export": camera.send(1542, {"Name": "GetConfig"})})
                return
            if action == "config_import":
                data = self._changes.get("data") or b""
                if isinstance(data, str):
                    data = base64.b64decode(data)
                data = bytes(data)
                reply = camera.set_command(
                    "OPSystemUpgrade", {"Action": "Start", "Type": "Config"}, 0x5F0)
                if not isinstance(reply, dict) or reply.get("Ret") not in camera.OK_CODES:
                    self.applied.emit({"config_import": reply})
                    return
                packetsize = 0x8000
                blocknum = 0
                rcvd = bytearray()
                for offset in range(0, len(data), packetsize):
                    chunk = data[offset:offset + packetsize]
                    header = struct.pack("BB2xII2xHI", 255, 0, camera.session,
                                         blocknum, 0x5F2, len(chunk))
                    camera.socket_send(header + chunk)
                    blocknum += 1
                    self.progress.emit("Importing config %d%%" % int(
                        min(offset + len(chunk), len(data)) * 100 / max(1, len(data))))
                    reply, rcvd = camera.recv_json(rcvd)
                    if reply and reply.get("Ret") != 100:
                        self.applied.emit({"config_import": reply})
                        return
                end = struct.pack("BB2xIIxBHI", 255, 0, camera.session, blocknum, 1,
                                  0x05F2, 0)
                camera.socket_send(end)
                final = None
                try:
                    final, rcvd = camera.recv_json(rcvd)
                except Exception:
                    final = None
                self.applied.emit({"config_import": final or {"Ret": 100}})
                return
            if action == "storage_info":
                self.fetched.emit({
                    "storage_info": camera.get_command("StorageInfo", 1020)})
                return
            if action == "storage_action":
                result = camera.send(1460, {
                    "Name": "OPStorageManager",
                    "OPStorageManager": self._changes.get("payload") or {}})
                results = {"OPStorageManager": result}
                if isinstance(result, dict) and result.get("Ret") == 100:
                    try:
                        results["storage_info"] = camera.get_command("StorageInfo", 1020)
                    except Exception:
                        pass
                self.applied.emit(results)
                return
            if action == "reboot":
                camera.reboot()
                self.applied.emit({"Reboot": {"Ret": 100}})
                return
            self.failed.emit("Unknown action: %s" % action)
        except Exception as error:
            if not self._cancelled:
                self.failed.emit("%s: %s" % (type(error).__name__, error))
        finally:
            if camera is not None:
                try:
                    camera.close()
                except Exception:
                    pass

    @staticmethod
    def _read_list(camera, command, code):
        try:
            reply = camera.get_command(command, code)
        except Exception:
            return []
        if isinstance(reply, list):
            return reply
        if isinstance(reply, dict):
            for value in reply.values():
                if isinstance(value, list):
                    return value
        return []

    @staticmethod
    def _read_encode(camera, command):
        try:
            reply = camera.get_command(command, 1042)
        except Exception:
            return None
        if isinstance(reply, list):
            return reply
        if isinstance(reply, dict) and "Ret" not in reply:
            for value in reply.values():
                if isinstance(value, list):
                    return value
        return None

    def _apply_network_config(self, camera, changes):
        results = {}
        dns = changes.get("dns")
        if dns:
            results["NetWork.NetDNS"] = camera.set_command("NetWork.NetDNS", dns, 1040)
        dhcp = changes.get("dhcp")
        if dhcp:
            results["NetWork.NetDHCP"] = camera.set_command("NetWork.NetDHCP", dhcp, 1040)
        adaptive = changes.get("adaptive")
        if adaptive:
            results["NetWork.IPAdaptive"] = camera.set_command(
                "NetWork.IPAdaptive", adaptive, 1040)
        smartnet = changes.get("smartnet")
        if smartnet:
            results["NetWork.SmartNetAutoConnect"] = camera.set_command(
                "NetWork.SmartNetAutoConnect", smartnet, 1040)
        wifi = changes.get("wifi")
        if wifi:
            results["NetWork.Wifi"] = camera.set_command("NetWork.Wifi", wifi, 1040)
        rtsp = changes.get("rtsp")
        if rtsp:
            results["NetWork.RTSP"] = camera.set_command("NetWork.RTSP", rtsp, 1040)
        upgrade = changes.get("upgrade")
        if upgrade:
            results["NetWork.OnlineUpgrade"] = camera.set_command(
                "NetWork.OnlineUpgrade", upgrade, 1040)
        for key, command in (
                ("upnp", "NetWork.Upnp"),
                ("onvif_pwd", "NetWork.OnvifPwdCheckout"),
                ("pms", "NetWork.PMS"),
                ("ntp", "NetWork.NetNTP"),
                ("pubcfg", "NetWork.NetPubCfgDomain"),
                ("caps", "NetWork.NetCapsDomain"),
                ("force_dhcp", "NetWork.ForceNetDHCP"),
                ("disable_xm_server", "NetWork.DisableXmServerConn"),
                ("nat", "NetWork.Nat")):
            data = changes.get(key)
            if data:
                results[command] = camera.set_command(command, data, 1040)
        oemcfg = changes.get("oemcfg")
        if oemcfg:
            results["OEMcfg.Correspondent"] = camera.set_command(
                "OEMcfg.Correspondent", oemcfg, 1040)
        project = changes.get("project_mode")
        if project is not None:
            general = camera.get_command("General", 1042)
            if not isinstance(general, dict):
                general = {}
            general["ProjectMode"] = {"Enable": bool(project)}
            results["General"] = camera.set_command("General", general, 1040)
        return results

    def _apply_general(self, camera, changes):
        results = {}
        values = changes.get("values") or {}
        maintain = changes.get("maintain")
        if values or maintain:
            general = camera.get_command("General", 1042)
            if not isinstance(general, dict):
                general = {}
            keys = changes.get("keys") or {}
            location = general.get("Location")
            location = dict(location) if isinstance(location, dict) else {}
            for field, value in values.items():
                if value in (None, ""):
                    continue
                key = keys.get(field) or SYSTEM_GENERAL_KEYS.get(field, (field,))[0]
                if key in location:
                    location[key] = value
                else:
                    general[key] = value
            if location:
                general["Location"] = location
            if maintain:
                current = general.get("AutoMaintain")
                current = dict(current) if isinstance(current, dict) else {}
                current.update(maintain)
                general["AutoMaintain"] = current
            results["General"] = camera.set_command("General", general, 1040)
        timezone = changes.get("timezone")
        if timezone:
            results["System.TimeZone"] = camera.set_command(
                "System.TimeZone", timezone, 1040)
        set_time = changes.get("set_time")
        if set_time:
            when = None
            try:
                when = datetime.strptime(
                    str(set_time), "%Y-%m-%d %H:%M:%S")
            except ValueError:
                pass
            if when is None:
                results["SetTime"] = {"Ret": 101, "Tip": "Invalid time"}
            else:
                results["SetTime"] = camera.set_time(when)
        device_desc = changes.get("device_desc")
        if device_desc:
            results["Ability.DeviceDesc"] = camera.set_command(
                "Ability.DeviceDesc", device_desc, 1040)
        preview_num = changes.get("preview_num")
        if preview_num is not None:
            reply = camera.set_command(
                "fVideo.MaxPreviewNum", {"PreviewNum": preview_num}, 1040)
            if reply is None:
                time.sleep(2)
                try:
                    current = camera.get_command("fVideo.MaxPreviewNum", 1042)
                except Exception:
                    current = None
                if isinstance(current, dict) and current.get("PreviewNum") == preview_num:
                    reply = {"Ret": 100, "Confirmed": True}
            results["fVideo.MaxPreviewNum"] = reply
        video_out = changes.get("video_out")
        if video_out:
            results["fVideo.VideoOut"] = camera.set_command(
                "fVideo.VideoOut", video_out, 1040)
        gui_set = changes.get("gui_set")
        if gui_set:
            results["fVideo.GUISet"] = camera.set_command(
                "fVideo.GUISet", gui_set, 1040)
        ability = changes.get("ability")
        if ability:
            results["Ability.FunctionEnable"] = camera.set_command(
                "Ability.FunctionEnable", ability, 1040)
        encode_channels = changes.get("encode_channels")
        if encode_channels:
            total = len(encode_channels)
            for index, (chn, entry) in enumerate(encode_channels, 1):
                self.progress.emit("Applying encode channel %d (%d/%d)" % (
                    chn + 1, index, total))
                command = "NetUse.DigitalEncode.[%d]" % chn
                results[command] = camera.set_command(command, entry, 1040)
        encode_smart = changes.get("encode_smart")
        if encode_smart:
            for chn, mode, config in encode_smart:
                if mode == "v2":
                    command = "AVEnc.SmartH264V2.[%d]" % chn
                else:
                    command = "AVEnc.SmartH264.[%d]" % chn
                results[command] = camera.set_command(command, config, 1040)
        av_encode = changes.get("av_encode")
        if av_encode is not None:
            results["Simplify.Encode"] = camera.set_command(
                "Simplify.Encode", av_encode, 1040)
        camera_param = changes.get("camera_param")
        if camera_param:
            total = len(camera_param)
            for index, (chn, config) in enumerate(camera_param, 1):
                self.progress.emit("Applying camera channel %d (%d/%d)" % (
                    chn + 1, index, total))
                command = "Camera.Param.[%d]" % chn
                results[command] = camera.set_command(command, config, 1040)
        camera_ex_param = changes.get("camera_ex_param")
        if camera_ex_param:
            total = len(camera_ex_param)
            for index, (chn, config) in enumerate(camera_ex_param, 1):
                self.progress.emit("Applying camera extras %d (%d/%d)" % (
                    chn + 1, index, total))
                command = "Camera.ParamEx.[%d]" % chn
                results[command] = camera.set_command(command, config, 1040)
        white_light = changes.get("white_light")
        if white_light:
            total = len(white_light)
            for index, (command, config) in enumerate(white_light, 1):
                self.progress.emit("Applying white light %d/%d" % (
                    index, total))
                results[command] = camera.set_command(command, config, 1040)
        for key, command in (("uart_comm", "Uart.Comm"), ("uart_ptz", "Uart.PTZ"),
                             ("uart_rs485", "Uart.RS485")):
            data = changes.get(key)
            if data:
                results[command] = camera.set_command(command, data, 1040)
        return results


class MjpegDecoder(QObject):
    """Decode a raw H.264/H.265/... elementary stream into JPEG frames.

    The netip media stream is piped through ffmpeg, which autodetects the
    codec, so any codec it supports works.  Complete JPEG frames are
    emitted from the reader thread as raw bytes.
    """

    CODEC_FORMATS = {"h264": "h264", "h265": "hevc", "mpeg4": "m4v", "jpeg": "mjpeg"}
    OUTPUT_SCALE = 1280
    frame_ready = Signal(int, bytes)
    failed = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._process = None
        self._reader = None
        self._lock = threading.Lock()
        self._stopped = False
        self.generation = 0
        self.codec = None

    @staticmethod
    def available():
        return FFMPEG_BINARY is not None

    def start(self, codec=None):
        self._stopped = False
        self.codec = codec
        command = [FFMPEG_BINARY, "-hide_banner", "-loglevel", "error",
                   "-analyzeduration", "300000", "-flags", "low_delay"]
        input_format = self.CODEC_FORMATS.get(codec or "")
        if input_format:
            command += ["-f", input_format]
        command += ["-i", "pipe:0"]
        if self.OUTPUT_SCALE:
            command += ["-vf", "scale='min(%d,iw)':-2" % self.OUTPUT_SCALE]
        command += ["-f", "mjpeg", "-q:v", "5", "pipe:1"]
        try:
            self._process = subprocess.Popen(
                command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                stderr=subprocess.PIPE)
        except OSError as error:
            self._stopped = True
            self.failed.emit("ffmpeg: %s" % error)
            return False
        self._reader = threading.Thread(
            target=self._read_frames, args=(self.generation,), daemon=True)
        self._reader.start()
        return True

    def push_jpeg(self, data):
        self.frame_ready.emit(self.generation, bytes(data))

    def feed(self, data, codec=None):
        if self._stopped:
            return
        if self._process is None and not self.start(codec):
            return
        process = self._process
        if process is None or process.stdin is None:
            return
        try:
            with self._lock:
                process.stdin.write(data)
                process.stdin.flush()
        except (BrokenPipeError, OSError):
            self._stopped = True
            self.failed.emit("ffmpeg pipe closed")

    def _read_frames(self, generation):
        process = self._process
        buffer = bytearray()
        while True:
            try:
                chunk = process.stdout.read(65536)
            except OSError:
                break
            if not chunk:
                break
            buffer.extend(chunk)
            while True:
                start = buffer.find(b"\xff\xd8")
                if start < 0:
                    break
                end = buffer.find(b"\xff\xd9", start + 2)
                if end < 0:
                    if start > 0:
                        del buffer[:start]
                    break
                self.frame_ready.emit(generation, bytes(buffer[start:end + 2]))
                del buffer[:end + 2]
        if not self._stopped:
            message = ""
            if process.stderr is not None:
                try:
                    message = process.stderr.read().decode("utf-8", "replace").strip()
                except OSError:
                    message = ""
            lines = message.splitlines()
            self.failed.emit(lines[-1] if lines else "ffmpeg stream ended")

    def stop(self):
        self._stopped = True
        process = self._process
        self._process = None
        if process is not None:
            try:
                if process.stdin is not None:
                    process.stdin.close()
            except OSError:
                pass
            try:
                process.terminate()
            except OSError:
                pass
            try:
                process.wait(timeout=5)
            except Exception:
                try:
                    process.kill()
                except OSError:
                    pass
        reader = self._reader
        self._reader = None
        if reader is not None and reader.is_alive():
            reader.join(timeout=3)

    def reset(self):
        self._stopped = False
        self._process = None
        self._reader = None
        self.codec = None

    def restart(self):
        self.stop()
        self.generation += 1
        self.reset()


class NetipSessionThread(QThread):
    """Persistent NETIP session that notices when the connection drops.

    Keeps one socket open and sends the protocol keepalive on schedule.  When
    the socket dies (device rebooted, IP changed, cable pulled, WiFi lost) the
    keepalive fails and ``lost`` is emitted so the UI can drop the connected
    state instead of pretending to be connected forever.
    """

    lost = Signal(str)
    ready = Signal(str)

    def __init__(self, address, username, password, cloud_id="", rps=True,
                 port=34567, interval=5.0, no_md5=False, parent=None):
        super().__init__(parent)
        self._address = address
        self._username = username
        self._password = password
        self._no_md5 = bool(no_md5)
        self._cloud_id = cloud_id or ""
        self._rps = bool(rps)
        self._port = int(port or 34567)
        self._interval = max(3.0, float(interval))
        self._stop = False
        self._camera = None

    def stop(self):
        self._stop = True
        camera = self._camera
        if camera is not None:
            try:
                if camera.socket is not None:
                    camera.socket.shutdown(socket.SHUT_RDWR)
            except Exception:
                pass

    def run(self):
        camera = None
        try:
            address = self._cloud_id or self._address
            camera = DVRIPCam(address, user=self._username,
                              password=self._password, port=self._port)
            if self._no_md5:
                camera.hash_pass = self._password
            if self._cloud_id:
                load_cloud_patch()
                if self._rps:
                    os.environ["RPS"] = "1"
                else:
                    os.environ.pop("RPS", None)
                camera._cloud_device = True
            elif not tcp_reachable(self._address, self._port):
                self.lost.emit("Cannot connect to %s:%s (unreachable)" % (
                    self._address, self._port))
                return
            camera.connect(timeout=8.0)
            if self._stop:
                return
            if not camera.login():
                self.lost.emit(login_failure_text(camera))
                return
            self._camera = camera
            try:
                camera.alive.cancel()
            except Exception:
                pass
            self.ready.emit(self._cloud_id or self._address)
            while not self._stop:
                deadline = time.monotonic() + self._interval
                while not self._stop and time.monotonic() < deadline:
                    time.sleep(0.2)
                if self._stop:
                    break
                try:
                    reply = camera.send(1006, {
                        "Name": "KeepAlive",
                        "SessionID": "0x%08X" % camera.session})
                except Exception as error:
                    if not self._stop:
                        self.lost.emit("Connection lost: %s" % (error,))
                    return
                if self._stop:
                    break
                if (not isinstance(reply, dict)
                        or reply.get("Ret") not in camera.OK_CODES):
                    self.lost.emit("Connection lost (no keepalive reply)")
                    return
        except Exception as error:
            if not self._stop:
                self.lost.emit("%s: %s" % (type(error).__name__, error))
        finally:
            self._camera = None
            if camera is not None:
                try:
                    camera.close()
                except Exception:
                    pass


class PtzHoldThread(QThread):
    """Repeat a PTZ command while a control button is held."""

    failed = Signal(str)

    def __init__(self, address, username, password, command, channel=0,
                 step=5, cloud_id="", rps=True, port=34567, interval=0.4,
                 no_md5=False, parent=None):
        super().__init__(parent)
        self._address = address
        self._username = username
        self._password = password
        self._command = command
        self._channel = int(channel)
        self._step = int(step)
        self._cloud_id = cloud_id or ""
        self._rps = bool(rps)
        self._port = int(port or 34567)
        self._interval = max(0.1, float(interval))
        self._no_md5 = bool(no_md5)
        self._stop = False
        self._camera = None

    def stop(self):
        self._stop = True

    def _send(self, camera, preset):
        reply = camera.set_command("OPPTZControl", {
            "Command": self._command,
            "Parameter": {
                "AUX": {"Number": 0, "Status": "On"},
                "Channel": self._channel,
                "MenuOpts": "Enter",
                "POINT": {"bottom": 0, "left": 0, "right": 0, "top": 0},
                "Pattern": "SetBegin",
                "Preset": preset,
                "Step": self._step,
                "Tour": 0,
            },
        })
        if not (isinstance(reply, dict)
                and reply.get("Ret") in camera.OK_CODES):
            ret = reply.get("Ret") if isinstance(reply, dict) else None
            raise RuntimeError("PTZ failed: Ret=%s" % ret)

    def run(self):
        camera = None
        started = False
        started_at = 0.0
        try:
            address = self._cloud_id or self._address
            camera = DVRIPCam(address, user=self._username,
                              password=self._password, port=self._port)
            if self._no_md5:
                camera.hash_pass = self._password
            if self._cloud_id:
                load_cloud_patch()
                if self._rps:
                    os.environ["RPS"] = "1"
                else:
                    os.environ.pop("RPS", None)
                camera._cloud_device = True
            elif not tcp_reachable(self._address, self._port):
                self.failed.emit("Cannot connect to %s:%s (unreachable)" % (
                    self._address, self._port))
                return
            camera.connect(timeout=8.0)
            if not camera.login():
                self.failed.emit(login_failure_text(camera))
                return
            self._camera = camera
            try:
                camera.alive.cancel()
            except Exception:
                pass
            self._send(camera, 65535)
            started = True
            started_at = time.monotonic()
            while not self._stop:
                deadline = time.monotonic() + self._interval
                while not self._stop and time.monotonic() < deadline:
                    time.sleep(0.02)
                if self._stop:
                    break
                self._send(camera, 65535)
        except Exception as error:
            if not self._stop:
                self.failed.emit(str(error))
        finally:
            if started and camera is not None:
                if self._stop and time.monotonic() - started_at < 0.2:
                    time.sleep(0.2)
                try:
                    self._send(camera, -1)
                except Exception:
                    pass
            self._camera = None
            if camera is not None:
                try:
                    camera.close()
                except Exception:
                    pass


def alarm_event_from_payload(payload, source=""):
    if not isinstance(payload, dict):
        return None
    info = payload.get("AlarmInfo")
    if isinstance(info, list) and info:
        info = info[0]
    event = dict(info) if isinstance(info, dict) else {}
    for key in ("Channel", "Event", "Status", "ObjectType",
                "StartTime", "RegionId"):
        if key in payload and key not in event:
            event[key] = payload[key]
    if event:
        bus = query_log_bus()
        if bus is not None:
            header = "← 1504 AlarmInfo"
            if source:
                header += " [%s]" % source
            bus.add(header, event)
    return event or None


class NetipAlarmThread(QThread):
    """Second NETIP session listening for 1504 alarm pushes."""

    event = Signal(dict)
    failed = Signal(str)

    def __init__(self, address, username, password, cloud_id="", rps=True,
                 port=34567, no_md5=False, parent=None):
        super().__init__(parent)
        self._address = address
        self._username = username
        self._password = password
        self._cloud_id = cloud_id or ""
        self._rps = bool(rps)
        self._port = int(port or 34567)
        self._no_md5 = bool(no_md5)
        self._stop = False
        self._camera = None

    def stop(self):
        self._stop = True
        camera = self._camera
        if camera is not None:
            try:
                if camera.socket is not None:
                    camera.socket.shutdown(socket.SHUT_RDWR)
            except Exception:
                pass

    def _emit_event(self, payload):
        event = alarm_event_from_payload(payload, "control")
        if event:
            self.event.emit(event)

    def run(self):
        camera = None
        try:
            address = self._cloud_id or self._address
            camera = DVRIPCam(address, user=self._username,
                              password=self._password, port=self._port)
            if self._no_md5:
                camera.hash_pass = self._password
            if self._cloud_id:
                load_cloud_patch()
                if self._rps:
                    os.environ["RPS"] = "1"
                else:
                    os.environ.pop("RPS", None)
                camera._cloud_device = True
            elif not tcp_reachable(self._address, self._port):
                self.failed.emit("Cannot connect to %s:%s (unreachable)" % (
                    self._address, self._port))
                return
            camera.connect(timeout=8.0)
            if self._stop:
                return
            if not camera.login():
                self.failed.emit(login_failure_text(camera))
                return
            self._camera = camera
            try:
                camera.alive.cancel()
            except Exception:
                pass
            reply = camera.send(1500, {
                "Name": "",
                "SessionID": "0x%08X" % camera.session,
            })
            if not (isinstance(reply, dict)
                    and reply.get("Ret") in camera.OK_CODES):
                self.failed.emit("Alarm listener was rejected")
                return
            camera.socket.settimeout(0.5)
            last_keepalive = time.monotonic()
            keep_interval = max(
                10.0, float(getattr(camera, "alive_time", 20) or 20) - 2.0)
            while not self._stop:
                try:
                    header = camera.socket_recv(20)
                except Exception:
                    header = None
                if self._stop:
                    break
                if not header:
                    if time.monotonic() - last_keepalive >= keep_interval:
                        camera.socket.settimeout(3.0)
                        try:
                            reply = camera.send(1006, {
                                "Name": "KeepAlive",
                                "SessionID": "0x%08X" % camera.session,
                            })
                        finally:
                            try:
                                camera.socket.settimeout(0.5)
                            except OSError:
                                pass
                        if not (isinstance(reply, dict)
                                and reply.get("Ret") in camera.OK_CODES):
                            if not self._stop:
                                self.failed.emit("Alarm keepalive failed")
                            break
                        last_keepalive = time.monotonic()
                    continue
                if len(header) < 20:
                    break
                try:
                    _head, _version, _session, _seq, msgid, length = (
                        struct.unpack("BB2xII2xHI", header))
                except struct.error:
                    break
                if length > (4 << 20):
                    break
                camera.socket.settimeout(3.0)
                try:
                    payload = camera.receive_json(length, msgid)
                finally:
                    try:
                        camera.socket.settimeout(0.5)
                    except OSError:
                        pass
                if msgid == 1504 and isinstance(payload, dict):
                    self._emit_event(payload)
        except Exception as error:
            if not self._stop:
                self.failed.emit(str(error))
        finally:
            self._camera = None
            if camera is not None:
                try:
                    camera.close()
                except Exception:
                    pass


def build_playback_payload(action, channel, stream_type, mode, filename,
                           begin, end, value=0):
    """Build the flat/nested OPPlayBack body used by playback and downloads."""
    mode = "ByTime" if str(mode or "").lower() == "bytime" else "ByName"
    if mode == "ByTime":
        filename = ""
    params = {
        "PlayMode": mode,
        "StreamType": stream_type,
        "Value": value,
        "TransMode": "TCP",
        "Channel": int(channel),
        "StartTime": begin,
        "BeginTime": begin,
        "EndTime": end,
    }
    if filename:
        params["FileName"] = filename
    body = {
        "Action": action,
        "Channel": int(channel),
        "StreamType": stream_type,
        "PlayMode": mode,
        "Value": value,
        "TransMode": "TCP",
        "Parameter": params,
        "StartTime": begin,
        "BeginTime": begin,
        "EndTime": end,
    }
    if filename:
        body["FileName"] = filename
    return {"Name": "OPPlayBack", "OPPlayBack": body}


class NetipVideoThread(QThread):
    status = Signal(str)
    stats = Signal(str)
    failed = Signal(str)
    keyframe = Signal()
    alarm = Signal(dict)
    playback_started = Signal()
    playback_finished = Signal()
    playback_progress = Signal(int, int)
    MEDIA_TYPES = {0: "jpeg", 1: "mpeg4", 2: "h264", 3: "h265"}

    def __init__(self, address, username, password, sink, cloud_id="", rps=True,
                 port=34567, stream="Main", channel=0, parent=None,
                 audio_sink=None, no_md5=False, playback=None):
        super().__init__(parent)
        self._address = address
        self._username = username
        self._password = password
        self._no_md5 = bool(no_md5)
        self._sink = sink
        self._audio_sink = audio_sink
        self._cloud_id = cloud_id or ""
        self._rps = bool(rps)
        self._port = int(port or 34567)
        self._stream = stream
        self._channel = int(channel)
        self._camera = None
        self._stop = False
        self._read_errors = 0
        self._empty_reads = 0
        self._pending = None
        self._pending_lock = threading.Lock()
        self._recv_buf = bytearray()
        self._last_seq = None
        self._packet_seq = None
        self._resync = False
        self._alarm_gap = False
        self._socket_closed = False
        self._need_keyframe = True
        self._win_start = 0.0
        self._win_frames = 0
        self._win_bytes = 0
        self._playback = dict(playback) if isinstance(playback, dict) else None
        self._media_msgid = 1422 if self._playback is not None else 1412
        self._playback_codec = str(
            (self._playback or {}).get("codec") or "h264")
        try:
            self._playback_total = int(
                (self._playback or {}).get("size") or 0)
        except (TypeError, ValueError):
            self._playback_total = 0
        self._playback_bytes = 0
        self._playback_mark = 0.0
        self._playback_done = False
        self._playback_started = False
        self._paused = False
        self._control_error = None
        self._speed_request = None
        self._speed_lock = threading.Lock()

    def switch(self, stream, channel):
        with self._pending_lock:
            self._pending = (stream, channel)
        self.status.emit("Switching to %s channel %d ..." % (stream, int(channel) + 1))

    def _take_pending(self):
        with self._pending_lock:
            pending = self._pending
            self._pending = None
        return pending

    @staticmethod
    def _params(stream, channel):
        return {
            "Channel": int(channel),
            "CombinMode": "NONE",
            "StreamType": stream,
            "TransMode": "TCP",
        }

    def _switch_stream(self, camera, stream, channel):
        """Stop the old channel and start the new one on a fresh session.

        The device keeps streaming the old channel (and keeps the claim
        locked) if we merely send Start again, so both streams would get
        mixed.  Stop halts it, then a new session gives a fresh keyframe.
        """
        try:
            camera.send(
                1410,
                {
                    "Name": "OPMonitor",
                    "SessionID": "0x%08X" % camera.session,
                    "OPMonitor": {"Action": "Stop",
                                  "Parameter": self._params(self._stream, self._channel)},
                },
                wait_response=False,
            )
        except Exception:
            pass
        try:
            camera.close()
        except Exception:
            pass
        camera = self._open_camera()
        self._camera = camera
        self._claim_and_start(camera, stream, channel)
        self._stream = stream
        self._channel = int(channel)
        self._empty_reads = 0
        self._last_seq = None
        self._resync = False
        self._alarm_gap = False
        self._need_keyframe = True
        self._win_start = 0.0
        self._win_frames = 0
        self._win_bytes = 0
        self._recv_buf.clear()
        self.status.emit("Streaming %s channel %d from %s" % (
            stream, int(channel) + 1, self._cloud_id or self._address))
        return camera

    def stop(self):
        self._stop = True
        self._paused = False
        camera = self._camera
        if camera is not None:
            try:
                camera.close()
            except Exception:
                pass

    def set_paused(self, paused):
        self._paused = bool(paused)

    def set_speed(self, rate):
        try:
            rate = float(rate)
        except (TypeError, ValueError):
            return
        if rate <= 0:
            return
        with self._speed_lock:
            self._speed_request = rate

    def _take_speed_request(self):
        with self._speed_lock:
            rate = self._speed_request
            self._speed_request = None
        return rate

    @staticmethod
    def _speed_action(rate):
        # The device's speed table is an interval table: lower values are
        # faster.  Prefer a slightly faster server rate so the local player
        # never starves; the bounded queue supplies natural backpressure.
        if rate > 1.0:
            if rate <= 2.0:
                level = 2
            elif rate <= 4.0:
                level = 3
            else:
                level = 4
            return "Fast", level
        if rate < 1.0:
            if rate >= 0.5:
                level = 1
            else:
                level = 2
            return "Slow", level
        return "Fast", 5

    def _apply_speed_request(self, camera):
        rate = self._take_speed_request()
        if rate is None or self._playback is None:
            return
        action, level = self._speed_action(rate)
        payload = self._playback_payload(action)
        playback = payload.get("OPPlayBack")
        if isinstance(playback, dict):
            playback["Value"] = level
            parameter = playback.get("Parameter")
            if isinstance(parameter, dict):
                parameter["Value"] = level
        try:
            self._release_camera_busy(camera)
            camera.send(1420, payload, wait_response=False)
            self._release_camera_busy(camera)
        except Exception:
            pass

    def _open_camera(self):
        address = self._cloud_id or self._address
        camera = DVRIPCam(address, user=self._username,
                          password=self._password, port=self._port)
        self._camera = camera
        if self._no_md5:
            camera.hash_pass = self._password
        if self._cloud_id:
            load_cloud_patch()
            if self._rps:
                os.environ["RPS"] = "1"
            else:
                os.environ.pop("RPS", None)
            camera._cloud_device = True
        elif not tcp_reachable(self._address, self._port):
            raise RuntimeError("Cannot connect to %s:%s (unreachable)" % (
                self._address, self._port))
        camera.connect(timeout=8.0)
        if not camera.login():
            raise RuntimeError(login_failure_text(camera))
        camera.timeout = 5
        return camera

    def _claim_and_start(self, camera, stream, channel):
        params = self._params(stream, channel)
        reply = camera.set_command(
            "OPMonitor", {"Action": "Claim", "Parameter": params})
        ret = reply.get("Ret") if isinstance(reply, dict) else reply
        if ret not in camera.OK_CODES:
            raise RuntimeError("OPMonitor claim failed: Ret=%s (%s)" % (
                ret, RESULT_CODES.get(ret, "unknown")))
        camera.send(
            1410,
            {
                "Name": "OPMonitor",
                "SessionID": "0x%08X" % camera.session,
                "OPMonitor": {"Action": "Start", "Parameter": params},
            },
            wait_response=False,
        )
        try:
            camera.socket.settimeout(0.25)
        except (AttributeError, OSError):
            pass

    def _playback_payload(self, action):
        playback = self._playback or {}
        filename = str(playback.get("filename") or "")
        mode = str(playback.get("mode") or "").strip()
        if mode.lower() not in ("byname", "bytime"):
            mode = "ByName" if filename else "ByTime"
        stream_type = (
            1 if str(playback.get("stream") or "Main").lower() == "sub"
            else 0)
        return build_playback_payload(
            action, self._channel, stream_type, mode, filename,
            str(playback.get("begin") or ""),
            str(playback.get("end") or ""))

    def _claim_and_start_playback(self, camera):
        reply = camera.send(1424, self._playback_payload("Claim"))
        self._release_camera_busy(camera)
        ret = reply.get("Ret") if isinstance(reply, dict) else reply
        if isinstance(ret, int) and ret not in camera.OK_CODES:
            raise RuntimeError("OPPlayBack claim failed: Ret=%s (%s)" % (
                ret, RESULT_CODES.get(ret, "unknown")))
        camera.send(
            1420, self._playback_payload("Start"), wait_response=False)
        # dvrip's send() keeps its busy lock when no response is awaited.
        self._release_camera_busy(camera)
        try:
            camera.socket.settimeout(0.25)
        except (AttributeError, OSError):
            pass

    @staticmethod
    def _release_camera_busy(camera):
        try:
            camera.busy.release()
        except (AttributeError, RuntimeError):
            pass

    def _stop_playback(self, camera):
        try:
            self._release_camera_busy(camera)
            camera.send(
                1420, self._playback_payload("Stop"), wait_response=False)
            self._release_camera_busy(camera)
        except Exception:
            pass

    def _handle_playback_control(self, payload):
        try:
            data = bytes(payload).split(b"\x00", 1)[0].strip(b"\r\n ")
            reply = json.loads(data.decode("utf-8", "replace"))
        except Exception:
            return
        if not isinstance(reply, dict):
            return
        ret = reply.get("Ret")
        if isinstance(ret, int) and ret not in (100, 515):
            # Speed changes arrive as controls while media is flowing.  A
            # rejected speed change must not abort an otherwise good stream.
            if self._playback_started:
                return
            text = RESULT_CODES.get(ret) or "request rejected"
            self._control_error = "Playback failed: %s (Ret=%s)" % (text, ret)
        if str(reply.get("Action") or "").lower() == "eof":
            self._playback_done = True

    def _emit_playback_progress(self):
        buffered = 0
        getter = getattr(self._sink, "playback_buffered", None)
        if getter is not None:
            try:
                buffered = int(getter() or 0)
            except Exception:
                buffered = 0
        played = max(0, self._playback_bytes - buffered)
        self.playback_progress.emit(played, self._playback_total)

    def _playback_loop(self, camera):
        self._playback_mark = time.monotonic()
        while not self._stop:
            while self._paused and not self._stop:
                self.msleep(50)
            if self._stop:
                break
            if self._playback_started:
                self._apply_speed_request(camera)
            try:
                if self._resync:
                    packet = self._resync_packet(camera)
                    if packet is not None:
                        self._resync = False
                else:
                    packet = self._read_packet(camera)
            except Exception as error:
                if self._stop:
                    break
                self._read_errors += 1
                if self._read_errors == 1:
                    self.status.emit("Playback read error: %s: %s" % (
                        type(error).__name__, error))
                continue
            if self._stop:
                break
            if packet is None:
                if self._control_error:
                    self.failed.emit(self._control_error)
                    break
                if self._socket_closed:
                    self.failed.emit("Connection lost — playback stopped")
                    break
                self._empty_reads += 1
                if self._empty_reads > 40:
                    self._playback_done = True
                else:
                    continue
            else:
                self._empty_reads = 0
                if not packet:
                    self._playback_done = True
            if self._playback_done:
                self._emit_playback_progress()
                self.status.emit("End of record")
                self.playback_finished.emit()
                break
            if not self._playback_started:
                self._playback_started = True
                self.playback_started.emit()
            try:
                self._sink.feed(packet, self._playback_codec, False)
            except Exception:
                pass
            self._playback_bytes += len(packet)
            now = time.monotonic()
            if now - self._playback_mark >= 0.5:
                self._playback_mark = now
                self._emit_playback_progress()
        return camera

    def run(self):
        if DVRIPCam is None:
            self.failed.emit("python-dvr (dvrip.py) is not available")
            return
        camera = None
        try:
            camera = self._open_camera()
            self._camera = camera
            if self._stop:
                return
            if self._playback is not None:
                self._claim_and_start_playback(camera)
                self._last_seq = None
                self._resync = False
                self._alarm_gap = False
                self._need_keyframe = True
                self._recv_buf.clear()
                label = (self._playback.get("label")
                         or self._playback.get("filename")
                         or "record")
                self.status.emit("Playing %s" % label)
                camera = self._playback_loop(camera)
                return
            self._claim_and_start(camera, self._stream, self._channel)
            self._last_seq = None
            self._resync = False
            self._alarm_gap = False
            self._need_keyframe = True
            self._win_start = 0.0
            self._win_frames = 0
            self._win_bytes = 0
            self._recv_buf.clear()
            self.status.emit("Streaming %s channel %d from %s" % (
                self._stream, self._channel + 1, self._cloud_id or self._address))
            camera = self._stream_loop(camera)
        except Exception as error:
            if not self._stop:
                self.failed.emit("%s: %s" % (type(error).__name__, error))
        finally:
            self._camera = None
            if camera is not None:
                if self._playback is not None:
                    self._stop_playback(camera)
                try:
                    camera.stop_monitor()
                except Exception:
                    pass
                try:
                    camera.close()
                except Exception:
                    pass

    def _recv_exact(self, camera, length, idle_timeout, allow_pending=False):
        buf = bytearray()
        idle = time.monotonic()
        while len(buf) < length:
            if self._stop:
                return None
            if allow_pending and not buf and not self._recv_buf and self._pending is not None:
                return None
            if self._recv_buf:
                need = length - len(buf)
                buf.extend(self._recv_buf[:need])
                del self._recv_buf[:need]
                idle = time.monotonic()
                continue
            try:
                chunk = camera.socket.recv(65536)
            except socket.timeout:
                if time.monotonic() - idle > idle_timeout:
                    return None
                continue
            except OSError:
                if not self._stop:
                    self._socket_closed = True
                return None
            if not chunk:
                if not self._stop:
                    self._socket_closed = True
                return None
            self._recv_buf.extend(chunk)
        return bytes(buf)

    @staticmethod
    def _is_jpeg_frame(frame):
        return bool(frame) and bytes(frame[:2]) == b"\xff\xd8"

    @staticmethod
    def _is_frame_start(payload):
        if len(payload) < 4:
            return False
        data_type = struct.unpack(">I", payload[:4])[0]
        return data_type in (0x1FC, 0x1FE, 0x1FD, 0x1FA, 0x1F9) or data_type == 0xFFD8FFE0

    def _handle_alarm_payload(self, payload):
        try:
            data = bytes(payload).split(b"\x00", 1)[0].strip(b"\r\n ")
            obj = json.loads(data.decode("utf-8", "replace"))
        except Exception:
            return
        event = alarm_event_from_payload(obj, "video")
        if event:
            self._alarm_gap = True
            self.alarm.emit(event)

    def _read_packet(self, camera):
        """Read one media packet (20-byte header + payload), boundary safe."""
        while not self._stop:
            if self._pending is not None:
                return None
            header = self._recv_exact(camera, 20, 0.5, allow_pending=True)
            if header is None:
                return None
            try:
                head, version, _session, seq, _total, _cur, msgid, payload_len = (
                    struct.unpack("BB2xIIBBHI", header))
            except struct.error:
                self._resync = True
                return None
            playback = self._playback is not None
            if head == 0xFF and version == 1:
                if msgid == self._media_msgid and payload_len <= (4 << 20):
                    payload = self._recv_exact(camera, payload_len, 1.5)
                    if payload is None:
                        self._resync = True
                        return None
                    if not playback and (
                            self._last_seq is not None
                            and not self._alarm_gap
                            and seq != ((self._last_seq + 1) & 0xFFFFFFFF)
                            and not self._is_frame_start(payload)):
                        self._resync = True
                        return None
                    self._alarm_gap = False
                    self._last_seq = seq
                    self._packet_seq = seq
                    return payload
                if msgid == 1504 and payload_len <= (4 << 20):
                    payload = self._recv_exact(camera, payload_len, 1.5)
                    if payload is None:
                        self._resync = True
                        return None
                    self._handle_alarm_payload(payload)
                    continue
                if playback and msgid in (1421, 1425) and payload_len <= (4 << 20):
                    payload = self._recv_exact(camera, payload_len, 1.5)
                    if payload is None:
                        self._resync = True
                        return None
                    self._handle_playback_control(payload)
                    continue
            try:
                _ch, _cv, _cs, _cq, c_msgid, c_len = struct.unpack(
                    "BB2xII2xHI", header)
            except struct.error:
                self._resync = True
                return None
            if _ch == 0xFF and c_len <= (4 << 20):
                payload = self._recv_exact(camera, c_len, 1.5)
                if payload is None:
                    self._resync = True
                    return None
                if c_msgid == 1504:
                    self._handle_alarm_payload(payload)
                elif playback and c_msgid in (1421, 1425):
                    self._handle_playback_control(payload)
                elif not playback:
                    self._alarm_gap = True
                continue
            self._resync = True
            return None
        return None

    def _resync_packet(self, camera):
        """Scan the byte stream for the next valid media packet header."""
        idle = time.monotonic()
        while not self._stop:
            if self._pending is not None:
                return None
            idx1 = self._recv_buf.find(b"\xff\x01")
            idx0 = self._recv_buf.find(b"\xff\x00")
            candidates = [value for value in (idx1, idx0) if value >= 0]
            index = min(candidates) if candidates else -1
            if index >= 0 and len(self._recv_buf) >= index + 20:
                candidate = bytes(self._recv_buf[index:index + 20])
                try:
                    head, version, _session, seq, _total, _cur, msgid, payload_len = (
                        struct.unpack("BB2xIIBBHI", candidate))
                except struct.error:
                    del self._recv_buf[:index + 1]
                    continue
                if (head == 0xFF and version == 1
                        and msgid == self._media_msgid
                        and payload_len <= (4 << 20)):
                    del self._recv_buf[:index + 20]
                    payload = self._recv_exact(camera, payload_len, 1.5)
                    if payload is None:
                        return None
                    if (self._playback is not None
                            or self._last_seq is None or self._alarm_gap
                            or seq == ((self._last_seq + 1) & 0xFFFFFFFF)
                            or self._is_frame_start(payload)):
                        self._alarm_gap = False
                        self._last_seq = seq
                        self._packet_seq = seq
                        return payload
                    continue
                if (head == 0xFF and version == 1 and msgid == 1504
                        and payload_len <= (4 << 20)):
                    del self._recv_buf[:index + 20]
                    payload = self._recv_exact(camera, payload_len, 1.5)
                    if payload is None:
                        return None
                    self._handle_alarm_payload(payload)
                    continue
                if (head == 0xFF and version == 1
                        and self._playback is not None
                        and msgid in (1421, 1425)
                        and payload_len <= (4 << 20)):
                    del self._recv_buf[:index + 20]
                    payload = self._recv_exact(camera, payload_len, 1.5)
                    if payload is None:
                        return None
                    self._handle_playback_control(payload)
                    continue
                try:
                    _ch, _cv, _cs, _cq, c_msgid, c_len = struct.unpack(
                        "BB2xII2xHI", candidate)
                except struct.error:
                    del self._recv_buf[:index + 1]
                    continue
                if _ch == 0xFF and c_len <= (4 << 20):
                    del self._recv_buf[:index + 20]
                    payload = self._recv_exact(camera, c_len, 1.5)
                    if payload is None:
                        return None
                    if c_msgid == 1504:
                        self._handle_alarm_payload(payload)
                    elif self._playback is not None and c_msgid in (1421, 1425):
                        self._handle_playback_control(payload)
                    elif self._playback is None:
                        self._alarm_gap = True
                    continue
                del self._recv_buf[:index + 1]
                continue
            if index >= 0:
                del self._recv_buf[:index]
            try:
                chunk = camera.socket.recv(65536)
            except socket.timeout:
                if time.monotonic() - idle > 1.5:
                    return None
                continue
            except OSError:
                return None
            if not chunk:
                return None
            idle = time.monotonic()
            self._recv_buf.extend(chunk)
        return None

    def _read_media(self, camera):
        """Read one media message, tolerating bad timestamps and resyncing."""
        if self._resync:
            packet = self._resync_packet(camera)
            if packet is None:
                return None, {}
            self._resync = False
        else:
            packet = self._read_packet(camera)
            if packet is None:
                return None, {}
        meta = {"seq": self._packet_seq}
        length = 0
        buf = bytearray()
        while True:
            frame_len = 0
            if length == 0:
                if len(packet) < 8:
                    self._resync = True
                    return None, meta
                data_type = struct.unpack(">I", packet[:4])[0]
                if data_type in (0x1FC, 0x1FE):
                    if len(packet) < 16:
                        self._resync = True
                        return None, meta
                    media, fps, width, height, _dt, length = struct.unpack(
                        "BBBBII", packet[4:16])
                    meta["fps"] = fps
                    meta["width"] = width * 8
                    meta["height"] = height * 8
                    meta["frame"] = "I" if data_type == 0x1FC else "P"
                    meta["type"] = NetipVideoThread.MEDIA_TYPES.get(media & 0x0F)
                    frame_len = 16
                elif data_type == 0x1FD:
                    (length,) = struct.unpack("I", packet[4:8])
                    meta["frame"] = "P"
                    frame_len = 8
                elif data_type == 0x1FA:
                    media, _rate, length = struct.unpack("BBH", packet[4:8])
                    meta["type"] = "g711a" if media == 0xE else "audio"
                    frame_len = 8
                elif data_type == 0x1F9:
                    _media, _count, length = struct.unpack("BBH", packet[4:8])
                    meta["type"] = "info"
                    frame_len = 8
                elif data_type == 0xFFD8FFE0:
                    return packet, meta
                else:
                    self._resync = True
                    return None, meta
            buf.extend(packet[frame_len:])
            length -= len(packet) - frame_len
            if length <= 0:
                return bytes(buf), meta
            packet = self._read_packet(camera)
            if packet is None:
                if not self._stop and self._pending is None:
                    self._resync = True
                return None, meta

    def _stream_loop(self, camera):
        while not self._stop:
            pending = self._take_pending()
            if pending is not None:
                try:
                    camera = self._switch_stream(camera, pending[0], pending[1])
                except Exception as error:
                    if not self._stop:
                        self.failed.emit("Switch failed: %s: %s" % (
                            type(error).__name__, error))
                    break
            try:
                frame, meta = self._read_media(camera)
            except Exception as error:
                if self._stop:
                    break
                self._read_errors += 1
                if self._read_errors == 1:
                    self.status.emit("Stream read error: %s: %s" % (
                        type(error).__name__, error))
                continue
            if self._stop:
                break
            if not frame:
                if self._socket_closed and not self._stop:
                    self.failed.emit("Connection lost — stream stopped")
                    break
                self._empty_reads += 1
                if self._empty_reads == 3:
                    self.status.emit("No media data received (channel offline?)")
                continue
            self._empty_reads = 0
            codec = meta.get("type") if isinstance(meta, dict) else None
            if codec in ("g711a", "audio", "info"):
                if (codec in ("g711a", "audio")
                        and self._audio_sink is not None):
                    self._audio_sink.feed_audio(frame)
                continue
            if self._need_keyframe:
                if not codec:
                    continue
                if (meta.get("frame") != "I" and codec != "jpeg"
                        and not self._is_jpeg_frame(frame)):
                    continue
                self._need_keyframe = False
                self._sink.restart()
                self._win_start = 0.0
                self._win_frames = 0
                self._win_bytes = 0
                self.keyframe.emit()
            elif codec and self._sink.codec != codec:
                self._sink.restart()
            data = bytes(frame)
            keyframe = bool(isinstance(meta, dict)
                            and meta.get("frame") == "I")
            if data[:2] == b"\xff\xd8":
                self._sink.push_jpeg(data, keyframe)
            else:
                self._sink.feed(data, codec, keyframe)
            now = time.monotonic()
            if self._win_start == 0.0:
                self._win_start = now
            self._win_frames += 1
            self._win_bytes += len(data)
            elapsed = now - self._win_start
            if elapsed >= 1.0:
                self.stats.emit("%.1f fps  %.0f kbps" % (
                    self._win_frames / elapsed,
                    self._win_bytes * 8.0 / elapsed / 1000.0))
                self._win_start = now
                self._win_frames = 0
                self._win_bytes = 0
        if not self._stop:
            self.failed.emit("Stream ended")
        return camera


class NetipPlaybackSearchThread(QThread):
    """Query recorded H.264/H.265 files from the connected device."""

    records = Signal(list)
    failed = Signal(str)

    QUERY_LIMIT = 80

    def __init__(self, device, username, password, channel, begin, end,
                 stream=0, event="*", parent=None):
        super().__init__(parent)
        self._device = dict(device) if isinstance(device, dict) else {}
        self._username = username
        self._password = password
        self._channel = int(channel)
        self._begin = str(begin)
        self._end = str(end)
        self._stream = int(stream)
        self._event = str(event or "*")
        self._camera = None
        self._cancelled = False

    def cancel(self):
        self._cancelled = True
        camera = self._camera
        if camera is not None:
            try:
                camera.close()
            except Exception:
                pass

    def _open_camera(self):
        device = self._device
        address = device.get("cloud_id") or device.get("ip") or ""
        camera = DVRIPCam(
            address, user=self._username, password=self._password,
            port=int(device.get("tcp_port") or 34567))
        self._camera = camera
        if device.get("no_md5"):
            camera.hash_pass = self._password
        if device.get("cloud_id"):
            load_cloud_patch()
            if device.get("rps", True):
                os.environ["RPS"] = "1"
            else:
                os.environ.pop("RPS", None)
            camera._cloud_device = True
        elif not tcp_reachable(device.get("ip") or "", camera.port):
            raise RuntimeError("Cannot connect to %s:%s (unreachable)" % (
                device.get("ip") or "", camera.port))
        camera.connect(timeout=8.0)
        if not camera.login():
            raise RuntimeError(login_failure_text(camera))
        camera.timeout = 8
        return camera

    def _query(self, camera):
        start = self._begin
        seen = set()
        result = []
        for _ in range(self.QUERY_LIMIT):
            if self._cancelled:
                break
            reply = camera.send(1440, {
                "Name": "OPFileQuery",
                "OPFileQuery": {
                    "BeginTime": start,
                    "Channel": self._channel,
                    "DriverTypeMask": "0x0000FFFF",
                    "EndTime": self._end,
                    "Event": self._event,
                    "StreamType": "0x%08X" % (1 if self._stream else 0),
                    "Type": "h264",
                },
            })
            if not isinstance(reply, dict) or reply.get("Ret") != 100:
                break
            entries = reply.get("OPFileQuery") or []
            if not isinstance(entries, list) or not entries:
                break
            added = 0
            for entry in entries:
                if not isinstance(entry, dict):
                    continue
                name = str(entry.get("FileName") or "").strip()
                if not name:
                    continue
                key = (name, str(entry.get("BeginTime") or ""),
                       str(entry.get("EndTime") or ""))
                if key in seen:
                    continue
                seen.add(key)
                result.append(entry)
                added += 1
            if len(entries) < 64 or not added:
                break
            last = entries[-1]
            next_start = str(
                last.get("EndTime") or last.get("BeginTime") or "").strip()
            if not next_start or next_start == start:
                break
            start = next_start
        result.sort(key=lambda item: str(item.get("BeginTime") or ""))
        return result

    def run(self):
        if DVRIPCam is None:
            self.failed.emit("python-dvr (dvrip.py) is not available")
            return
        camera = None
        try:
            camera = self._open_camera()
            self._camera = camera
            if self._cancelled:
                return
            records = self._query(camera)
            if not self._cancelled:
                self.records.emit(records)
        except Exception as error:
            if not self._cancelled:
                self.failed.emit("%s: %s" % (type(error).__name__, error))
        finally:
            self._camera = None
            if camera is not None:
                try:
                    camera.close()
                except Exception:
                    pass


def version_key(value):
    parts = [int(part) for part in re.findall(r"\d+", str(value or ""))[:4]]
    while len(parts) < 4:
        parts.append(0)
    return tuple(parts)


def format_date(value):
    text = str(value or "").strip()
    if not text:
        return ""
    try:
        return datetime.fromisoformat(
            text.replace("Z", "+00:00")).strftime("%Y-%m-%d")
    except ValueError:
        return text


def remote_is_newer(remote, local):
    """Compare a GitHub timestamp with the local commit/build timestamp."""
    remote = str(remote or "").strip()
    local = str(local or "").strip()
    if not remote or not local:
        return False
    if len(local) > 10:
        try:
            remote_dt = datetime.fromisoformat(remote.replace("Z", "+00:00"))
            local_dt = datetime.fromisoformat(local.replace("Z", "+00:00"))
            return remote_dt > local_dt
        except ValueError:
            pass
    return format_date(remote) > format_date(local)


_HTTPS_SSL_CONTEXT = None


def _macos_keychain_pem():
    """Export macOS system root/enterprise certificates as PEM text."""
    if sys.platform != "darwin":
        return b""
    chunks = []
    for keychain in (
            "/System/Library/Keychains/SystemRootCertificates.keychain",
            "/Library/Keychains/System.keychain"):
        if not os.path.isfile(keychain):
            continue
        try:
            result = subprocess.run(
                ["/usr/bin/security", "find-certificate", "-a", "-p",
                 keychain],
                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                timeout=5)
        except (OSError, subprocess.SubprocessError):
            continue
        if result.returncode == 0 and result.stdout:
            chunks.append(result.stdout)
    return b"\n".join(chunks)


def https_ssl_context():
    """Return an SSL context backed by the platform's certificate store.

    Frozen macOS apps often cannot locate the OpenSSL CA bundle that Python
    used at build time.  Python's default context already handles Windows and
    Linux; macOS roots are loaded from the system keychain without adding a
    Python dependency.
    """
    global _HTTPS_SSL_CONTEXT
    if _HTTPS_SSL_CONTEXT is not None:
        return _HTTPS_SSL_CONTEXT
    context = ssl.create_default_context()
    defaults = ssl.get_default_verify_paths()
    candidates = (
        defaults.cafile,
        defaults.openssl_cafile,
        "/etc/ssl/cert.pem",
        "/etc/ssl/certs/ca-certificates.crt",
        "/usr/local/etc/openssl/cert.pem",
        "/opt/homebrew/etc/openssl@3/cert.pem",
        "/opt/homebrew/etc/openssl/cert.pem",
    )
    seen = set()
    for path in candidates:
        if not path or path in seen or not os.path.isfile(path):
            continue
        seen.add(path)
        try:
            context.load_verify_locations(cafile=path)
        except Exception:
            continue
    if sys.platform == "darwin":
        pem = _macos_keychain_pem().decode("ascii", "ignore")
        for match in re.findall(
                r"-----BEGIN CERTIFICATE-----.*?"
                r"-----END CERTIFICATE-----", pem, re.S):
            try:
                context.load_verify_locations(cadata=match)
            except Exception:
                continue
    _HTTPS_SSL_CONTEXT = context
    return context


class ReleaseCheckThread(QThread):
    """Fetch the latest GitHub release, or the latest commit as a fallback."""

    result = Signal(dict)
    error = Signal(str)
    API = "https://api.github.com/repos/%s" % GITHUB_REPO
    HEADERS = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "XMDMS/%s" % APP_VERSION,
        "X-GitHub-Api-Version": "2022-11-28",
    }

    def _get(self, path):
        request = urllib.request.Request(self.API + path, headers=self.HEADERS)
        with urllib.request.urlopen(
                request, timeout=5, context=https_ssl_context()) as response:
            return json.loads(response.read().decode("utf-8"))

    def _latest_commit(self):
        last_error = None
        for branch in ("main", "master"):
            try:
                data = self._get("/commits/%s" % branch)
                commit = data.get("commit") if isinstance(data, dict) else {}
                message = commit.get("message") if isinstance(commit, dict) else ""
                author = commit.get("author") if isinstance(commit, dict) else {}
                return {
                    "kind": "commit",
                    "branch": branch,
                    "sha": str(data.get("sha") or ""),
                    "message": str(message or ""),
                    "date": str(author.get("date") or ""),
                    "url": str(data.get("html_url") or ""),
                }
            except urllib.error.HTTPError as error:
                last_error = error
                if error.code != 404:
                    raise
        if last_error is not None:
            raise last_error
        raise RuntimeError("No repository commits found")

    def run(self):
        try:
            try:
                data = self._get("/releases/latest")
            except urllib.error.HTTPError as error:
                if error.code != 404:
                    raise
                data = None
            if isinstance(data, dict) and data.get("tag_name"):
                self.result.emit({
                    "kind": "release",
                    "tag": str(data.get("tag_name") or ""),
                    "name": str(data.get("name") or ""),
                    "body": str(data.get("body") or ""),
                    "date": str(data.get("published_at") or ""),
                    "url": str(data.get("html_url") or ""),
                })
                return
            self.result.emit(self._latest_commit())
        except urllib.error.HTTPError as error:
            if error.code in (403, 429):
                self.error.emit("GitHub API rate limit reached")
            elif error.code == 404:
                self.error.emit("No releases or commits found")
            else:
                self.error.emit("GitHub API error: HTTP %s" % error.code)
        except urllib.error.URLError as error:
            self.error.emit("Network error: %s" % (error.reason or error))
        except Exception as error:
            self.error.emit("%s: %s" % (type(error).__name__, error))


class DeviceTableModel(QAbstractTableModel):
    SORT_ROLE = Qt.ItemDataRole.UserRole + 1
    PROGRESS_ROLE = Qt.ItemDataRole.UserRole + 2
    CONNECTED_ROLE = Qt.ItemDataRole.UserRole + 3
    check_state_changed = Signal(object)
    COLUMNS = (
        ("", "check"),
        ("#", None),
        ("IP", "ip"),
        ("MAC", "mac"),
        ("SN", "sn"),
        ("Version", "version"),
        ("Build Date", "build_date"),
        ("Host Name", "host_name"),
    )

    @staticmethod
    def identity(device):
        cloud_id = str(device.get("cloud_id") or "").strip()
        if cloud_id and device_host_kind(cloud_id) == "sn":
            return cloud_id
        sn = str(device.get("sn") or "").strip()
        if sn:
            return sn
        host = cloud_id or str(device.get("ip") or "").strip()
        if not host:
            return ""
        return "%s:%s" % (host, device.get("tcp_port") or 34567)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._devices = []
        self._rows = {}
        self._checked = set()
        self._connected = set()
        self._provision = {}
        self._progress = {}
        self._sort_column = 2
        self._sort_order = Qt.SortOrder.AscendingOrder

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self._devices)

    def columnCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.COLUMNS)

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if orientation == Qt.Orientation.Horizontal and role == Qt.ItemDataRole.DisplayRole:
            return tr(self.COLUMNS[section][0])
        return None

    def flags(self, index):
        base = super().flags(index)
        if index.isValid() and self.COLUMNS[index.column()][1] == "check":
            return base | Qt.ItemFlag.ItemIsUserCheckable
        return base

    def setData(self, index, value, role=Qt.ItemDataRole.EditRole):
        if index.isValid() and role == Qt.ItemDataRole.CheckStateRole and self.COLUMNS[index.column()][1] == "check":
            identity = self.identity(self._devices[index.row()])
            if Qt.CheckState(value) == Qt.CheckState.Checked:
                self._checked.add(identity)
            else:
                self._checked.discard(identity)
            self.dataChanged.emit(index, index, [Qt.ItemDataRole.CheckStateRole])
            self.check_state_changed.emit(self.checked_state())
            return True
        return False

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None
        device = self._devices[index.row()]
        if role == self.PROGRESS_ROLE:
            return self._progress.get(self.identity(device))
        if role == self.CONNECTED_ROLE:
            return self.identity(device) in self._connected
        if role == Qt.ItemDataRole.BackgroundRole:
            identity = self.identity(device)
            state = self._provision.get(identity)
            if state == "failed":
                return PROVISION_FAILED_BRUSH
            if state == "ok":
                return PROVISION_OK_BRUSH
            if state == "active":
                return PROVISION_ACTIVE_BRUSH
            return CONNECTED_BRUSH if identity in self._connected else None
        key = self.COLUMNS[index.column()][1]
        if key == "check":
            if role == Qt.ItemDataRole.CheckStateRole:
                identity = self.identity(device)
                return Qt.CheckState.Checked if identity in self._checked else Qt.CheckState.Unchecked
            return None
        if key is None:
            if role in (Qt.ItemDataRole.DisplayRole, self.SORT_ROLE):
                return index.row() + 1
            return None
        value = device.get(key)
        if key == "ip" and not value:
            cloud = str(device.get("cloud_id") or "").strip()
            if cloud and device_host_kind(cloud) != "sn":
                value = cloud
        if key == "sn" and not value:
            cloud = str(device.get("cloud_id") or "").strip()
            if cloud and device_host_kind(cloud) == "sn":
                value = cloud
        if key == "sn" and not value:
            raw = device.get("raw") or {}
            value = raw.get("SerialNo") or raw.get("SN")
        if role == Qt.ItemDataRole.DisplayRole:
            if value is None:
                return ""
            if key == "version":
                return str(value)[:18]
            return str(value)
        if role == self.SORT_ROLE:
            return self._sort_key(key, value)
        return None

    def _sort_key(self, key, value):
        if key in ("ip", "gateway", "subnet"):
            return ip_sort_key(value or "")
        if key == "version":
            return version_key(value)
        if key.endswith("_port"):
            try:
                return int(value)
            except (TypeError, ValueError):
                return -1
        return ("" if value is None else str(value)).lower()

    def _active_sort_key(self):
        key = self.COLUMNS[self._sort_column][1]
        return key if key and key != "check" else "ip"

    def sort(self, column, order=Qt.SortOrder.AscendingOrder):
        if column < 0 or column >= len(self.COLUMNS):
            return
        self._sort_column = column
        self._sort_order = order
        self._resort()

    def _resort(self):
        key = self._active_sort_key()
        self.layoutAboutToBeChanged.emit()
        self._devices.sort(
            key=lambda device: self._sort_key(key, device.get(key)),
            reverse=self._sort_order == Qt.SortOrder.DescendingOrder,
        )
        self._rows = {
            self.identity(device): row
            for row, device in enumerate(self._devices)
        }
        self.layoutChanged.emit()

    def upsert(self, device):
        identity = self.identity(device)
        row = self._rows.get(identity)
        if row is None:
            self._devices.append(device)
            self._resort()
            self.check_state_changed.emit(self.checked_state())
            return True
        previous = self._devices[row]
        key = self._active_sort_key()
        old_key = self._sort_key(key, previous.get(key))
        previous.update(device)
        new_key = self._sort_key(key, previous.get(key))
        if new_key != old_key:
            self._resort()
        else:
            self.dataChanged.emit(
                self.index(row, 0), self.index(row, len(self.COLUMNS) - 1))
        return False

    def checked_devices(self):
        return [device for device in self._devices if self.identity(device) in self._checked]

    def devices(self):
        return list(self._devices)

    def device_at(self, row):
        if 0 <= row < len(self._devices):
            return self._devices[row]
        return None

    def row_for_identity(self, identity):
        return self._rows.get(identity, -1)

    def checked_state(self):
        total = len(self._devices)
        if total == 0:
            return Qt.CheckState.Unchecked
        checked = sum(1 for device in self._devices if self.identity(device) in self._checked)
        if checked == 0:
            return Qt.CheckState.Unchecked
        if checked == total:
            return Qt.CheckState.Checked
        return Qt.CheckState.PartiallyChecked

    def row_checked(self, row):
        if not 0 <= row < len(self._devices):
            return False
        return self.identity(self._devices[row]) in self._checked

    def set_rows_checked(self, rows, checked):
        rows = [row for row in rows if 0 <= row < len(self._devices)]
        if not rows:
            return
        for row in rows:
            identity = self.identity(self._devices[row])
            if checked:
                self._checked.add(identity)
            else:
                self._checked.discard(identity)
        self.dataChanged.emit(
            self.index(min(rows), 0), self.index(max(rows), 0),
            [Qt.ItemDataRole.CheckStateRole])
        self.check_state_changed.emit(self.checked_state())

    def set_all_checked(self, checked):
        if checked:
            self._checked = {self.identity(device) for device in self._devices}
        else:
            self._checked.clear()
        if self._devices:
            self.dataChanged.emit(
                self.index(0, 0),
                self.index(len(self._devices) - 1, 0),
                [Qt.ItemDataRole.CheckStateRole])
        self.check_state_changed.emit(self.checked_state())

    def remove_device(self, row):
        if not 0 <= row < len(self._devices):
            return
        device = self._devices[row]
        self.beginRemoveRows(QModelIndex(), row, row)
        self._devices.pop(row)
        self._checked.discard(self.identity(device))
        self._connected.discard(self.identity(device))
        self._provision.pop(self.identity(device), None)
        self._progress.pop(self.identity(device), None)
        self._rows = {
            self.identity(item): index
            for index, item in enumerate(self._devices)
        }
        self.endRemoveRows()
        self.check_state_changed.emit(self.checked_state())

    def clear(self):
        self.beginResetModel()
        self._devices = []
        self._rows = {}
        self._checked = set()
        self._connected = set()
        self._provision = {}
        self._progress = {}
        self.endResetModel()
        self.check_state_changed.emit(self.checked_state())

    def set_connected(self, identity, connected):
        if connected:
            self._connected.add(identity)
        else:
            self._connected.discard(identity)
        row = self._rows.get(identity)
        if row is not None:
            self.dataChanged.emit(
                self.index(row, 0), self.index(row, len(self.COLUMNS) - 1))

    def is_connected(self, identity):
        return identity in self._connected

    def set_device_ip(self, device, address):
        old_identity = self.identity(device)
        device["ip"] = address
        raw = device.get("raw")
        if isinstance(raw, dict) and "HostIP" in raw:
            raw["HostIP"] = format_ip_set(address)
        new_identity = self.identity(device)
        if new_identity != old_identity:
            row = self._rows.pop(old_identity, None)
            for store in (self._checked, self._connected):
                if old_identity in store:
                    store.discard(old_identity)
                    store.add(new_identity)
            if old_identity in self._provision:
                self._provision[new_identity] = self._provision.pop(old_identity)
            if old_identity in self._progress:
                self._progress[new_identity] = self._progress.pop(old_identity)
            if row is not None:
                self._rows[new_identity] = row
        self._resort()
        return new_identity

    def set_provision_state(self, identity, state):
        if state:
            self._provision[identity] = state
        else:
            self._provision.pop(identity, None)
        row = self._rows.get(identity)
        if row is not None:
            self.dataChanged.emit(
                self.index(row, 0), self.index(row, len(self.COLUMNS) - 1))

    def set_progress(self, identity, value):
        if value is None:
            if identity not in self._progress:
                return
            self._progress.pop(identity, None)
        else:
            value = max(0, min(100, int(value)))
            if self._progress.get(identity) == value:
                return
            self._progress[identity] = value
        row = self._rows.get(identity)
        if row is None:
            return
        column = next(
            (index for index, (_title, key) in enumerate(self.COLUMNS)
             if key == "host_name"), len(self.COLUMNS) - 1)
        self.dataChanged.emit(
            self.index(row, column), self.index(row, column),
            [self.PROGRESS_ROLE])

    def clear_progress(self, identity):
        self.set_progress(identity, None)

    def clear_provision_states(self):
        if not self._provision:
            return
        self._provision = {}
        if self._devices:
            self.dataChanged.emit(
                self.index(0, 0),
                self.index(len(self._devices) - 1, len(self.COLUMNS) - 1))


class ConnectedRowDelegate(QStyledItemDelegate):
    """Keep a connected row green even while it is selected."""

    def _option(self, option, index):
        opt = QStyleOptionViewItem(option)
        self.initStyleOption(opt, index)
        if index.data(DeviceTableModel.CONNECTED_ROLE):
            opt.state = opt.state & (
                QStyle.StateFlag.State_Enabled
                | QStyle.StateFlag.State_On
                | QStyle.StateFlag.State_Off
                | QStyle.StateFlag.State_NoChange)
            opt.showDecorationSelected = False
            opt.backgroundBrush = CONNECTED_BRUSH
            opt.palette.setColor(
                QPalette.ColorRole.Base, CONNECTED_BRUSH.color())
            opt.palette.setColor(
                QPalette.ColorRole.AlternateBase, CONNECTED_BRUSH.color())
            opt.palette.setColor(
                QPalette.ColorRole.Text, CONNECTED_TEXT)
            opt.palette.setColor(
                QPalette.ColorRole.WindowText, CONNECTED_TEXT)
            opt.palette.setColor(
                QPalette.ColorRole.Highlight, CONNECTED_BRUSH.color())
            opt.palette.setColor(
                QPalette.ColorRole.HighlightedText, CONNECTED_TEXT)
        return opt

    def paint(self, painter, option, index):
        if not index.data(DeviceTableModel.CONNECTED_ROLE):
            super().paint(painter, option, index)
            return
        opt = self._option(option, index)
        painter.fillRect(opt.rect, CONNECTED_BRUSH)
        widget = option.widget
        style = widget.style() if widget is not None else QApplication.style()
        style.drawControl(
            QStyle.ControlElement.CE_ItemViewItem, opt, painter, widget)


class DeviceProgressDelegate(ConnectedRowDelegate):
    """Draw a progress bar in the Host Name column during firmware upload."""

    def paint(self, painter, option, index):
        value = index.data(DeviceTableModel.PROGRESS_ROLE)
        if value is None:
            super().paint(painter, option, index)
            return
        widget = option.widget
        style = widget.style() if widget is not None else QApplication.style()
        base = self._option(option, index)
        base.text = ""
        style.drawControl(
            QStyle.ControlElement.CE_ItemViewItem, base, painter, widget)
        bar = QStyleOptionProgressBar()
        bar.rect = option.rect.adjusted(2, 3, -2, -3)
        bar.minimum = 0
        bar.maximum = 100
        bar.progress = max(0, min(100, int(value)))
        bar.text = "%d%%" % bar.progress
        bar.textVisible = True
        bar.textAlignment = Qt.AlignmentFlag.AlignCenter
        bar.state = QStyle.StateFlag.State_Enabled
        style.drawControl(
            QStyle.ControlElement.CE_ProgressBar, bar, painter, widget)


class IpAddressEdit(QWidget):
    changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        self._octets = []
        for index in range(4):
            if index:
                layout.addWidget(QLabel("."))
            octet = QLineEdit()
            octet.setMaxLength(3)
            octet.setFixedWidth(46)
            octet.setAlignment(Qt.AlignmentFlag.AlignCenter)
            octet.setValidator(QIntValidator(0, 255, octet))
            octet.installEventFilter(self)
            octet.textChanged.connect(lambda text, position=index: self._on_text_changed(position, text))
            layout.addWidget(octet)
            self._octets.append(octet)
        layout.addStretch(1)

    def eventFilter(self, watched, event):
        if isinstance(watched, QLineEdit) and event.type() == QEvent.Type.KeyPress:
            index = self._octets.index(watched)
            if event.key() == Qt.Key.Key_Period:
                if index < 3:
                    self._focus_octet(index + 1)
                return True
            if event.key() == Qt.Key.Key_Backspace and not watched.text() and watched.cursorPosition() == 0 and index > 0:
                previous = self._octets[index - 1]
                self._focus_octet(index - 1)
                previous.backspace()
                return True
            if event.key() == Qt.Key.Key_Left and watched.cursorPosition() == 0 and index > 0:
                previous = self._octets[index - 1]
                previous.setFocus()
                previous.setCursorPosition(len(previous.text()))
                return True
            if event.key() == Qt.Key.Key_Right and watched.cursorPosition() == len(watched.text()) and index < 3:
                self._focus_octet(index + 1)
                return True
        return super().eventFilter(watched, event)

    def _focus_octet(self, index):
        octet = self._octets[index]
        octet.setFocus()
        octet.selectAll()

    def _on_text_changed(self, index, text):
        if index >= 3 or not text.isdigit():
            self.changed.emit()
            return
        if len(text) == 3 or (len(text) == 2 and int(text) > 25):
            self._focus_octet(index + 1)
        self.changed.emit()

    def value(self):
        parts = []
        for octet in self._octets:
            text = octet.text()
            if not text.isdigit():
                return ""
            number = int(text)
            if number > 255:
                return ""
            parts.append(str(number))
        return ".".join(parts)

    def setValue(self, text):
        parts = str(text or "").split(".")
        for index, octet in enumerate(self._octets):
            value = parts[index] if index < len(parts) else ""
            octet.blockSignals(True)
            octet.setText(value if value.isdigit() else "")
            octet.blockSignals(False)


class CheckableHeaderView(QHeaderView):
    toggled = Signal(bool)

    def __init__(self, parent=None):
        super().__init__(Qt.Orientation.Horizontal, parent)
        self._state = Qt.CheckState.Unchecked

    def set_check_state(self, state):
        self._state = Qt.CheckState(state)
        self.viewport().update()

    def paintSection(self, painter, rect, logicalIndex):
        super().paintSection(painter, rect, logicalIndex)
        if logicalIndex != 0:
            return
        option = QStyleOptionButton()
        option.state = QStyle.StateFlag.State_Enabled
        if self._state == Qt.CheckState.Checked:
            option.state |= QStyle.StateFlag.State_On
        elif self._state == Qt.CheckState.PartiallyChecked:
            option.state |= QStyle.StateFlag.State_NoChange
        else:
            option.state |= QStyle.StateFlag.State_Off
        size = self.style().pixelMetric(QStyle.PixelMetric.PM_IndicatorWidth)
        option.rect = QRect(
            rect.x() + (rect.width() - size) // 2,
            rect.y() + (rect.height() - size) // 2,
            size, size)
        self.style().drawPrimitive(QStyle.PrimitiveElement.PE_IndicatorCheckBox, option, painter)

    def mousePressEvent(self, event):
        if self.logicalIndexAt(event.position().toPoint()) == 0:
            self.toggled.emit(self._state != Qt.CheckState.Checked)
            return
        super().mousePressEvent(event)


class AddDeviceDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Add device")
        self.address_edit = IpAddressEdit()
        self.address_edit.setValue("192.168.1.10")
        self.port_spin = QSpinBox()
        self.port_spin.setRange(1, 65535)
        self.port_spin.setValue(34567)
        self.port_spin.setMaximumWidth(80)
        self.no_md5_check = QCheckBox("NOMD5")
        self.no_md5_check.setToolTip(
            "Send the password as-is instead of the MD5/sofia hash.")
        self.user_edit = QLineEdit("admin")
        self.password_edit = QLineEdit()
        configure_password_edit(self.password_edit)
        self.cloud_edit = QLineEdit()
        self.cloud_edit.setPlaceholderText("SN, domain or IP; overrides IP")
        self.cloud_edit.textChanged.connect(self._cloud_changed)
        self.rps_check = QCheckBox("RPS")
        self.rps_check.setChecked(True)
        if not cloud_patch_available():
            note = ("xmcloud.py not available — SN transport disabled; "
                    "domains and IPs still connect directly")
            self.cloud_edit.setToolTip(note)
            self.rps_check.setEnabled(False)
            self.rps_check.setChecked(False)
            self.rps_check.setToolTip(note)

        form = QGridLayout()
        form.addWidget(QLabel("IP address:"), 0, 0)
        form.addWidget(self.address_edit, 0, 1)
        port_row = QHBoxLayout()
        port_row.setContentsMargins(0, 0, 0, 0)
        port_row.addWidget(self.port_spin)
        port_row.addWidget(self.no_md5_check)
        port_row.addStretch(1)
        form.addWidget(QLabel("Port:"), 1, 0)
        form.addLayout(port_row, 1, 1)
        form.addWidget(QLabel("Login:"), 2, 0)
        form.addWidget(self.user_edit, 2, 1)
        form.addWidget(QLabel("Password:"), 3, 0)
        form.addWidget(self.password_edit, 3, 1)
        form.addWidget(QLabel("CloudID / host:"), 4, 0)
        form.addWidget(self.cloud_edit, 4, 1)
        form.addWidget(QLabel("Transport:"), 5, 0)
        form.addWidget(self.rps_check, 5, 1)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(buttons)

    def _cloud_changed(self, text):
        self.address_edit.setEnabled(not text.strip())
        kind = device_host_kind(text)
        patch = cloud_patch_available()
        self.rps_check.setEnabled(patch and kind in ("", "sn"))
        if kind not in ("", "sn"):
            self.rps_check.setChecked(False)

    def set_user(self, user):
        self.user_edit.setText(user or "admin")

    def set_password(self, password):
        self.password_edit.setText(password or "")

    def set_values(self, device):
        ip = str(device.get("ip") or "")
        cloud = str(device.get("cloud_id") or "")
        if not cloud and ip and device_host_kind(ip) != "ip":
            cloud = ip
            ip = ""
        self.address_edit.setValue(ip)
        self.port_spin.setValue(int(device.get("tcp_port") or 34567))
        self.no_md5_check.setChecked(bool(device.get("no_md5")))
        self.user_edit.setText(device.get("username") or "admin")
        self.password_edit.setText(device.get("password") or "")
        self.cloud_edit.setText(cloud)
        self.rps_check.setChecked(bool(device.get("rps", True)))
        self._cloud_changed(self.cloud_edit.text())

    def address(self):
        return self.address_edit.value()

    def port(self):
        return int(self.port_spin.value())

    def username(self):
        return self.user_edit.text().strip() or "admin"

    def password(self):
        return self.password_edit.text()

    def cloud_id(self):
        return self.cloud_edit.text().strip()

    def rps(self):
        return self.rps_check.isChecked()

    def no_md5(self):
        return self.no_md5_check.isChecked()


class AuthorityListWidget(QListWidget):
    def __init__(self, authorities=(), checked=(), parent=None):
        super().__init__(parent)
        checked = set(checked)
        for name in authorities:
            item = QListWidgetItem(str(name))
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(
                Qt.CheckState.Checked if name in checked else Qt.CheckState.Unchecked)
            self.addItem(item)

    def checked_items(self):
        return [self.item(index).text() for index in range(self.count())
                if self.item(index).checkState() == Qt.CheckState.Checked]

    def set_allowed(self, allowed):
        allowed = set(allowed)
        for index in range(self.count()):
            item = self.item(index)
            enabled = item.text() in allowed
            flags = item.flags() | Qt.ItemFlag.ItemIsUserCheckable
            if enabled:
                flags |= Qt.ItemFlag.ItemIsEnabled
            else:
                flags &= ~Qt.ItemFlag.ItemIsEnabled
                item.setCheckState(Qt.CheckState.Unchecked)
            item.setFlags(flags)


class UserDialog(QDialog):
    def __init__(self, parent=None, groups=(), authorities=(), user=None):
        super().__init__(parent)
        self.setWindowTitle("Modify user" if user else "Add user")
        self._adding = user is None
        self.name_edit = QLineEdit()
        self.name_edit.setMaxLength(16)
        self.sharable_check = QCheckBox("Reuseable")
        self.password_edit = QLineEdit()
        self.password_edit.setMaxLength(64)
        configure_password_edit(self.password_edit)
        self.confirm_edit = QLineEdit()
        self.confirm_edit.setMaxLength(64)
        configure_password_edit(self.confirm_edit)
        self.group_combo = QComboBox()
        self._group_authorities = {}
        for group in groups:
            if isinstance(group, dict):
                name = str(group.get("Name") or "")
                rights = group.get("AuthorityList")
            else:
                name = str(group)
                rights = []
            self._group_authorities[name] = rights if isinstance(rights, list) else []
            self.group_combo.addItem(name, name)
        self.memo_edit = QLineEdit()
        self.memo_edit.setMaxLength(31)
        if isinstance(user, dict):
            checked = user.get("AuthorityList") or ()
        elif self.group_combo.count():
            checked = self._group_authorities.get(self.group_combo.currentText(), ())
        else:
            checked = ()
        self.authority_list = AuthorityListWidget(authorities, checked)
        self.group_combo.currentTextChanged.connect(self._group_changed)
        form = QGridLayout()
        form.addWidget(QLabel("User:"), 0, 0)
        form.addWidget(self.name_edit, 0, 1)
        form.addWidget(self.sharable_check, 0, 2)
        if user is None:
            form.addWidget(QLabel("Password:"), 1, 0)
            form.addWidget(self.password_edit, 1, 1)
            form.addWidget(QLabel("Confirm:"), 2, 0)
            form.addWidget(self.confirm_edit, 2, 1)
        form.addWidget(QLabel("Group:"), 3, 0)
        form.addWidget(self.group_combo, 3, 1)
        form.addWidget(QLabel("Memo:"), 4, 0)
        form.addWidget(self.memo_edit, 4, 1)
        all_button = QPushButton("All")
        none_button = QPushButton("None")
        all_button.clicked.connect(lambda: self._set_all(Qt.CheckState.Checked))
        none_button.clicked.connect(lambda: self._set_all(Qt.CheckState.Unchecked))
        authority_buttons = QHBoxLayout()
        authority_buttons.addWidget(QLabel("Authority:"))
        authority_buttons.addStretch(1)
        authority_buttons.addWidget(all_button)
        authority_buttons.addWidget(none_button)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addLayout(authority_buttons)
        layout.addWidget(self.authority_list, 1)
        layout.addWidget(buttons)
        self.resize(360, 480)
        if user is not None:
            self.name_edit.setText(str(user.get("Name") or ""))
            self.sharable_check.setChecked(bool(user.get("Sharable")))
            index = self.group_combo.findText(str(user.get("Group") or ""))
            if index >= 0:
                self.group_combo.setCurrentIndex(index)
            self.memo_edit.setText(str(user.get("Memo") or ""))
        self._group_changed(self.group_combo.currentText())

    def _set_all(self, state):
        for index in range(self.authority_list.count()):
            self.authority_list.item(index).setCheckState(state)

    def _group_changed(self, name):
        allowed = set(self._group_authorities.get(name, ()))
        self.authority_list.set_allowed(allowed)
        if not self._adding:
            return
        for index in range(self.authority_list.count()):
            item = self.authority_list.item(index)
            item.setCheckState(
                Qt.CheckState.Checked if item.text() in allowed
                else Qt.CheckState.Unchecked)

    def values(self):
        return {
            "name": self.name_edit.text().strip(),
            "group": self.group_combo.currentText(),
            "password": self.password_edit.text(),
            "confirm": self.confirm_edit.text(),
            "memo": self.memo_edit.text().strip(),
            "sharable": self.sharable_check.isChecked(),
            "authority": self.authority_list.checked_items(),
        }


class GroupDialog(QDialog):
    def __init__(self, parent=None, authorities=(), group=None):
        super().__init__(parent)
        self.setWindowTitle("Modify group" if group else "Add group")
        self.name_edit = QLineEdit()
        self.name_edit.setMaxLength(16)
        self.memo_edit = QLineEdit()
        self.memo_edit.setMaxLength(31)
        checked = group.get("AuthorityList") if isinstance(group, dict) else ()
        self.authority_list = AuthorityListWidget(authorities, checked or ())
        form = QGridLayout()
        form.addWidget(QLabel("Group:"), 0, 0)
        form.addWidget(self.name_edit, 0, 1)
        form.addWidget(QLabel("Memo:"), 1, 0)
        form.addWidget(self.memo_edit, 1, 1)
        all_button = QPushButton("All")
        none_button = QPushButton("None")
        all_button.clicked.connect(lambda: self._set_all(Qt.CheckState.Checked))
        none_button.clicked.connect(lambda: self._set_all(Qt.CheckState.Unchecked))
        authority_buttons = QHBoxLayout()
        authority_buttons.addWidget(QLabel("Authority:"))
        authority_buttons.addStretch(1)
        authority_buttons.addWidget(all_button)
        authority_buttons.addWidget(none_button)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addLayout(authority_buttons)
        layout.addWidget(self.authority_list, 1)
        layout.addWidget(buttons)
        self.resize(360, 480)
        if group is not None:
            self.name_edit.setText(str(group.get("Name") or ""))
            self.memo_edit.setText(str(group.get("Memo") or ""))

    def _set_all(self, state):
        for index in range(self.authority_list.count()):
            self.authority_list.item(index).setCheckState(state)

    def values(self):
        return {
            "name": self.name_edit.text().strip(),
            "memo": self.memo_edit.text().strip(),
            "authority": self.authority_list.checked_items(),
        }


class PasswordDialog(QDialog):
    def __init__(self, name, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Change password — %s" % name)
        self.old_edit = QLineEdit()
        configure_password_edit(self.old_edit)
        self.new_edit = QLineEdit()
        configure_password_edit(self.new_edit)
        form = QGridLayout()
        form.addWidget(QLabel("Old password:"), 0, 0)
        form.addWidget(self.old_edit, 0, 1)
        form.addWidget(QLabel("New password:"), 1, 0)
        form.addWidget(self.new_edit, 1, 1)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(buttons)

    def values(self):
        return self.old_edit.text(), self.new_edit.text()


class EncodeTableDialog(QDialog):
    COLUMNS = ("M res", "M FPS", "M RC", "M quality", "M I-frame",
               "S res", "S FPS", "S RC", "S quality", "S I-frame",
               "Smart M", "Smart S")
    KEYS = ("m_res", "m_fps", "m_rc", "m_quality", "m_gop",
            "s_res", "s_fps", "s_rc", "s_quality", "s_gop",
            "m_smart", "s_smart")

    def __init__(self, window, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Encode — all channels")
        self._window = window
        self._rows = {}
        self._initial = {}
        self.resize(1060, 560)

        table = QTableWidget(0, len(self.COLUMNS))
        table.setHorizontalHeaderLabels(self.COLUMNS)
        table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        table.setAlternatingRowColors(True)
        table.verticalHeader().setVisible(True)
        table.setSortingEnabled(False)
        self.table = table
        install_copy_menu(table)

        channels = len(window._encode_configs)
        table.setRowCount(channels)
        for chn in range(channels):
            entry = window._encode_entry(chn)
            smart_state = window._encode_smart_state(chn)
            main_names, sub_names = window._encode_resolution_choices(chn)
            fields = {}
            for prefix, names in (("m", main_names), ("s", sub_names)):
                resolution = QComboBox()
                resolution.addItems(names or list(ENCODE_RESOLUTIONS))
                fields[prefix + "_res"] = resolution
                fps = QSpinBox()
                fps.setRange(1, 30)
                fields[prefix + "_fps"] = fps
                rate = QComboBox()
                rate.addItems(ENCODE_RATE_CONTROL)
                fields[prefix + "_rc"] = rate
                quality = QSpinBox()
                quality.setRange(1, 6)
                fields[prefix + "_quality"] = quality
                gop = QSpinBox()
                gop.setRange(1, 250)
                fields[prefix + "_gop"] = gop
            mode = smart_state.get("mode") if isinstance(smart_state, dict) else None
            plus_enabled = (
                bool(smart_state.get("plus", True))
                if isinstance(smart_state, dict) else False)
            legacy_enabled = (
                bool(smart_state.get("legacy", True))
                if isinstance(smart_state, dict) else False)
            for prefix, format_key in (("m", "MainFormat"),
                                       ("s", "ExtraFormat")):
                fmt = entry.get(format_key) if isinstance(entry, dict) else None
                video = (fmt.get("Video")
                         if isinstance(fmt, dict) else None)
                is_h265 = "265" in str(
                    (video or {}).get("Compression") or "").upper()
                smart = QComboBox()
                smart.addItem("Off", "Off")
                legacy_label = "H265+" if is_h265 else "H264+"
                if mode == "v2":
                    if legacy_enabled:
                        smart.addItem(legacy_label, "Legacy")
                    if plus_enabled and is_h265:
                        smart.addItem("H265AI", "Plus")
                elif mode == "v1" and legacy_enabled:
                    smart.addItem(legacy_label, "Legacy")
                fields[prefix + "_smart"] = smart
            for column, key in enumerate(self.KEYS):
                table.setCellWidget(chn, column, fields[key])
            self._rows[chn] = fields
            enabled = isinstance(entry, dict)
            if enabled:
                for prefix, format_key in (("m", "MainFormat"), ("s", "ExtraFormat")):
                    fmt = entry.get(format_key) if isinstance(
                        entry.get(format_key), dict) else {}
                    video = fmt.get("Video") if isinstance(fmt.get("Video"), dict) else {}
                    fields[prefix + "_res"].setCurrentText(
                        str(video.get("Resolution") or ""))
                    for key, source in (("fps", "FPS"), ("quality", "Quality"),
                                        ("gop", "GOP")):
                        try:
                            value = int(video.get(source))
                        except (TypeError, ValueError):
                            value = 1
                        fields[prefix + "_" + key].setValue(value)
                    fields[prefix + "_rc"].setCurrentText(
                        str(video.get("BitRateControl") or "VBR"))
                if isinstance(smart_state, dict):
                    config = smart_state.get("config") or {}
                    for index, key in ((0, "m_smart"), (1, "s_smart")):
                        value = "Off"
                        if mode == "v2":
                            plus = config.get("Smart264PlusV2")
                            v2 = config.get("Smart264V2")
                            plus_on = (isinstance(plus, list) and index < len(plus)
                                       and isinstance(plus[index], dict)
                                       and plus[index].get("SmartH264Plus") == 1)
                            v2_on = (isinstance(v2, list) and index < len(v2)
                                     and isinstance(v2[index], dict)
                                     and v2[index].get("SmartH264"))
                            value = "Plus" if plus_on else (
                                "Legacy" if v2_on else "Off")
                        elif config.get("SmartH264"):
                            value = "Legacy"
                        combo = fields[key]
                        found = combo.findData(value)
                        combo.setCurrentIndex(found if found >= 0 else 0)
            for widget in fields.values():
                widget.setEnabled(enabled)
            self._initial[chn] = {
                key: self._widget_value(fields[key]) for key in self.KEYS}

        footer = QTableWidget(2, len(self.KEYS))
        footer.horizontalHeader().setVisible(False)
        footer.verticalHeader().setVisible(True)
        for row in range(2):
            footer.setVerticalHeaderItem(row, QTableWidgetItem(""))
        footer.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        footer.setSelectionMode(QTableWidget.SelectionMode.NoSelection)
        footer.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        footer.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        footer.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        footer.verticalHeader().setDefaultSectionSize(30)
        self.footer = footer
        self._all = {}
        for column, key in enumerate(self.KEYS):
            if key.endswith("_res"):
                editor = QComboBox()
                editor.setEditable(True)
                names = []
                for chn in range(channels):
                    main_names, sub_names = window._encode_resolution_choices(chn)
                    for name in (main_names if key.startswith("m") else sub_names):
                        if name not in names:
                            names.append(name)
                editor.addItems(names or list(ENCODE_RESOLUTIONS))
                if key == "s_res":
                    if editor.findText("HD1") < 0:
                        editor.addItem("HD1")
                    editor.setCurrentText("HD1")
            elif key.endswith("_fps"):
                editor = QSpinBox()
                editor.setRange(1, 30)
                editor.setValue(20 if key.startswith("m_") else 12)
            elif key.endswith("_rc"):
                editor = QComboBox()
                editor.addItems(ENCODE_RATE_CONTROL)
                editor.setCurrentText("VBR")
            elif key.endswith("_quality"):
                editor = QSpinBox()
                editor.setRange(1, 6)
                editor.setValue(4 if key.startswith("m_") else 3)
            elif key.endswith("_gop"):
                editor = QSpinBox()
                editor.setRange(1, 250)
                editor.setValue(2)
            else:
                editor = QComboBox()
                editor.addItem("Off", "Off")
                editor.addItem("H264+ / H265+", "Legacy")
                editor.addItem("H265AI", "Plus")
            self._all[key] = editor
            footer.setCellWidget(0, column, editor)
            button = QPushButton("To all")
            button.clicked.connect(
                lambda _=False, name=key: self._apply_all(name))
            footer.setCellWidget(1, column, button)
        table.resizeColumnsToContents()

        header = table.horizontalHeader()

        def sync_footer(*_):
            try:
                footer.verticalHeader().setFixedWidth(
                    table.verticalHeader().width())
                for column in range(len(self.KEYS)):
                    footer.setColumnWidth(column, header.sectionSize(column))
                footer.setFixedHeight(footer.rowHeight(0) + footer.rowHeight(1)
                                      + 2 * footer.frameWidth())
            except RuntimeError:
                return

        self._sync_footer = sync_footer
        header.sectionResized.connect(sync_footer)
        table.verticalHeader().geometriesChanged.connect(sync_footer)
        sync_footer()

        apply_button = QPushButton("Apply")
        apply_button.clicked.connect(self._apply)
        close_button = QPushButton("Close")
        close_button.clicked.connect(self.reject)
        buttons = QHBoxLayout()
        buttons.addStretch(1)
        buttons.addWidget(apply_button)
        buttons.addWidget(close_button)

        layout = QVBoxLayout(self)
        layout.addWidget(table, 1)
        layout.addWidget(footer)
        layout.addLayout(buttons)

    def showEvent(self, event):
        super().showEvent(event)
        self._sync_footer()

    def _apply_all(self, name):
        editor = self._all[name]
        for fields in self._rows.values():
            widget = fields[name]
            if not widget.isEnabled():
                continue
            if isinstance(widget, QComboBox):
                data = editor.currentData()
                if data is not None:
                    index = widget.findData(data)
                    if index >= 0:
                        widget.setCurrentIndex(index)
                else:
                    text = editor.currentText()
                    if widget.findText(text) < 0:
                        widget.addItem(text)
                    widget.setCurrentText(text)
            else:
                widget.setValue(editor.value())

    @staticmethod
    def _widget_value(widget):
        if isinstance(widget, QComboBox):
            return widget.currentText().strip()
        return widget.value()

    def _changed(self, chn, keys):
        fields = self._rows[chn]
        initial = self._initial.get(chn, {})
        return any(
            fields[key].isEnabled()
            and self._widget_value(fields[key]) != initial.get(key)
            for key in keys)

    def _apply(self):
        window = self._window
        channels = []
        smart_changes = []
        video_keys = ("m_res", "m_fps", "m_rc", "m_quality", "m_gop",
                      "s_res", "s_fps", "s_rc", "s_quality", "s_gop")
        smart_keys = ("m_smart", "s_smart")
        for chn, fields in self._rows.items():
            entry = window._encode_entry(chn)
            if not isinstance(entry, dict):
                continue
            if self._changed(chn, video_keys):
                for prefix, format_key in (("m", "MainFormat"),
                                           ("s", "ExtraFormat")):
                    fmt = entry.setdefault(format_key, {})
                    if not isinstance(fmt, dict):
                        fmt = {}
                        entry[format_key] = fmt
                    video = fmt.setdefault("Video", {})
                    video["Resolution"] = fields[
                        prefix + "_res"].currentText().strip()
                    video["FPS"] = fields[prefix + "_fps"].value()
                    video["BitRateControl"] = fields[
                        prefix + "_rc"].currentText().strip()
                    video["Quality"] = fields[prefix + "_quality"].value()
                    video["GOP"] = fields[prefix + "_gop"].value()
                    if video["BitRateControl"].upper() == "VBR":
                        bitrate = encode_vbr_bitrate(
                            video["Resolution"], video.get("Compression"),
                            video["Quality"], video["FPS"], video["GOP"],
                            window._encode_max_fps)
                        if bitrate:
                            video["BitRate"] = bitrate
                channels.append((chn, window._encode_configs[chn]))
            if self._changed(chn, smart_keys):
                smart_state = window._encode_smart_state(chn)
                if isinstance(smart_state, dict):
                    config = smart_state.get("config")
                    if isinstance(config, dict):
                        mode = smart_state.get("mode")
                        for index, key in ((0, "m_smart"), (1, "s_smart")):
                            value = fields[key].currentData()
                            if value is None:
                                value = fields[key].currentText()
                            if mode == "v2":
                                plus = config.setdefault("Smart264PlusV2", [])
                                v2 = config.setdefault("Smart264V2", [])
                                while len(plus) <= index:
                                    plus.append({})
                                while len(v2) <= index:
                                    v2.append({})
                                if isinstance(plus[index], dict):
                                    plus[index]["SmartH264Plus"] = (
                                        1 if value == "Plus" else 0)
                                if isinstance(v2[index], dict):
                                    v2[index]["SmartH264"] = value == "Legacy"
                            elif mode == "v1" and index == 0:
                                config["SmartH264"] = value != "Off"
                        if mode in ("v1", "v2"):
                            smart_changes.append((chn, mode, config))
        if not channels and not smart_changes:
            window._message("No encode settings changed.")
            return
        changes = {}
        if channels:
            changes["encode_channels"] = channels
        if smart_changes:
            changes["encode_smart"] = smart_changes
        for key in ("encode_channels", "encode_smart", "encode_ability", "av_encode"):
            window._fetched_keys.discard(key)
        window._start_system_action(
            "apply", changes=changes, label="Applying encode settings on")
        self.accept()


class CameraTableDialog(QDialog):
    """Mass view/edit of camera settings for all channels."""

    COLUMNS = ("Day/Night", "DN switch", "White light", "Shutter", "Gain",
               "Day NF", "Night NF", "DNC threshold", "Style", "DWDR",
               "DWDR gain")
    KEYS = ("daynight", "dn_switch", "white_mode", "shutter", "gain",
            "day_nf", "night_nf", "dnc", "style", "dwdr", "dwdr_gain")
    DAY_NIGHT_OPTIONS = (
        ("Starlight", 0), ("Color", 1), ("B&W", 2), ("HumanSense", 3),
        ("ColorSense", 4), ("SmartExir", 5), ("LicensePlate", 6))
    WHITE_MODE_OPTIONS = (
        ("Steady Mode", "KeepOpen"), ("Auto Mode", "Auto"),
        ("Timer Mode", "Timing"), ("Smart Mode", "Intelligent"),
        ("Atmosphere Light", "Atmosphere"), ("Music Mode", "Glint"),
        ("Off", "Close"))
    SHUTTER_OPTIONS = (("None", 0), ("Low", 1), ("Mid", 2), ("High", 3))
    DN_SWITCH_OPTIONS = (("Auto change", 0), ("Day mode", 1),
                         ("Night mode", 2), ("Clock mode", 3))
    STYLE_OPTIONS = (
        ("Style 1", "typedefault"), ("Style 2", "style1"),
        ("Style 3", "style2"))

    def __init__(self, window, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Camera — all channels")
        self._window = window
        self._rows = {}
        self._all = {}
        self._initial = {}
        self.resize(1120, 560)

        table = QTableWidget(0, len(self.COLUMNS))
        table.setHorizontalHeaderLabels(self.COLUMNS)
        table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        table.setAlternatingRowColors(True)
        table.verticalHeader().setVisible(True)
        table.setSortingEnabled(False)
        install_copy_menu(table)
        self.table = table

        channels = max(
            len(window._camera_configs),
            len(window._camera_ex_configs),
            len(window._white_light_configs))
        table.setRowCount(channels)
        for chn in range(channels):
            table.setVerticalHeaderItem(
                chn, QTableWidgetItem("CAM%02d" % (chn + 1)))
            camera = window._camera_param(chn)
            ex = window._camera_ex_param(chn)
            white = window._white_light_param(chn)
            fields = {}
            fields["daynight"] = self._combo(self.DAY_NIGHT_OPTIONS)
            fields["daynight"].setToolTip(
                "Day/Night switch Day or Night mode overrides this setting.")
            fields["dn_switch"] = self._combo(self.DN_SWITCH_OPTIONS)
            fields["white_mode"] = self._combo(self.WHITE_MODE_OPTIONS)
            fields["shutter"] = self._combo(self.SHUTTER_OPTIONS)
            fields["gain"] = self._spin(0, 100)
            fields["day_nf"] = self._spin(0, 5)
            fields["night_nf"] = self._spin(0, 5)
            fields["dnc"] = self._spin(0, 100)
            fields["style"] = self._combo(self.STYLE_OPTIONS)
            fields["dwdr"] = QCheckBox()
            fields["dwdr_gain"] = self._spin(0, 100)

            if isinstance(camera, dict):
                fields["daynight"].setEnabled(self._set_combo(
                    fields["daynight"],
                    window._field_read(
                        camera, "DayNightColor", CAMERA_FIELD_PATHS)))
                fields["shutter"].setEnabled(self._set_combo(
                    fields["shutter"],
                    window._field_read(
                        camera, "EsShutter", CAMERA_FIELD_PATHS)))
                fields["gain"].setEnabled(self._set_spin(
                    fields["gain"],
                    window._field_read(camera, "Gain", CAMERA_FIELD_PATHS)))
                fields["day_nf"].setEnabled(self._set_spin(
                    fields["day_nf"],
                    window._field_read(
                        camera, "Day_nfLevel", CAMERA_FIELD_PATHS)))
                fields["night_nf"].setEnabled(self._set_spin(
                    fields["night_nf"],
                    window._field_read(
                        camera, "Night_nfLevel", CAMERA_FIELD_PATHS)))
                fields["dnc"].setEnabled(self._set_spin(
                    fields["dnc"],
                    window._field_read(camera, "DncThr", CAMERA_FIELD_PATHS)))
            else:
                for key in ("daynight", "shutter", "gain", "day_nf",
                            "night_nf", "dnc"):
                    fields[key].setEnabled(False)

            if isinstance(white, dict):
                fields["white_mode"].setEnabled(self._set_combo(
                    fields["white_mode"],
                    window._field_read(
                        white, "WorkMode", WHITE_LIGHT_FIELD_PATHS)))
            else:
                fields["white_mode"].setEnabled(False)

            if isinstance(ex, dict):
                fields["dn_switch"].setEnabled(self._set_combo(
                    fields["dn_switch"],
                    window._field_read(
                        ex, "DayNightSwitch", CAMERA_EX_FIELD_PATHS)))
                fields["style"].setEnabled(self._set_combo(
                    fields["style"],
                    window._field_read(ex, "Style", CAMERA_EX_FIELD_PATHS)))
                fields["dwdr"].setEnabled(self._set_check(
                    fields["dwdr"],
                    window._field_read(ex, "DWDR", CAMERA_EX_FIELD_PATHS)))
                fields["dwdr_gain"].setEnabled(self._set_spin(
                    fields["dwdr_gain"],
                    window._field_read(
                        ex, "DWDRGain", CAMERA_EX_FIELD_PATHS)))
            else:
                for key in ("dn_switch", "style", "dwdr", "dwdr_gain"):
                    fields[key].setEnabled(False)

            for column, key in enumerate(self.KEYS):
                table.setCellWidget(chn, column, fields[key])
            self._rows[chn] = fields
            self._initial[chn] = {
                key: self._widget_value(fields[key]) for key in self.KEYS}

        footer = QTableWidget(2, len(self.KEYS))
        footer.horizontalHeader().setVisible(False)
        footer.verticalHeader().setVisible(True)
        footer.setVerticalHeaderItem(0, QTableWidgetItem(""))
        footer.setVerticalHeaderItem(1, QTableWidgetItem(""))
        footer.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        footer.setSelectionMode(QTableWidget.SelectionMode.NoSelection)
        footer.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        footer.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        footer.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        footer.verticalHeader().setDefaultSectionSize(30)
        self.footer = footer
        for column, key in enumerate(self.KEYS):
            if key == "daynight":
                editor = self._combo(self.DAY_NIGHT_OPTIONS)
            elif key == "dn_switch":
                editor = self._combo(self.DN_SWITCH_OPTIONS)
            elif key == "white_mode":
                editor = self._combo(self.WHITE_MODE_OPTIONS)
            elif key == "shutter":
                editor = self._combo(self.SHUTTER_OPTIONS)
            elif key == "style":
                editor = self._combo(self.STYLE_OPTIONS)
            elif key == "dwdr":
                editor = self._combo((("Off", 0), ("On", 1)))
            else:
                editor = self._spin(
                    0, 5 if key in ("day_nf", "night_nf") else 100)
            self._all[key] = editor
            footer.setCellWidget(0, column, editor)
            button = QPushButton("To all")
            button.clicked.connect(
                lambda _=False, name=key: self._apply_all(name))
            footer.setCellWidget(1, column, button)
        table.resizeColumnsToContents()
        dwdr_column = self.KEYS.index("dwdr")
        table.setColumnWidth(
            dwdr_column, max(table.columnWidth(dwdr_column), 70))

        header = table.horizontalHeader()

        def sync_footer(*_):
            try:
                footer.verticalHeader().setFixedWidth(
                    table.verticalHeader().width())
                for column in range(len(self.KEYS)):
                    footer.setColumnWidth(column, header.sectionSize(column))
                footer.setFixedHeight(
                    footer.rowHeight(0) + footer.rowHeight(1)
                    + 2 * footer.frameWidth())
            except RuntimeError:
                return

        self._sync_footer = sync_footer
        header.sectionResized.connect(sync_footer)
        table.verticalHeader().geometriesChanged.connect(sync_footer)
        sync_footer()

        apply_button = QPushButton("Apply")
        apply_button.clicked.connect(self._apply)
        close_button = QPushButton("Close")
        close_button.clicked.connect(self.reject)
        buttons = QHBoxLayout()
        buttons.addStretch(1)
        buttons.addWidget(apply_button)
        buttons.addWidget(close_button)

        layout = QVBoxLayout(self)
        layout.addWidget(table, 1)
        layout.addWidget(footer)
        layout.addLayout(buttons)

    @staticmethod
    def _combo(options):
        combo = QComboBox()
        for text, value in options:
            combo.addItem(text, value)
        return combo

    @staticmethod
    def _spin(minimum, maximum):
        spin = QSpinBox()
        spin.setRange(minimum, maximum)
        return spin

    @staticmethod
    def _widget_value(widget):
        if isinstance(widget, QCheckBox):
            return bool(widget.isChecked())
        if isinstance(widget, QComboBox):
            return widget.currentData()
        return widget.value()

    @staticmethod
    def _number(value):
        if isinstance(value, bool):
            return int(value)
        if isinstance(value, int):
            return value
        try:
            return int(str(value), 0)
        except (TypeError, ValueError):
            return None

    @classmethod
    def _set_combo(cls, combo, value):
        if value is None:
            combo.setCurrentIndex(-1)
            return False
        index = combo.findData(value)
        if index < 0:
            number = cls._number(value)
            if number is not None:
                index = combo.findData(number)
            if index < 0:
                combo.addItem(str(value), value)
                index = combo.count() - 1
        combo.setCurrentIndex(index)
        return True

    @classmethod
    def _set_spin(cls, spin, value):
        number = cls._number(value)
        if number is None:
            return False
        spin.setValue(max(spin.minimum(), min(spin.maximum(), number)))
        return True

    @classmethod
    def _set_check(cls, check, value):
        number = cls._number(value)
        if number is None:
            return False
        check.setChecked(bool(number))
        return True

    def showEvent(self, event):
        super().showEvent(event)
        self._sync_footer()

    def _apply_all(self, name):
        editor = self._all[name]
        for fields in self._rows.values():
            widget = fields[name]
            if not widget.isEnabled():
                continue
            if isinstance(widget, QCheckBox):
                widget.setChecked(bool(editor.currentData()))
            elif isinstance(widget, QComboBox):
                if widget.findData(editor.currentData()) < 0:
                    widget.addItem(editor.currentText(), editor.currentData())
                widget.setCurrentIndex(
                    widget.findData(editor.currentData()))
            else:
                widget.setValue(editor.value())

    def _changed(self, chn, keys):
        fields = self._rows[chn]
        initial = self._initial.get(chn, {})
        return any(
            fields[key].isEnabled()
            and self._widget_value(fields[key]) != initial.get(key)
            for key in keys)

    def _apply(self):
        window = self._window
        channels = []
        ex_channels = []
        white = []
        changed_sections = {}
        for chn, fields in self._rows.items():
            camera = window._camera_param(chn)
            if isinstance(camera, dict) and self._changed(
                    chn, ("daynight", "shutter", "gain", "day_nf",
                          "night_nf", "dnc")):
                if fields["daynight"].isEnabled():
                    camera["DayNightColor"] = fields["daynight"].currentData()
                if fields["shutter"].isEnabled():
                    camera["EsShutter"] = fields["shutter"].currentData()
                if fields["gain"].isEnabled():
                    window._field_write(
                        camera, "Gain", fields["gain"].value(),
                        CAMERA_FIELD_PATHS)
                if fields["day_nf"].isEnabled():
                    camera["Day_nfLevel"] = fields["day_nf"].value()
                if fields["night_nf"].isEnabled():
                    camera["Night_nfLevel"] = fields["night_nf"].value()
                if fields["dnc"].isEnabled():
                    camera["DncThr"] = fields["dnc"].value()
                channels.append((chn, camera))
                changed_sections.setdefault(chn, set()).add("camera")
            ex = window._camera_ex_param(chn)
            if isinstance(ex, dict) and self._changed(
                    chn, ("dn_switch", "style", "dwdr", "dwdr_gain")):
                if fields["dn_switch"].isEnabled():
                    window._field_write(
                        ex, "DayNightSwitch",
                        fields["dn_switch"].currentData(),
                        CAMERA_EX_FIELD_PATHS)
                if fields["style"].isEnabled():
                    window._field_write(
                        ex, "Style", fields["style"].currentData(),
                        CAMERA_EX_FIELD_PATHS)
                if fields["dwdr"].isEnabled():
                    window._field_write(
                        ex, "DWDR", 1 if fields["dwdr"].isChecked() else 0,
                        CAMERA_EX_FIELD_PATHS)
                if fields["dwdr_gain"].isEnabled():
                    window._field_write(
                        ex, "DWDRGain", fields["dwdr_gain"].value(),
                        CAMERA_EX_FIELD_PATHS)
                ex_channels.append((chn, ex))
                changed_sections.setdefault(chn, set()).add("ex")
            white_cfg = window._white_light_param(chn)
            if (isinstance(white_cfg, dict)
                    and fields["white_mode"].isEnabled()
                    and self._changed(chn, ("white_mode",))):
                white_cfg["WorkMode"] = fields["white_mode"].currentData()
                command = ("Camera.WhiteLight.[%d]" % chn
                           if window._camera_indexed else "Camera.WhiteLight")
                white.append((command, white_cfg))
                changed_sections.setdefault(chn, set()).add("white")
        if not (channels or ex_channels or white):
            window._message("No camera settings changed.")
            return
        changes = {}
        if channels:
            changes["camera_param"] = channels
        if ex_channels:
            changes["camera_ex_param"] = ex_channels
        if white:
            changes["white_light"] = white
        for key in ("camera_param", "camera_ex_param", "white_light"):
            window._fetched_keys.discard(key)
        window._start_system_action(
            "apply", changes=changes, label="Applying camera settings on")
        window._camera_current = None
        current = window.camera_channel_combo.currentData()
        target = min(changed_sections) if changed_sections else current
        index = window.camera_channel_combo.findData(target)
        if index >= 0:
            window.camera_channel_combo.blockSignals(True)
            window.camera_channel_combo.setCurrentIndex(index)
            window.camera_channel_combo.blockSignals(False)
        if target is not None:
            window._camera_load(target)
        self.accept()


class SnapshotWindow(QDialog):
    """Popup that shows a NETIP snapshot; right-click to save it."""

    def __init__(self, image, data, default_name, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Snapshot")
        self.setModal(False)
        self.setWindowFlag(Qt.WindowType.WindowContextHelpButtonHint, False)
        self._image = image
        self._data = bytes(data)
        self._default_name = default_name

        shown = image
        screen = parent.screen() if parent is not None else QApplication.primaryScreen()
        if screen is not None:
            area = screen.availableGeometry()
            max_width = max(160, int(area.width() * 0.9))
            max_height = max(160, int(area.height() * 0.9))
            if image.width() > max_width or image.height() > max_height:
                shown = image.scaled(
                    max_width, max_height,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation)

        self.label = QLabel()
        self.label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.label.setStyleSheet("background-color: #101010;")
        self.label.setPixmap(QPixmap.fromImage(shown))
        self.label.setFixedSize(shown.size())
        self.label.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.label.customContextMenuRequested.connect(self._context_menu)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.label)
        self.setFixedSize(shown.size())
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)

    def _context_menu(self, point):
        menu = QMenu(self)
        save = menu.addAction("Save image...")
        save.triggered.connect(self._save)
        menu.exec(self.label.mapToGlobal(point))

    def _save(self):
        settings = QSettings("xmdm3", "xmdms")
        start_dir = str(settings.value("snapshot_dir", "", type=str) or "")
        if not start_dir:
            start_dir = os.path.expanduser("~")
        path, _ = QFileDialog.getSaveFileName(
            self, "Save snapshot", os.path.join(start_dir, self._default_name),
            "JPEG image (*.jpg *.jpeg);;PNG image (*.png);;All files (*)")
        if not path:
            return
        _root, ext = os.path.splitext(path)
        if not ext:
            path += ".jpg"
            ext = ".jpg"
        try:
            if (ext.lower() in (".jpg", ".jpeg")
                    and self._data[:2] == b"\xff\xd8"):
                with open(path, "wb") as handle:
                    handle.write(self._data)
            elif not self._image.save(path):
                raise OSError("unsupported image format")
        except OSError as error:
            QMessageBox.warning(
                self, "Save snapshot", "Cannot save %s: %s" % (path, error))
            return
        settings.setValue("snapshot_dir", os.path.dirname(path))


class RecoveryDialog(QDialog):
    """Build an XM-DVR recovery image from a firmware zip."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Recovery image")
        self.resize(560, 430)
        self._zip_path = ""
        self._entries = []

        self.input_edit = QLineEdit()
        self.input_edit.setReadOnly(True)
        input_button = QPushButton("Browse...")
        input_button.clicked.connect(self._pick_input)
        input_row = QHBoxLayout()
        input_row.addWidget(QLabel("Firmware file:"))
        input_row.addWidget(self.input_edit, 1)
        input_row.addWidget(input_button)

        self.file_list = QListWidget()
        self.file_list.itemChanged.connect(self._update_summary)

        select_all = QPushButton("Select all")
        select_all.clicked.connect(lambda: self._set_all(True))
        select_none = QPushButton("Select none")
        select_none.clicked.connect(lambda: self._set_all(False))
        list_bar = QHBoxLayout()
        list_bar.addWidget(QLabel("Files to include:"))
        list_bar.addStretch(1)
        list_bar.addWidget(select_all)
        list_bar.addWidget(select_none)

        self.output_edit = QLineEdit()
        output_button = QPushButton("Save as...")
        output_button.clicked.connect(self._pick_output)
        output_row = QHBoxLayout()
        output_row.addWidget(QLabel("Output file:"))
        output_row.addWidget(self.output_edit, 1)
        output_row.addWidget(output_button)

        self.summary_label = QLabel("Pick a firmware zip to begin.")
        self.build_button = QPushButton("Build")
        self.build_button.clicked.connect(self._build)
        close_button = QPushButton("Close")
        close_button.clicked.connect(self.reject)
        buttons = QHBoxLayout()
        buttons.addWidget(self.summary_label, 1)
        buttons.addWidget(self.build_button)
        buttons.addWidget(close_button)

        layout = QVBoxLayout(self)
        layout.addLayout(input_row)
        layout.addLayout(list_bar)
        layout.addWidget(self.file_list, 1)
        layout.addLayout(output_row)
        layout.addLayout(buttons)


    def _notify(self, text):
        self.summary_label.setText(text)
        parent = self.parent()
        if parent is not None and hasattr(parent, "_message"):
            parent._message(text)

    @staticmethod
    def _size(value):
        try:
            number = float(value)
        except (TypeError, ValueError):
            return str(value)
        for unit in ("B", "KiB", "MiB", "GiB"):
            if number < 1024 or unit == "GiB":
                if unit == "B":
                    return "%d %s" % (number, unit)
                return "%.1f %s" % (number, unit)
            number /= 1024.0
        return str(value)

    def _pick_input(self):
        settings = QSettings("xmdm3", "xmdms")
        start_dir = os.path.dirname(self._zip_path) or str(
            settings.value("firmware_dir", "", type=str) or "")
        path, _ = QFileDialog.getOpenFileName(
            self, "Select firmware file", start_dir,
            "Firmware files (*.bin);;All files (*)")
        if not path:
            return
        self._zip_path = path
        self.input_edit.setText(path)
        settings.setValue("firmware_dir", os.path.dirname(path))
        self.output_edit.setText(os.path.splitext(path)[0] + ".img")
        self._load_entries()

    def _load_entries(self):
        self.file_list.blockSignals(True)
        self.file_list.clear()
        self._entries = []
        error = None
        try:
            with zipfile.ZipFile(self._zip_path) as archive:
                for info in archive.infolist():
                    if info.is_dir():
                        continue
                    if not info.filename.lower().endswith(".img"):
                        continue
                    self._entries.append(info.filename)
                    item = QListWidgetItem("%s  (%s)" % (
                        info.filename, self._size(info.file_size)))
                    item.setFlags(
                        item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                    item.setCheckState(Qt.CheckState.Checked)
                    item.setData(Qt.ItemDataRole.UserRole, info.filename)
                    self.file_list.addItem(item)
        except (OSError, zipfile.BadZipFile) as exc:
            error = exc
        self.file_list.blockSignals(False)
        self._update_summary()
        if error is not None:
            self._notify("Cannot read the firmware file")

    def _set_all(self, checked):
        state = Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked
        self.file_list.blockSignals(True)
        for index in range(self.file_list.count()):
            self.file_list.item(index).setCheckState(state)
        self.file_list.blockSignals(False)
        self._update_summary()

    def _selected(self):
        names = []
        for index in range(self.file_list.count()):
            item = self.file_list.item(index)
            if item.checkState() == Qt.CheckState.Checked:
                names.append(item.data(Qt.ItemDataRole.UserRole))
        return names

    def _update_summary(self, *_):
        total = self.file_list.count()
        if not total:
            self.summary_label.setText("No .img files found.")
            return
        self.summary_label.setText(
            "%d of %d file(s) selected" % (len(self._selected()), total))

    def _pick_output(self):
        start = self.output_edit.text().strip()
        if not start:
            base = os.path.splitext(os.path.basename(self._zip_path))[0] or "recovery"
            start = os.path.join(os.path.dirname(self._zip_path), base + ".img")
        path, _ = QFileDialog.getSaveFileName(
            self, "Save recovery image", start,
            "Recovery image (*.img);;All files (*)")
        if path:
            self.output_edit.setText(path)

    def _build(self):
        output = self.output_edit.text().strip()
        if not self._zip_path or not os.path.isfile(self._zip_path):
            self._notify("Pick a firmware file first.")
            return
        if not output:
            self._notify("Choose an output file.")
            return
        names = self._selected()
        if not names:
            self._notify("Select at least one file to include.")
            return
        size = 0
        try:
            with zipfile.ZipFile(self._zip_path) as archive:
                with open(output, "wb+") as handle:
                    handle.write(b"\x00" * 64)
                    handle.seek(0)
                    handle.write(b"XM-DVR")
                    handle.seek(20)
                    handle.write(b"\x40")
                    handle.seek(64)
                    for name in names:
                        handle.write(archive.read(name))
                    size = handle.tell()
                    handle.seek(24)
                    handle.write(size.to_bytes(4, "little"))
        except (OSError, zipfile.BadZipFile, KeyError):
            self._notify("Recovery image failed")
            return
        self._notify("Recovery image written successfully")


class DumpDialog(QDialog):
    """Build a flat flash dump from the uImage files inside a firmware zip."""

    COLUMNS = ("", "#", "Name", "Load", "Entry", "Size")
    COL_CHECK = 0
    COL_NAME = 2
    CRYPTO_DEFAULT_OFFSET = 0x2FC00

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Firmware to dump convertor")
        self.resize(700, 500)
        self._zip_path = ""
        self._entries = {}

        self.input_edit = QLineEdit()
        self.input_edit.setReadOnly(True)
        input_button = QPushButton("Browse...")
        input_button.clicked.connect(self._pick_input)
        input_row = QHBoxLayout()
        input_row.addWidget(QLabel("Firmware file:"))
        input_row.addWidget(self.input_edit, 1)
        input_row.addWidget(input_button)

        self.crypto_edit = QLineEdit()
        self.crypto_edit.setReadOnly(True)
        crypto_button = QPushButton("Browse...")
        crypto_button.clicked.connect(self._pick_crypto)
        self.crypto_offset_edit = QLineEdit("0x%X" % self.CRYPTO_DEFAULT_OFFSET)
        self.crypto_offset_edit.setFixedWidth(110)
        self.crypto_offset_edit.setToolTip(
            "Flash offset where the crypto file is inserted (hex or decimal).")
        crypto_row = QHBoxLayout()
        crypto_row.addWidget(QLabel("Crypto file:"))
        crypto_row.addWidget(self.crypto_edit, 1)
        crypto_row.addWidget(crypto_button)
        crypto_row.addSpacing(8)
        crypto_row.addWidget(QLabel("Offset:"))
        crypto_row.addWidget(self.crypto_offset_edit)

        self.size_spin = QSpinBox()
        self.size_spin.setRange(8, 4096)
        self.size_spin.setValue(8)
        self.size_spin.setSuffix(" MB")
        self.size_spin.setMaximumWidth(100)
        size_row = QHBoxLayout()
        size_row.addWidget(QLabel("Dump size:"))
        size_row.addWidget(self.size_spin)
        size_row.addStretch(1)

        self.file_table = QTableWidget(0, len(self.COLUMNS))
        self.file_table.setHorizontalHeaderLabels(self.COLUMNS)
        self.file_table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers)
        self.file_table.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows)
        self.file_table.setSelectionMode(
            QTableWidget.SelectionMode.SingleSelection)
        self.file_table.setAlternatingRowColors(True)
        self.file_table.verticalHeader().setVisible(False)
        header = self.file_table.horizontalHeader()
        header.setStretchLastSection(False)
        metrics = self.file_table.fontMetrics()
        indicator = self.style().pixelMetric(
            QStyle.PixelMetric.PM_IndicatorWidth)
        fixed_widths = (
            (self.COL_CHECK, indicator + 10),
            (1, metrics.horizontalAdvance("99") + 12),
            (3, metrics.horizontalAdvance("0x00000000") + 12),
            (4, metrics.horizontalAdvance("0x00000000") + 12),
            (5, metrics.horizontalAdvance("8888.8 MiB") + 12),
        )
        for column, width in fixed_widths:
            header.setSectionResizeMode(
                column, QHeaderView.ResizeMode.Fixed)
            self.file_table.setColumnWidth(column, width)
        header.setSectionResizeMode(
            self.COL_NAME, QHeaderView.ResizeMode.Stretch)
        self.file_table.itemChanged.connect(self._update_summary)

        select_all = QPushButton("Select all")
        select_all.clicked.connect(lambda: self._set_all(True))
        select_none = QPushButton("Select none")
        select_none.clicked.connect(lambda: self._set_all(False))
        list_bar = QHBoxLayout()
        list_bar.addWidget(QLabel("Files to include:"))
        list_bar.addStretch(1)
        list_bar.addWidget(select_all)
        list_bar.addWidget(select_none)

        self.output_edit = QLineEdit()
        output_button = QPushButton("Save as...")
        output_button.clicked.connect(self._pick_output)
        output_row = QHBoxLayout()
        output_row.addWidget(QLabel("Output file:"))
        output_row.addWidget(self.output_edit, 1)
        output_row.addWidget(output_button)

        self.summary_label = QLabel("Pick a firmware file to begin.")
        self.build_button = QPushButton("Build")
        self.build_button.clicked.connect(self._build)
        self.open_dir_button = QPushButton("Open dir")
        self.open_dir_button.setEnabled(False)
        self.open_dir_button.clicked.connect(self._open_output_dir)
        close_button = QPushButton("Close")
        close_button.clicked.connect(self.reject)
        buttons = QHBoxLayout()
        buttons.addWidget(self.summary_label, 1)
        buttons.addWidget(self.build_button)
        buttons.addWidget(self.open_dir_button)
        buttons.addWidget(close_button)

        layout = QVBoxLayout(self)
        layout.addLayout(input_row)
        layout.addLayout(crypto_row)
        layout.addLayout(size_row)
        layout.addLayout(list_bar)
        layout.addWidget(self.file_table, 1)
        layout.addLayout(output_row)
        layout.addLayout(buttons)

    def _notify(self, text):
        self.summary_label.setText(text)
        parent = self.parent()
        if parent is not None and hasattr(parent, "_message"):
            parent._message(text)

    @staticmethod
    def _size(value):
        try:
            number = float(value)
        except (TypeError, ValueError):
            return str(value)
        for unit in ("B", "KiB", "MiB"):
            if number < 1024 or unit == "MiB":
                if unit == "B":
                    return "%d %s" % (number, unit)
                return "%.1f %s" % (number, unit)
            number /= 1024.0
        return str(value)

    def _pick_input(self):
        settings = QSettings("xmdm3", "xmdms")
        start_dir = os.path.dirname(self._zip_path) or str(
            settings.value("firmware_dir", "", type=str) or "")
        path, _ = QFileDialog.getOpenFileName(
            self, "Select firmware file", start_dir,
            "Firmware files (*.bin);;All files (*)")
        if not path:
            return
        self._zip_path = path
        self.input_edit.setText(path)
        settings.setValue("firmware_dir", os.path.dirname(path))
        self.output_edit.setText(os.path.splitext(path)[0] + ".dump")
        self.open_dir_button.setEnabled(True)
        self._load_entries()

    def _pick_crypto(self):
        settings = QSettings("xmdm3", "xmdms")
        current = self.crypto_edit.text().strip()
        start_dir = os.path.dirname(current) or os.path.dirname(
            self._zip_path) or str(
                settings.value("firmware_dir", "", type=str) or "")
        path, _ = QFileDialog.getOpenFileName(
            self, "Select crypto file", start_dir, "All files (*)")
        if not path:
            return
        self.crypto_edit.setText(path)
        self._update_crypto_offset()
        self._update_summary()

    @staticmethod
    def _is_uboot_env(name, header=None):
        candidates = [str(name or "")]
        if isinstance(header, dict):
            candidates.append(str(header.get("name") or ""))
        for value in candidates:
            text = os.path.splitext(os.path.basename(value))[0].lower()
            text = text.replace("_", "-").replace(" ", "-")
            if text in ("env", "environment"):
                return True
            if not ("env" in text or "environment" in text):
                continue
            if ("uboot" in text or "u-boot" in text or "boot" in text
                    or text.startswith("env-")):
                return True
        return False

    def _uboot_env_offset(self):
        for name, header in self._entries.items():
            if not self._is_uboot_env(name, header):
                continue
            try:
                load = int(header.get("load"))
            except (TypeError, ValueError):
                continue
            if load >= 1024:
                return load - 1024
        return None

    def _update_crypto_offset(self):
        offset = self._uboot_env_offset()
        if offset is None:
            offset = self.CRYPTO_DEFAULT_OFFSET
        self.crypto_offset_edit.setText("0x%X" % offset)

    def _crypto_offset(self):
        text = self.crypto_offset_edit.text().strip()
        if not text:
            raise ValueError("empty offset")
        if text.lower().startswith("0x"):
            return int(text, 16)
        try:
            return int(text, 10)
        except ValueError:
            return int(text, 16)

    @staticmethod
    def _prepare_crypto(data):
        """Normalize the 1 KiB crypto blob used by some firmware dumps.

        Some tools hand over the blob with every byte shifted by +9.  When the
        expected D2 D4 signature is absent, subtract 9 from each byte.
        """
        data = bytes(data)
        if len(data) == 1024 and not data.startswith(b"\xD2\xD4"):
            data = bytes((value - 9) & 0xFF for value in data)
        return data

    def _crypto_end(self):
        if not hasattr(self, "crypto_edit"):
            return 0
        path = self.crypto_edit.text().strip()
        if not path or not os.path.isfile(path):
            return 0
        try:
            offset = self._crypto_offset()
            size = os.path.getsize(path)
        except (OSError, TypeError, ValueError):
            return 0
        if offset < 0:
            return 0
        return offset + size

    def _load_entries(self):
        table = self.file_table
        table.blockSignals(True)
        table.setRowCount(0)
        self._entries = {}
        error = None
        try:
            with zipfile.ZipFile(self._zip_path) as archive:
                for info in archive.infolist():
                    if info.is_dir():
                        continue
                    try:
                        data = archive.read(info.filename)
                    except (OSError, zipfile.BadZipFile):
                        continue
                    header = parse_uimage_header(data)
                    if header is None:
                        continue
                    self._entries[info.filename] = header
                    row = table.rowCount()
                    table.insertRow(row)
                    check = QTableWidgetItem()
                    check.setFlags(
                        Qt.ItemFlag.ItemIsUserCheckable
                        | Qt.ItemFlag.ItemIsEnabled
                        | Qt.ItemFlag.ItemIsSelectable)
                    check.setCheckState(Qt.CheckState.Checked)
                    check.setData(Qt.ItemDataRole.UserRole, info.filename)
                    table.setItem(row, self.COL_CHECK, check)
                    table.setItem(row, 1, QTableWidgetItem(str(row + 1)))
                    table.setItem(row, self.COL_NAME, QTableWidgetItem(info.filename))
                    table.setItem(row, 3, QTableWidgetItem(
                        "0x%08X" % header["load"]))
                    table.setItem(row, 4, QTableWidgetItem(
                        "0x%08X" % header["entry"]))
                    table.setItem(row, 5, QTableWidgetItem(
                        self._size(header["size"])))
        except (OSError, zipfile.BadZipFile) as exc:
            error = exc
        table.blockSignals(False)
        self._update_crypto_offset()
        self._reset_size()
        self._update_summary()
        if error is not None:
            self._notify("Cannot read the firmware file: %s" % error)

    def _set_all(self, checked):
        state = Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked
        table = self.file_table
        table.blockSignals(True)
        for row in range(table.rowCount()):
            item = table.item(row, self.COL_CHECK)
            if item is not None:
                item.setCheckState(state)
        table.blockSignals(False)
        self._update_summary()

    def _selected(self):
        table = self.file_table
        names = []
        for row in range(table.rowCount()):
            item = table.item(row, self.COL_CHECK)
            if item is not None and item.checkState() == Qt.CheckState.Checked:
                names.append(item.data(Qt.ItemDataRole.UserRole))
        return names

    def _required_mb(self):
        required = 0
        for name in self._selected():
            header = self._entries.get(name)
            if not header:
                continue
            required = max(required, header["load"] + header["size"])
        required = max(required, self._crypto_end())
        if not required:
            return 0
        return max(8, (required + (1 << 20) - 1) >> 20)

    @staticmethod
    def _recommended_size(required_mb):
        for step in DUMP_SIZE_STEPS:
            if step >= required_mb:
                return step
        return min(4096, ((required_mb + 1023) // 1024) * 1024)

    def _reset_size(self):
        self.size_spin.setValue(
            self._recommended_size(self._required_mb()))

    def _bump_size(self, required_mb):
        if required_mb <= self.size_spin.value():
            return
        self.size_spin.setValue(
            self._recommended_size(required_mb))

    def _update_summary(self, *_):
        total = self.file_table.rowCount()
        if not total:
            self.summary_label.setText("No uImage files found.")
            return
        required = self._required_mb()
        self._bump_size(required)
        self.summary_label.setText(
            "%d of %d file(s) selected (need %d MB)" % (
                len(self._selected()), total, required))

    def _pick_output(self):
        start = self.output_edit.text().strip()
        if not start:
            base = os.path.splitext(os.path.basename(self._zip_path))[0] or "dump"
            start = os.path.join(os.path.dirname(self._zip_path), base + ".dump")
        path, _ = QFileDialog.getSaveFileName(
            self, "Save dump", start, "Dump image (*.dump);;All files (*)")
        if path:
            self.output_edit.setText(path)

    def _build(self):
        output = self.output_edit.text().strip()
        if not self._zip_path or not os.path.isfile(self._zip_path):
            self._notify("Pick a firmware file first.")
            return
        if not output:
            self._notify("Choose an output file.")
            return
        names = self._selected()
        if not names:
            self._notify("Select at least one file to include.")
            return
        self._bump_size(self._required_mb())
        size_mb = self.size_spin.value()
        dump = bytearray(size_mb * 1024 * 1024)
        written = 0
        skipped = []
        try:
            with zipfile.ZipFile(self._zip_path) as archive:
                for name in names:
                    data = archive.read(name)
                    header = parse_uimage_header(data)
                    if header is None:
                        skipped.append(name)
                        continue
                    payload = bytes(data[UIMAGE_HEADER_SIZE:
                                         UIMAGE_HEADER_SIZE + header["size"]])
                    offset = header["load"]
                    if offset + len(payload) > len(dump):
                        skipped.append(name)
                        continue
                    dump[offset:offset + len(payload)] = payload
                    written += 1
        except (OSError, zipfile.BadZipFile):
            self._notify("Dump failed: cannot read the firmware file")
            return
        if not written:
            self._notify("Dump failed: nothing to write")
            return
        crypto_path = self.crypto_edit.text().strip()
        crypto_written = False
        crypto_adjusted = False
        if crypto_path:
            try:
                with open(crypto_path, "rb") as handle:
                    crypto = handle.read()
            except OSError:
                self._notify("Dump failed: cannot read the crypto file")
                return
            prepared = self._prepare_crypto(crypto)
            crypto_adjusted = prepared != crypto
            crypto = prepared
            try:
                crypto_offset = self._crypto_offset()
            except (TypeError, ValueError):
                self._notify("Dump failed: invalid crypto offset")
                return
            if (crypto_offset < 0
                    or crypto_offset + len(crypto) > len(dump)):
                self._notify("Dump failed: crypto file does not fit")
                return
            dump[crypto_offset:crypto_offset + len(crypto)] = crypto
            crypto_written = bool(crypto)
        try:
            with open(output, "wb") as handle:
                handle.write(dump)
        except OSError:
            self._notify("Dump failed: cannot write the output file")
            return
        self.open_dir_button.setEnabled(True)
        details = []
        if skipped:
            details.append("%d skipped" % len(skipped))
        if crypto_written:
            details.append(
                "normalized crypto included" if crypto_adjusted
                else "crypto included")
        if details:
            self._notify(
                "Dump written successfully (%s)" % ", ".join(details))
        else:
            self._notify("Dump written successfully")

    def _open_output_dir(self):
        output = self.output_edit.text().strip()
        source = output or self._zip_path
        if not source:
            self._notify("Output folder is not available.")
            return
        path = os.path.dirname(os.path.abspath(source))
        if not os.path.isdir(path):
            self._notify("Output folder is not available.")
            return
        if not QDesktopServices.openUrl(QUrl.fromLocalFile(path)):
            self._notify("Cannot open output folder.")


class ResetConfigDialog(QDialog):
    FIELDS = (
        ("General", "General"),
        ("Encode", "Encode"),
        ("Record", "Record"),
        ("Alarm", "Alarm"),
        ("Network", "NetCommon"),
        ("NetServer", "NetServer"),
        ("GUI display", "Preview"),
        ("Account", "Account"),
        ("RS232", "CommPtz"),
        ("Camera param", "CameraPARAM"),
    )

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Reset config")
        self.full_reset = False
        self.checks = {}
        self.all_check = QCheckBox("Select all")
        self.all_check.toggled.connect(self._toggle_all)
        grid = QGridLayout()
        for index, (label, key) in enumerate(self.FIELDS):
            check = QCheckBox(label)
            self.checks[key] = check
            grid.addWidget(check, index // 2, index % 2)
        selected_button = QPushButton("Reset selected")
        full_button = QPushButton("Factory Reset")
        cancel_button = QPushButton("Cancel")
        selected_button.clicked.connect(self._accept_selected)
        full_button.clicked.connect(self._accept_full)
        cancel_button.clicked.connect(self.reject)
        buttons = QHBoxLayout()
        buttons.addWidget(selected_button)
        buttons.addWidget(full_button)
        buttons.addStretch(1)
        buttons.addWidget(cancel_button)
        layout = QVBoxLayout(self)
        layout.addWidget(self.all_check)
        layout.addLayout(grid)
        layout.addLayout(buttons)

    def _toggle_all(self, checked):
        for check in self.checks.values():
            check.setChecked(checked)

    def _accept_selected(self):
        self.full_reset = False
        self.accept()

    def _accept_full(self):
        self.full_reset = True
        self.accept()

    def payload(self):
        config = {
            "CameraPARAM": False, "CommPtz": False, "Record": False,
            "Encode": False, "XMModeSwitch": False, "RestoreDefaultConfig": False,
            "RestoreFactoryConfig": False, "Account": False, "Alarm": False,
            "General": False, "NetCommon": False, "NetServer": False,
            "Preview": False,
        }
        if self.full_reset:
            for key in ("CameraPARAM", "CommPtz", "Record", "Encode",
                        "XMModeSwitch", "RestoreDefaultConfig",
                        "RestoreFactoryConfig", "Alarm", "General", "NetServer",
                        "Preview"):
                config[key] = True
            config["Account"] = False
            config["NetCommon"] = False
        else:
            for key, check in self.checks.items():
                config[key] = check.isChecked()
        return config


class DigNetworkDialog(QDialog):
    """Edit the network settings of an IPC found through the NVR search."""

    def __init__(self, device, username="admin", password="", parent=None):
        super().__init__(parent)
        address = format_ipv4(device.get("HostIP"))
        self.setWindowTitle("Network settings — %s" % (address or "device"))
        self.address_edit = IpAddressEdit()
        self.address_edit.setValue(address)
        self.submask_edit = IpAddressEdit()
        self.submask_edit.setValue(
            format_ipv4(device.get("Submask")) or "255.255.255.0")
        gateway = format_ipv4(device.get("GateWay"))
        if not gateway and address:
            gateway = address.rsplit(".", 1)[0] + ".1"
        self.gateway_edit = IpAddressEdit()
        self.gateway_edit.setValue(gateway)
        self.user_edit = QLineEdit(username or "admin")
        self.password_edit = QLineEdit(password or "")
        configure_password_edit(self.password_edit)

        form = QGridLayout()
        rows = (
            ("IP address:", self.address_edit),
            ("Subnet mask:", self.submask_edit),
            ("Gateway:", self.gateway_edit),
            ("Login:", self.user_edit),
            ("Password:", self.password_edit),
        )
        for row, (label, widget) in enumerate(rows):
            form.addWidget(QLabel(label), row, 0)
            form.addWidget(widget, row, 1)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok
            | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(buttons)

    def accept(self):
        if not (self.address_edit.value() and self.submask_edit.value()
                and self.gateway_edit.value()):
            QMessageBox.warning(
                self, "Network settings",
                "Enter a valid IP address, subnet mask and gateway.")
            return
        super().accept()

    def values(self):
        return {
            "address": self.address_edit.value(),
            "submask": self.submask_edit.value(),
            "gateway": self.gateway_edit.value(),
            "username": self.user_edit.text().strip() or "admin",
            "password": self.password_edit.text(),
        }


class DigitalChannelsDialog(QDialog):
    SEARCH_COLUMNS = ("Set", "IP", "Mask", "Gateway", "Port", "MAC", "SN",
                      "Host Name", "Channels", "Type")
    CHANNEL_COLUMNS = ("On", "Name", "IP", "Port", "SyncRes", "SyncTime",
                       "Prio", "Ch", "Protocol", "User", "Password",
                       "CfgName")
    CHANNEL_WIDTHS = (40, 130, 110, 60, 60, 80, 55, 40, 80, 80, 100, 130)
    DEVICE_TYPES = {305201157: "NVR", 305201156: "DVR", 7: "IPC WiFi", 4: "NVR", 0: "IPC"}
    SYNC_TIME_OPTIONS = ("OFF", "T&Z", "Local", "UTC")
    DELAY_OPTIONS = (150, 250, 333, 667, 1000, 2000, 3000)
    PROTOCOL_OPTIONS = ("NETIP", "ONVIF", "RTSP")
    DELAY_DEFAULT = 333
    COL_ON = 0
    COL_NAME = 1
    COL_IP = 2
    COL_PORT = 3
    COL_SYNC_RES = 4
    COL_SYNC_TIME = 5
    COL_DELAY = 6
    COL_CHANNEL = 7
    COL_PROTOCOL = 8
    COL_USER = 9
    COL_PASSWORD = 10
    COL_CONFNAME = 11
    NUMBER_ATTEMPTS = 2

    def __init__(self, device, username, password, parent=None):
        super().__init__(parent)
        self._device = dict(device)
        self._address = device.get("ip") or ""
        self._cloud_id = device.get("cloud_id") or ""
        self._rps = bool(device.get("rps", True))
        self._no_md5 = bool(device.get("no_md5"))
        self._port = int(device.get("tcp_port") or 34567)
        self._username = username
        self._password = password
        self._thread = None
        self._local_devices = []
        self._search_checked = set()
        self._remote_entries = []
        self._remote_baseline = []
        self._channel_clipboard = None
        self._titles = []
        self._time_syn = []
        self._decode_param = []
        self._titles_baseline = []
        self._time_syn_baseline = []
        self._decode_param_baseline = []
        self._edited_titles = set()
        self._filling_channels = False
        self._reload_pending = False
        self._applied_config = None
        self._subnet = str(device.get("subnet") or "")
        self._gateway = str(device.get("gateway") or "")
        self._prov_queue = []
        self._prov_active = False
        self._prov_attempts = {}
        self._prov_total = 0
        self._prov_done = 0
        self._prov_failed = 0
        self._prov_current = None

        self.setWindowTitle("Digital channels — %s" % (self._cloud_id or self._address))
        self.resize(1080, 680)

        self.search_button = QPushButton("Search")
        self.search_button.clicked.connect(self._search_local)
        self.search_type_combo = QComboBox()
        self.search_type_combo.addItems(("NETIP", "ONVIF"))
        self.search_type_combo.currentIndexChanged.connect(self._refresh_local_table)
        self.add_ipc_button = QPushButton("Add all IPC")
        self.add_ipc_button.clicked.connect(self._add_all_ipc)
        self.apply_button = QPushButton("Apply")
        self.apply_button.clicked.connect(self._apply_channels)
        self.close_button = QPushButton("Close")
        self.close_button.clicked.connect(self.close)
        self.provision_ip_edit = IpAddressEdit()
        self.provision_ip_edit.setToolTip(
            "First IP to assign. Set automatically to the selected channel IP + 1; "
            "can be edited manually.")
        self.provision_button = QPushButton("Provision IP")
        self.provision_button.setToolTip(
            "Set IPs for checked devices in the search list (or checked Set "
            "channels), starting from Start IP. Two attempts per device.")
        self.provision_button.clicked.connect(self._provision_ips)
        self.provision_status = QLabel("")

        self.search_table = self._make_table(self.SEARCH_COLUMNS)
        self.search_table.verticalHeader().setVisible(True)
        self.search_table.setContextMenuPolicy(
            Qt.ContextMenuPolicy.CustomContextMenu)
        self.search_table.customContextMenuRequested.connect(
            self._search_context_menu)
        self.search_table.itemChanged.connect(self._on_search_item_changed)
        self.search_table.itemSelectionChanged.connect(self._on_search_selection)

        search_panel = QWidget()
        search_layout = QVBoxLayout(search_panel)
        search_layout.setContentsMargins(0, 0, 0, 0)
        search_layout.addWidget(self.search_table, 1)

        self.channel_table = QTableWidget(0, len(self.CHANNEL_COLUMNS))
        self.channel_table.setHorizontalHeaderLabels(self.CHANNEL_COLUMNS)
        self.channel_table.setContextMenuPolicy(
            Qt.ContextMenuPolicy.CustomContextMenu)
        self.channel_table.customContextMenuRequested.connect(
            self._channel_context_menu)
        self.channel_table.setEditTriggers(
            QTableWidget.EditTrigger.DoubleClicked | QTableWidget.EditTrigger.EditKeyPressed)
        self.channel_table.itemChanged.connect(
            self._on_channel_item_changed)
        self.channel_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.channel_table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.channel_table.setAlternatingRowColors(True)
        vertical = self.channel_table.verticalHeader()
        vertical.setSectionsMovable(True)
        vertical.setAcceptDrops(True)
        vertical.sectionMoved.connect(self._renumber_channels)
        header = self.channel_table.horizontalHeader()
        for column, width in enumerate(self.CHANNEL_WIDTHS):
            header.resizeSection(column, width)
        text_width = self.fontMetrics().averageCharWidth() * 10 + 16
        header.resizeSection(self.COL_USER, text_width)
        header.resizeSection(self.COL_PASSWORD, text_width)

        self.copy_channel_button = QPushButton("Copy")
        self.copy_channel_button.setToolTip(
            "Copy the selected channel row.")
        self.copy_channel_button.clicked.connect(
            self._copy_selected_channel)
        self.paste_channel_button = QPushButton("Paste")
        self.paste_channel_button.setToolTip(
            "Paste the copied channel row into the selected row.")
        self.paste_channel_button.clicked.connect(
            self._paste_selected_channel)
        self.channel_table.itemSelectionChanged.connect(
            self._update_channel_buttons)

        middle_bar = QHBoxLayout()
        middle_bar.addWidget(self.search_button)
        middle_bar.addWidget(QLabel("Search type:"))
        middle_bar.addWidget(self.search_type_combo)
        middle_bar.addWidget(self.add_ipc_button)
        middle_bar.addSpacing(8)
        middle_bar.addWidget(self.copy_channel_button)
        middle_bar.addWidget(self.paste_channel_button)
        middle_bar.addWidget(QLabel("Start IP:"))
        middle_bar.addWidget(self.provision_ip_edit)
        middle_bar.addWidget(self.provision_button)
        middle_bar.addWidget(self.provision_status, 1)

        channel_panel = QWidget()
        channel_layout = QVBoxLayout(channel_panel)
        channel_layout.setContentsMargins(0, 0, 0, 0)
        channel_layout.addLayout(middle_bar)
        channel_layout.addWidget(self.channel_table, 1)
        channel_layout.addLayout(self._build_apply_panel())

        splitter = QSplitter(Qt.Orientation.Vertical)
        splitter.addWidget(search_panel)
        splitter.addWidget(channel_panel)
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 2)
        splitter.setSizes([240, 400])

        layout = QVBoxLayout(self)
        layout.addWidget(splitter, 1)

        self._update_channel_buttons()
        self._start("remote_devices", self._on_remote_devices)

    def _build_apply_panel(self):
        self.username_input = QLineEdit("admin")
        self.password_input = QLineEdit()
        configure_password_edit(self.password_input)
        self.name_input = QLineEdit("CAM")
        self.protocol_input = QComboBox()
        self.protocol_input.addItems(self.PROTOCOL_OPTIONS)
        self.syncres_input = QComboBox()
        self.syncres_input.addItems(("Disabled", "Enabled"))
        self.syncres_input.setCurrentText("Disabled")
        self.synctime_input = QComboBox()
        self.synctime_input.addItems(self.SYNC_TIME_OPTIONS)
        self.synctime_input.setCurrentText("Local")
        self.delay_input = QComboBox()
        self.delay_input.addItems([str(value) for value in self.DELAY_OPTIONS])
        self.delay_input.setCurrentText(str(self.DELAY_DEFAULT))
        self.subnet_input = QLineEdit()
        self.subnet_input.setPlaceholderText("192.168.1")
        self.subnet_input.setToolTip(
            "To All replaces the first three octets of each channel IP, "
            "keeping that channel's last octet (e.g. 192.168.1).")

        fields = (
            ("User:", self.username_input,
             lambda: self._apply_text(self.COL_USER, self.username_input.text())),
            ("Password:", self.password_input,
             lambda: self._apply_text(self.COL_PASSWORD, self.password_input.text())),
            ("Channel name:", self.name_input,
             lambda: self._apply_names(self.name_input.text())),
            ("Protocol:", self.protocol_input,
             lambda: self._apply_combo(self.COL_PROTOCOL, self.protocol_input.currentText())),
            ("Sync res:", self.syncres_input,
             lambda: self._apply_check(
                 self.COL_SYNC_RES,
                 self.syncres_input.currentText() == "Enabled")),
            ("Sync time:", self.synctime_input,
             lambda: self._apply_combo(self.COL_SYNC_TIME, self.synctime_input.currentText())),
            ("Delay decode:", self.delay_input,
             lambda: self._apply_combo(self.COL_DELAY, self.delay_input.currentText())),
            ("Subnet:", self.subnet_input,
             lambda: self._apply_subnet()),
        )
        width = self.fontMetrics().averageCharWidth() * 10 + 20
        for widget in (self.username_input, self.password_input, self.name_input,
                       self.protocol_input, self.syncres_input,
                       self.synctime_input, self.delay_input, self.subnet_input):
            widget.setFixedWidth(width)
        grid = QGridLayout()
        for column, (label, widget, handler) in enumerate(fields):
            grid.addWidget(QLabel(label), 0, column)
            grid.addWidget(widget, 1, column)
            button = QPushButton("To All")
            button.setFixedWidth(width)
            button.clicked.connect(handler)
            grid.addWidget(button, 2, column)
        grid.setColumnStretch(len(fields), 1)
        grid.addWidget(self.apply_button, 2, len(fields) + 1)
        grid.addWidget(self.close_button, 2, len(fields) + 2)
        return grid

    @staticmethod
    def _make_table(columns):
        table = QTableWidget(0, len(columns))
        table.setHorizontalHeaderLabels(columns)
        table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        table.setAlternatingRowColors(True)
        table.setSortingEnabled(True)
        table.verticalHeader().setVisible(False)
        table.horizontalHeader().setStretchLastSection(True)
        return table

    @staticmethod
    def _text(value):
        return "" if value is None else str(value)

    @staticmethod
    def _title_text(value):
        if isinstance(value, dict):
            for key in ("String", "Name", "Title"):
                if value.get(key) is not None:
                    return str(value[key]).strip()
            return ""
        return "" if value is None else str(value).strip()

    @staticmethod
    def _decoder(entry):
        decoder = entry.get("Decoder") if isinstance(entry, dict) else None
        if isinstance(decoder, dict):
            return decoder
        if isinstance(decoder, list) and decoder and isinstance(decoder[0], dict):
            return decoder[0]
        return None

    def _check_reboot(self, results):
        parent = self.parent()
        while parent is not None:
            check = getattr(parent, "_check_reboot_required", None)
            if callable(check):
                check(results, self._device)
                return
            parent = parent.parent()

    def _start(self, action, handler, changes=None, on_failed=None):
        if self._thread is not None:
            return
        thread = NetipThread(
            action, self._address, self._username, self._password,
            cloud_id=self._cloud_id, rps=self._rps, changes=changes,
            port=self._port, parent=self, no_md5=self._no_md5)
        thread.fetched.connect(handler)
        def applied(results, callback=handler, action=action):
            callback(results)
            # Changing a remote IPC address/channel config makes the NVR
            # reconnect that camera; it never needs an NVR reboot.
            if action not in ("set_remote_devices", "dig_set_ip"):
                self._check_reboot(results)
        thread.applied.connect(applied)
        thread.progress.connect(
            lambda text: self.provision_status.setText(str(text)))
        thread.failed.connect(on_failed or self._on_failed)
        thread.finished.connect(self._on_finished)
        self._thread = thread
        self.search_button.setEnabled(False)
        self.apply_button.setEnabled(False)
        thread.start()

    @staticmethod
    def _error_text(ret):
        if ret is None:
            return "no reply code"
        return "%s (Ret=%s)" % (RESULT_CODES.get(ret, "error"), ret)

    @staticmethod
    def _is_auth_failure(text):
        lowered = str(text or "").lower()
        if any("ret=%d" % code in lowered for code in AUTH_ERROR_CODES):
            return True
        return any(hint in lowered for hint in AUTH_ERROR_HINTS)

    @staticmethod
    def _is_timeout_failure(text):
        lowered = str(text or "").lower()
        if any("ret=%d" % code in lowered for code in TIMEOUT_ERROR_CODES):
            return True
        return any(hint in lowered for hint in TIMEOUT_ERROR_HINTS)

    def _on_failed(self, text):
        if self._prov_active and self._prov_current is not None:
            if self._is_auth_failure(text):
                self._provision_failed(self._prov_current, text)
            else:
                self._provision_retry(self._prov_current, text)
            return
        QMessageBox.warning(self, "Digital channels", text)

    def _on_finished(self):
        thread = self._thread
        self._thread = None
        if thread is not None:
            thread.deleteLater()
        self.search_button.setEnabled(True)
        self.apply_button.setEnabled(True)
        if self._prov_active:
            self._start_next_provision()
            return
        if self._reload_pending:
            self._reload_pending = False
            self._start("remote_devices", self._on_remote_devices)

    def _search_local(self):
        self._start(
            "local_search", self._on_local_devices,
            changes={"protocol": self.search_type_combo.currentText()})

    def _on_channel_item_changed(self, item):
        if self._filling_channels or item is None:
            return
        if item.column() == self.COL_NAME:
            self._edited_titles.add(item.row())

    def _on_remote_devices(self, payload):
        devices = payload.get("remote_devices")
        if not isinstance(devices, list):
            QMessageBox.warning(self, "Digital channels",
                                "Unexpected reply for NetWork.RemoteDeviceV3.")
            return
        system = payload.get("system")
        if not isinstance(system, dict):
            system = {}
        try:
            dig_count = int(str(system.get("DigChannel") or 0), 0)
        except (TypeError, ValueError):
            dig_count = 0
        # The recorder may expose a fixed-size array (for example 32 slots
        # on a 16-channel model).  Slots after DigChannel are padding: their
        # Decoder member is absent and writing them corrupts the config.
        if 0 < dig_count < len(devices):
            devices = devices[:dig_count]
        self._remote_entries = devices
        self._remote_baseline = copy.deepcopy(devices)
        titles = payload.get("channel_titles")
        if not isinstance(titles, list):
            titles = []
        self._titles = [self._title_text(item) for item in titles]
        time_syn = payload.get("time_syn")
        self._time_syn = time_syn if isinstance(time_syn, list) else []
        decode_param = payload.get("decode_param")
        self._decode_param = decode_param if isinstance(decode_param, list) else []
        self._titles_baseline = list(self._titles)
        self._time_syn_baseline = copy.deepcopy(self._time_syn)
        self._decode_param_baseline = copy.deepcopy(self._decode_param)
        table = self.channel_table
        self._edited_titles.clear()
        self._filling_channels = True
        table.setUpdatesEnabled(False)
        try:
            table.setRowCount(len(devices))
            for row, entry in enumerate(devices):
                if not isinstance(entry, dict):
                    entry = {}
                decoder = self._decoder(entry) or {}
                title = self._titles[row] if row < len(self._titles) else None
                time_syn_value = self._entry_value(self._time_syn, row, "TimeSyn")
                delay_value = self._entry_value(self._decode_param, row, "deleyTimeMs")
                self._fill_channel_row(row, entry, decoder, title, time_syn_value, delay_value)
        finally:
            self._filling_channels = False
            table.setUpdatesEnabled(True)
        self._renumber_channels()
        if not self.subnet_input.text().strip():
            for row in range(table.rowCount()):
                address = self._cell_text(row, self.COL_IP)
                octets = address.split(".")
                if len(octets) == 4:
                    self.subnet_input.setText(".".join(octets[:3]))
                    break
        self._refresh_local_table()

    @staticmethod
    def _entry_value(entries, row, key):
        if row < len(entries) and isinstance(entries[row], dict):
            return entries[row].get(key)
        return None

    def _fill_channel_row(self, row, entry, decoder, title=None, time_syn=None, delay=None):
        self._set_check_item(row, self.COL_ON, bool(entry.get("Enable")))
        self._set_text_item(row, self.COL_NAME, title or decoder.get("ConfName") or "CAM")
        self._set_text_item(row, self.COL_IP,
                            format_ipv4(decoder.get("IPAddress")))
        self._set_text_item(row, self.COL_PORT, decoder.get("Port"))
        self._set_check_item(row, self.COL_SYNC_RES, not bool(entry.get("SynchResolution")))
        self._set_combo_item(
            row, self.COL_SYNC_TIME, self.SYNC_TIME_OPTIONS,
            self._text(time_syn or "OFF"))
        self._set_combo_item(
            row, self.COL_DELAY, [str(value) for value in self.DELAY_OPTIONS],
            self._text(delay if delay is not None else self.DELAY_DEFAULT))
        self._set_text_item(
            row, self.COL_CHANNEL, self._channel_label(decoder.get("Channel")))
        self._set_combo_item(
            row, self.COL_PROTOCOL, self.PROTOCOL_OPTIONS,
            self._text(decoder.get("Protocol") or "NETIP"))
        self._set_text_item(row, self.COL_USER, decoder.get("UserName") or "admin")
        self._set_text_item(row, self.COL_PASSWORD, decoder.get("PassWord") or "")
        self._set_text_item(row, self.COL_CONFNAME, decoder.get("ConfName"))

    @staticmethod
    def _channel_label(value):
        """Show the zero-based channel as a human 1-based number."""
        try:
            return str(int(value) + 1)
        except (TypeError, ValueError):
            return "" if value is None else str(value)

    def _set_text_item(self, row, column, value):
        item = QTableWidgetItem(self._text(value))
        item.setFlags(
            Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEditable)
        self.channel_table.setItem(row, column, item)

    def _set_check_item(self, row, column, checked):
        if column in (self.COL_ON, self.COL_SYNC_RES):
            container = QWidget()
            layout = QHBoxLayout(container)
            layout.setContentsMargins(0, 0, 0, 0)
            layout.addStretch(1)
            box = QCheckBox()
            box.setChecked(bool(checked))
            layout.addWidget(box)
            layout.addStretch(1)
            self.channel_table.setCellWidget(row, column, container)
            return
        item = QTableWidgetItem()
        item.setFlags(Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsEnabled)
        item.setCheckState(Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked)
        self.channel_table.setItem(row, column, item)

    def _set_combo_item(self, row, column, options, current):
        combo = QComboBox()
        combo.addItems(options)
        index = combo.findText(current)
        if index >= 0:
            combo.setCurrentIndex(index)
        self.channel_table.setCellWidget(row, column, combo)

    def _item(self, row, column):
        item = self.channel_table.item(row, column)
        if item is None:
            item = QTableWidgetItem()
            self.channel_table.setItem(row, column, item)
        return item

    def _renumber_channels(self, *_):
        header = self.channel_table.verticalHeader()
        for row in range(self.channel_table.rowCount()):
            item = self.channel_table.verticalHeaderItem(row)
            if item is None:
                item = QTableWidgetItem()
                self.channel_table.setVerticalHeaderItem(row, item)
            item.setText(str(header.visualIndex(row) + 1))

    def _apply_text(self, column, text):
        for row in range(self.channel_table.rowCount()):
            self._item(row, column).setText(text)

    def _apply_names(self, prefix):
        header = self.channel_table.verticalHeader()
        count = self.channel_table.rowCount()
        digits = max(2, len(str(count)))
        for row in range(count):
            position = header.visualIndex(row) + 1
            self._item(row, self.COL_NAME).setText("%s%0*d" % (prefix, digits, position))

    def _apply_check(self, column, checked):
        state = Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked
        for row in range(self.channel_table.rowCount()):
            widget = self.channel_table.cellWidget(row, column)
            box = widget.findChild(QCheckBox) if widget is not None else None
            if box is not None:
                box.setChecked(bool(checked))
            else:
                self._item(row, column).setCheckState(state)

    def _apply_subnet(self):
        text = self.subnet_input.text().strip().rstrip(".")
        octets = text.split(".")
        if (len(octets) != 3
                or not all(part.isdigit() and 0 <= int(part) <= 255
                           for part in octets)):
            self.provision_status.setText(
                "Subnet must be three octets, e.g. 192.168.1")
            return
        prefix = ".".join(str(int(part)) for part in octets)
        changed = 0
        for row in range(self.channel_table.rowCount()):
            address = self._cell_text(row, self.COL_IP)
            parts = address.split(".")
            if len(parts) != 4 or not parts[3].isdigit():
                continue
            self._item(row, self.COL_IP).setText(
                "%s.%s" % (prefix, parts[3]))
            changed += 1
        self.provision_status.setText(
            "Subnet changed for %d channel(s)." % changed)

    def _apply_combo(self, column, text):
        for row in range(self.channel_table.rowCount()):
            combo = self.channel_table.cellWidget(row, column)
            if combo is None:
                continue
            index = combo.findText(text)
            if index >= 0:
                combo.setCurrentIndex(index)

    def _on_local_devices(self, payload):
        devices = payload.get("local_search")
        if not isinstance(devices, list):
            QMessageBox.warning(self, "Digital channels",
                                "Unexpected reply for NetLocalSearch.")
            return
        self._local_devices = [device for device in devices if isinstance(device, dict)]
        self._refresh_local_table()

    @staticmethod
    def _is_xiongmai(device):
        return device.get("Manufacturer") == 4

    def _filtered_local_devices(self):
        return list(self._local_devices)

    @staticmethod
    def _search_key(device):
        mac = str(device.get("MAC") or "").strip().lower()
        if mac:
            return mac
        address = format_ipv4(device.get("HostIP"))
        if address:
            return address
        return str(device.get("SN") or "").strip()

    def _channel_device_keys(self):
        """MACs and IPs already present in the channel list."""
        macs = set()
        addresses = set()
        for row in range(self.channel_table.rowCount()):
            entry = self._remote_entries[row] if row < len(self._remote_entries) else {}
            decoder = self._decoder(entry) or {}
            mac = str(decoder.get("MacAddr") or "").strip().lower()
            if mac:
                macs.add(mac)
            address = self._cell_text(row, self.COL_IP).strip()
            if address:
                addresses.add(address)
        return macs, addresses

    def _refresh_local_table(self, *_):
        devices = self._filtered_local_devices()
        added_macs, added_addresses = self._channel_device_keys()
        self.search_table.setSortingEnabled(False)
        self.search_table.setRowCount(len(devices))
        for row, device in enumerate(devices):
            key = self._search_key(device)
            check = QTableWidgetItem()
            check.setFlags(
                Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsEnabled
                | Qt.ItemFlag.ItemIsSelectable)
            check.setCheckState(
                Qt.CheckState.Checked if key in self._search_checked
                else Qt.CheckState.Unchecked)
            check.setData(Qt.ItemDataRole.UserRole, key)
            self.search_table.setItem(row, 0, check)
            values = (
                format_ipv4(device.get("HostIP")),
                format_ipv4(device.get("Submask")),
                format_ipv4(device.get("GateWay")),
                self._text(device.get("TCPPort")),
                self._text(device.get("MAC")),
                self._text(device.get("SN")),
                self._text(device.get("HostName")),
                self._text(device.get("ChannelNum")),
                self.DEVICE_TYPES.get(device.get("DeviceType"), self._text(device.get("DeviceType"))),
            )
            mac = str(device.get("MAC") or "").strip().lower()
            address = format_ipv4(device.get("HostIP"))
            already_added = bool((mac and mac in added_macs)
                                 or (address and address in added_addresses))
            for column, value in enumerate(values, start=1):
                item = QTableWidgetItem(value)
                if already_added:
                    item.setForeground(QBrush(QColor("#9E9E9E")))
                    item.setToolTip("Already in the channels list")
                self.search_table.setItem(row, column, item)
            if already_added:
                check.setToolTip("Already in the channels list")
        self.search_table.resizeColumnsToContents()
        address_width = (
            self.search_table.fontMetrics().horizontalAdvance("255.255.255.255") + 24)
        header = self.search_table.horizontalHeader()
        for column in (1, 2, 3):
            header.resizeSection(
                column, max(header.sectionSize(column), address_width))
        self.search_table.setSortingEnabled(True)

    def _on_search_item_changed(self, item):
        if item is None or item.column() != 0:
            return
        key = item.data(Qt.ItemDataRole.UserRole)
        if not key:
            return
        if item.checkState() == Qt.CheckState.Checked:
            self._search_checked.add(key)
        else:
            self._search_checked.discard(key)

    def _on_search_selection(self):
        rows = self.search_table.selectionModel().selectedRows()
        if not rows:
            return
        item = self.search_table.item(rows[0].row(), 0)
        key = item.data(Qt.ItemDataRole.UserRole) if item is not None else None
        for device in self._local_devices:
            if self._search_key(device) == key:
                self.provision_ip_edit.setValue(
                    next_ip_address(format_ipv4(device.get("HostIP"))))
                break

    def _search_device_row(self, key):
        for row in range(self.search_table.rowCount()):
            item = self.search_table.item(row, 0)
            if item is not None and item.data(Qt.ItemDataRole.UserRole) == key:
                return row
        return None

    def _set_search_row_brush(self, key, brush):
        row = self._search_device_row(key)
        if row is None:
            return
        for column in range(self.search_table.columnCount()):
            item = self.search_table.item(row, column)
            if item is not None:
                item.setBackground(brush if brush is not None else QBrush())

    def _channel_row_for_device(self, device):
        mac = str(device.get("MAC") or "").strip().lower()
        address = format_ipv4(device.get("HostIP"))
        if mac:
            for row in range(self.channel_table.rowCount()):
                entry = self._remote_entries[row] if row < len(self._remote_entries) else {}
                decoder = self._decoder(entry) or {}
                if str(decoder.get("MacAddr") or "").strip().lower() == mac:
                    return row
        if address:
            for row in range(self.channel_table.rowCount()):
                if self._cell_text(row, self.COL_IP) == address:
                    return row
        return None

    def _update_channel_device_ip(self, device, address):
        """Keep a channel row in sync after its camera address changes."""
        row = self._channel_row_for_device(device)
        if row is None:
            return
        self._set_text_item(row, self.COL_IP, address)
        entry = (self._remote_entries[row]
                 if row < len(self._remote_entries) else None)
        if not isinstance(entry, dict):
            return
        raw = entry.get("Decoder")
        if isinstance(raw, list):
            for decoder in raw:
                if isinstance(decoder, dict):
                    decoder["IPAddress"] = address
                    break
        elif isinstance(raw, dict):
            raw["IPAddress"] = address

    def _add_all_ipc(self):
        added_macs, added_addresses = self._channel_device_keys()
        for device in self._filtered_local_devices():
            if device.get("DeviceType") not in (0, 7):
                continue
            address = format_ipv4(device.get("HostIP"))
            if not address:
                continue
            mac = str(device.get("MAC") or "").strip().lower()
            if (mac and mac in added_macs) or address in added_addresses:
                continue
            if not self._append_ipc_channel(device):
                break
            if mac:
                added_macs.add(mac)
            added_addresses.add(address)
        self._refresh_local_table()

    def _device_by_search_key(self, key):
        for device in self._local_devices:
            if self._search_key(device) == key:
                return device
        return None

    def _search_context_menu(self, point):
        index = self.search_table.indexAt(point)
        if not index.isValid():
            return
        item = self.search_table.item(index.row(), 0)
        key = item.data(Qt.ItemDataRole.UserRole) if item is not None else None
        device = self._device_by_search_key(key)
        value = table_cell_text(self.search_table, index)
        menu = QMenu(self.search_table)
        copy_action = menu.addAction("Copy")
        copy_action.setEnabled(bool(value))
        copy_action.triggered.connect(
            lambda: QApplication.clipboard().setText(value))
        menu.addSeparator()
        add_action = menu.addAction("Add to channels")
        add_action.setEnabled(device is not None)
        add_action.triggered.connect(
            lambda: self._add_search_device(device))
        network_action = menu.addAction("Change network settings...")
        network_action.setEnabled(device is not None)
        network_action.triggered.connect(
            lambda: self._edit_search_device_network(device))
        menu.exec(self.search_table.viewport().mapToGlobal(point))

    def _add_search_device(self, device):
        if not isinstance(device, dict):
            return
        if not self._append_ipc_channel(device):
            self.provision_status.setText(
                "No empty channel slot available.")
            return
        self._refresh_local_table()
        self.provision_status.setText(
            "Added %s to channels" % (format_ipv4(device.get("HostIP"))))

    def _edit_search_device_network(self, device):
        if not isinstance(device, dict):
            return
        dialog = DigNetworkDialog(
            device, self.username_input.text().strip() or "admin",
            self.password_input.text(), self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        self._send_search_device_network(device, dialog.values())

    def _send_search_device_network(self, device, values):
        row = self._channel_row_for_device(device)
        entry = (self._remote_entries[row]
                 if row is not None and row < len(self._remote_entries) else {})
        decoder = self._decoder(entry) or {}
        mac = (str(device.get("MAC") or "").strip()
               or str(decoder.get("MacAddr") or "").strip())
        hostname = str(device.get("HostName") or "").strip()
        netcfg = {
            "GateWay": format_ip_set(values["gateway"]),
            "HostIP": format_ip_set(values["address"]),
            "Submask": format_ip_set(values["submask"]),
            "MAC": mac,
            "TCPPort": self._to_int(device.get("TCPPort"), 34567),
            "HttpPort": self._to_int(device.get("HttpPort"), 80),
        }
        if hostname:
            netcfg["HostName"] = hostname
        channel = (self.channel_table.verticalHeader().visualIndex(row) + 1
                   if row is not None else 0)
        payload = {
            "Name": "OPDIGSetIP",
            "OPDIGSetIP": {
                "Channel": channel,
                "devtype": "IPC",
                "LoginCfg": {
                    "UserName": values["username"],
                    "EncryptType": 1,
                    "Password": sofia_hash(values["password"]),
                },
                "Netcfg": netcfg,
            },
        }
        self._start(
            "dig_set_ip",
            lambda result, dev=device, vals=values:
            self._on_search_network_result(dev, vals, result),
            changes={"payload": payload},
            on_failed=lambda text, dev=device:
            self._on_search_network_failed(dev, text))

    def _on_search_network_failed(self, device, text):
        brush = (PROVISION_ACTIVE_BRUSH if self._is_timeout_failure(text)
                 else PROVISION_FAILED_BRUSH)
        self._set_search_row_brush(self._search_key(device), brush)
        self.provision_status.setText("Network change failed: %s" % text)

    def _on_search_network_result(self, device, values, payload):
        reply = payload.get("OPDIGSetIP") if isinstance(payload, dict) else None
        ret = reply.get("Ret") if isinstance(reply, dict) else None
        if ret not in (100, 150, 515):
            reason = self._error_text(ret)
            brush = (PROVISION_ACTIVE_BRUSH if self._is_timeout_failure(reason)
                     else PROVISION_FAILED_BRUSH)
            self._set_search_row_brush(self._search_key(device), brush)
            self.provision_status.setText(
                "Network change failed: %s" % reason)
            return
        self._update_channel_device_ip(device, values["address"])
        device["HostIP"] = values["address"]
        device["Submask"] = values["submask"]
        device["GateWay"] = values["gateway"]
        self._refresh_local_table()
        self._set_search_row_brush(
            self._search_key(device), PROVISION_OK_BRUSH)
        suffix = " (camera reconnecting)" if ret == 150 else ""
        self.provision_status.setText(
            "Network settings applied: %s%s" % (values["address"], suffix))

    def _append_ipc_channel(self, device):
        table = self.channel_table
        row = None
        for candidate in range(table.rowCount()):
            if not self._cell_text(candidate, self.COL_IP):
                row = candidate
                break
        if row is None:
            return False
        host = self._text(device.get("HostName")).strip() or "CAM"
        prefix = self.name_input.text().strip() or "CAM"
        count = table.rowCount()
        digits = max(2, len(str(count)))
        position = table.verticalHeader().visualIndex(row) + 1
        while len(self._titles) <= row:
            self._titles.append("")
        baseline_title = (self._titles_baseline[row]
                          if row < len(self._titles_baseline) else "")
        existing_title = self._titles[row] or baseline_title
        if existing_title:
            name = existing_title
        else:
            name = "%s%0*d" % (prefix, digits, position)
        if self.search_type_combo.currentText() == "ONVIF" or not self._is_xiongmai(device):
            protocol = "ONVIF"
        else:
            protocol = "NETIP"
        self._set_channel_enabled(row, True)
        self._filling_channels = True
        try:
            self._set_text_item(row, self.COL_NAME, name)
        finally:
            self._filling_channels = False
        if not existing_title:
            self._edited_titles.add(row)
        elif name == baseline_title:
            self._edited_titles.discard(row)
        self._set_text_item(row, self.COL_IP, format_ipv4(device.get("HostIP")))
        self._set_text_item(row, self.COL_PORT, self._text(device.get("TCPPort") or 34567))
        self._set_check_item(row, self.COL_SYNC_RES, False)
        self._set_combo_item(row, self.COL_SYNC_TIME, self.SYNC_TIME_OPTIONS, "Local")
        self._set_combo_item(
            row, self.COL_DELAY, [str(value) for value in self.DELAY_OPTIONS],
            str(self.DELAY_DEFAULT))
        self._set_text_item(row, self.COL_CHANNEL, "1")
        self._set_combo_item(row, self.COL_PROTOCOL, self.PROTOCOL_OPTIONS, protocol)
        self._set_text_item(row, self.COL_USER, "admin")
        self._set_text_item(row, self.COL_PASSWORD, "")
        self._set_text_item(row, self.COL_CONFNAME, host)
        while len(self._time_syn) <= row:
            self._time_syn.append({})
        while len(self._decode_param) <= row:
            self._decode_param.append({})
        self._titles[row] = name
        self._time_syn[row] = "Local"
        self._decode_param[row] = self.DELAY_DEFAULT
        self._renumber_channels()
        return True

    def _cell_text(self, row, column):
        item = self.channel_table.item(row, column)
        return item.text().strip() if item is not None else ""

    def _cell_checked(self, row, column):
        widget = self.channel_table.cellWidget(row, column)
        box = widget.findChild(QCheckBox) if widget is not None else None
        if box is not None:
            return box.isChecked()
        item = self.channel_table.item(row, column)
        return item is not None and item.checkState() == Qt.CheckState.Checked

    def _combo_text(self, row, column):
        combo = self.channel_table.cellWidget(row, column)
        return combo.currentText() if combo is not None else ""

    @staticmethod
    def _row_flag(value):
        return str(value or "").strip().lower() in (
            "1", "true", "yes", "on", "checked")

    def _set_channel_enabled(self, row, enabled):
        """Keep the visible On state and both stored enable flags in sync."""
        enabled = bool(enabled)
        self._set_check_item(row, self.COL_ON, enabled)
        while len(self._remote_entries) <= row:
            self._remote_entries.append({})
        entry = self._remote_entries[row]
        if not isinstance(entry, dict):
            entry = {}
            self._remote_entries[row] = entry
        entry["Enable"] = enabled
        decoder = self._decoder(entry)
        if isinstance(decoder, dict):
            decoder["Enable"] = enabled

    def _channel_row_values(self, row):
        return [
            "1" if self._cell_checked(row, self.COL_ON) else "0",
            self._cell_text(row, self.COL_NAME),
            self._cell_text(row, self.COL_IP),
            self._cell_text(row, self.COL_PORT),
            "1" if self._cell_checked(row, self.COL_SYNC_RES) else "0",
            self._combo_text(row, self.COL_SYNC_TIME),
            self._combo_text(row, self.COL_DELAY),
            self._cell_text(row, self.COL_CHANNEL),
            self._combo_text(row, self.COL_PROTOCOL),
            self._cell_text(row, self.COL_USER),
            self._cell_text(row, self.COL_PASSWORD),
            self._cell_text(row, self.COL_CONFNAME),
        ]

    def _selected_channel_row(self):
        rows = self.channel_table.selectionModel().selectedRows()
        return rows[0].row() if rows else -1

    def _channel_clipboard_payload(self):
        if self._channel_clipboard is not None:
            return self._channel_clipboard
        text = QApplication.clipboard().text()
        if not text:
            return None
        values = text.strip("\r\n").split("\t")
        if len(values) != len(self.CHANNEL_COLUMNS):
            return None
        return {"values": values, "entry": {}}

    def _update_channel_buttons(self):
        row = self._selected_channel_row()
        self.copy_channel_button.setEnabled(row >= 0)
        self.paste_channel_button.setEnabled(
            row >= 0 and self._channel_clipboard_payload() is not None)

    def _copy_channel_row(self, row):
        if not 0 <= row < self.channel_table.rowCount():
            return
        entry = (self._remote_entries[row]
                 if row < len(self._remote_entries) else {})
        values = self._channel_row_values(row)
        self._channel_clipboard = {
            "values": list(values),
            "entry": copy.deepcopy(entry) if isinstance(entry, dict) else {},
        }
        QApplication.clipboard().setText("\t".join(values))
        self.provision_status.setText("Channel row copied.")
        self._update_channel_buttons()

    def _copy_selected_channel(self):
        row = self._selected_channel_row()
        if row < 0:
            self.provision_status.setText("Select a channel row first.")
            return
        self._copy_channel_row(row)

    def _paste_channel_row(self, row):
        if not 0 <= row < self.channel_table.rowCount():
            return
        payload = self._channel_clipboard_payload()
        if payload is None:
            self.provision_status.setText("Copy a channel row first.")
            return
        values = list(payload.get("values") or [])
        if len(values) != len(self.CHANNEL_COLUMNS):
            self.provision_status.setText("Clipboard does not contain a channel row.")
            return
        entry = payload.get("entry")
        while len(self._remote_entries) <= row:
            self._remote_entries.append({})
        if isinstance(entry, dict) and entry:
            self._remote_entries[row] = copy.deepcopy(entry)
        self._set_text_item(row, self.COL_NAME, values[1])
        self._set_text_item(row, self.COL_IP, values[2])
        self._set_text_item(row, self.COL_PORT, values[3])
        self._set_check_item(
            row, self.COL_SYNC_RES, self._row_flag(values[4]))
        self._set_combo_item(
            row, self.COL_SYNC_TIME, self.SYNC_TIME_OPTIONS, values[5])
        self._set_combo_item(
            row, self.COL_DELAY,
            [str(value) for value in self.DELAY_OPTIONS], values[6])
        self._set_text_item(row, self.COL_CHANNEL, values[7])
        self._set_combo_item(
            row, self.COL_PROTOCOL, self.PROTOCOL_OPTIONS, values[8])
        self._set_text_item(row, self.COL_USER, values[9])
        self._set_text_item(row, self.COL_PASSWORD, values[10])
        self._set_text_item(row, self.COL_CONFNAME, values[11])
        enabled = self._row_flag(values[0])
        self._set_channel_enabled(row, enabled)
        while len(self._titles) <= row:
            self._titles.append("")
        while len(self._time_syn) <= row:
            self._time_syn.append({})
        while len(self._decode_param) <= row:
            self._decode_param.append({})
        self._titles[row] = values[1]
        self._time_syn[row] = values[5]
        self._decode_param[row] = self._to_int(
            values[6], self.DELAY_DEFAULT)
        self.provision_status.setText("Channel row pasted.")
        self._refresh_local_table()
        self._update_channel_buttons()

    def _paste_selected_channel(self):
        row = self._selected_channel_row()
        if row < 0:
            self.provision_status.setText("Select a channel row first.")
            return
        self._paste_channel_row(row)

    def _delete_channel_row(self, row):
        if not 0 <= row < self.channel_table.rowCount():
            return
        while len(self._remote_entries) <= row:
            self._remote_entries.append({})
        base = self._remote_entries[row]
        entry = copy.deepcopy(base) if isinstance(base, dict) else {}
        entry["Decoder"] = None
        entry["Enable"] = False
        self._remote_entries[row] = entry
        self._set_channel_enabled(row, False)
        self._set_text_item(row, self.COL_NAME, "")
        self._set_text_item(row, self.COL_IP, "")
        self._set_text_item(row, self.COL_PORT, "")
        self._set_check_item(row, self.COL_SYNC_RES, False)
        self._set_combo_item(
            row, self.COL_SYNC_TIME, self.SYNC_TIME_OPTIONS, "OFF")
        self._set_combo_item(
            row, self.COL_DELAY,
            [str(value) for value in self.DELAY_OPTIONS],
            str(self.DELAY_DEFAULT))
        self._set_text_item(row, self.COL_CHANNEL, "")
        self._set_combo_item(
            row, self.COL_PROTOCOL, self.PROTOCOL_OPTIONS, "NETIP")
        self._set_text_item(row, self.COL_USER, "admin")
        self._set_text_item(row, self.COL_PASSWORD, "")
        self._set_text_item(row, self.COL_CONFNAME, "")
        while len(self._titles) <= row:
            self._titles.append("")
        while len(self._time_syn) <= row:
            self._time_syn.append({})
        while len(self._decode_param) <= row:
            self._decode_param.append({})
        self._titles[row] = ""
        self._time_syn[row] = "OFF"
        self._decode_param[row] = self.DELAY_DEFAULT
        self.provision_status.setText("Channel row deleted.")
        self._refresh_local_table()
        self._update_channel_buttons()

    def _channel_context_menu(self, point):
        index = self.channel_table.indexAt(point)
        if not index.isValid():
            return
        row = index.row()
        self.channel_table.selectRow(row)
        menu = QMenu(self.channel_table)
        copy_action = menu.addAction("Copy")
        copy_action.triggered.connect(
            lambda: self._copy_channel_row(row))
        paste_action = menu.addAction("Paste")
        paste_action.setEnabled(
            self._channel_clipboard_payload() is not None)
        paste_action.triggered.connect(
            lambda: self._paste_channel_row(row))
        menu.addSeparator()
        delete_action = menu.addAction("Delete")
        delete_action.triggered.connect(
            lambda: self._delete_channel_row(row))
        menu.exec(self.channel_table.viewport().mapToGlobal(point))

    @staticmethod
    def _to_int(text, default):
        try:
            return int(str(text).strip())
        except (TypeError, ValueError):
            return default

    @staticmethod
    def _merge_row_entries(base, values_by_row, key, rows):
        """Merge fetched per-row values into base entries, following row moves."""
        merged = []
        for row in rows:
            entry = dict(base[row]) if row < len(base) and isinstance(base[row], dict) else {}
            entry[key] = values_by_row.get(row)
            merged.append(entry)
        for entry in base[len(rows):]:
            merged.append(entry)
        return merged

    def _channel_config(self):
        table = self.channel_table
        header = table.verticalHeader()
        config = []
        titles = []
        time_syn_by_row = {}
        decode_param_by_row = {}
        rows = []
        for visual in range(table.rowCount()):
            row = header.logicalIndex(visual)
            rows.append(row)
            base = self._remote_entries[row] if row < len(self._remote_entries) else {}
            entry = dict(base) if isinstance(base, dict) else {}
            on = self._cell_checked(row, self.COL_ON)
            entry["Enable"] = on
            entry["SynchResolution"] = not self._cell_checked(row, self.COL_SYNC_RES)
            entry.pop("TimeSyn", None)
            entry.pop("deleyTimeMs", None)
            title = self._cell_text(row, self.COL_NAME)
            if row not in self._edited_titles:
                if row < len(self._titles_baseline):
                    title = self._titles_baseline[row]
                # else: a row added after the fetch keeps its shown name
            titles.append(title)
            time_syn_by_row[row] = self._combo_text(row, self.COL_SYNC_TIME)
            decode_param_by_row[row] = self._to_int(
                self._combo_text(row, self.COL_DELAY), self.DELAY_DEFAULT)
            entry.setdefault("ConnType", "SINGLE")
            entry.setdefault("EnCheckTime", True)
            entry.setdefault("TourIntv", 10)
            ip = format_ipv4(self._cell_text(row, self.COL_IP))
            # Only a live channel uses the single-connection slot.  Empty
            # or disabled slots must keep 0, as in the NVR's own config;
            # 1 with a null decoder makes some recorders crash.
            entry["SingleConnId"] = (
                "0x00000001" if (on and ip) else "0x00000000")
            raw_decoder = base.get("Decoder") if isinstance(base, dict) else None
            if isinstance(raw_decoder, list):
                decoders = [dict(item) for item in raw_decoder
                            if isinstance(item, dict)]
            elif isinstance(raw_decoder, dict):
                decoders = [dict(raw_decoder)]
            else:
                decoders = []
            if not ip:
                # Never persist a decoder with an empty address.  Keep a
                # missing Decoder member missing: the recorder uses that
                # form for unconfigured slots.
                if "Decoder" in entry:
                    entry["Decoder"] = None
            else:
                decoder = decoders[0] if decoders else {}
                protocol = self._combo_text(row, self.COL_PROTOCOL)
                decoder["ConfName"] = self._cell_text(row, self.COL_CONFNAME)
                if ip != format_ipv4(decoder.get("IPAddress")):
                    # The saved MAC/SN belong to the old camera.  Clear
                    # them so the NVR rediscovers the new device instead
                    # of rejecting a mismatched identity.
                    decoder["MacAddr"] = ""
                    decoder["SerialNo"] = ""
                decoder["IPAddress"] = ip
                decoder["Port"] = self._to_int(
                    self._cell_text(row, self.COL_PORT), 34567)
                channel_text = self._cell_text(row, self.COL_CHANNEL).strip()
                try:
                    decoder["Channel"] = max(0, int(channel_text) - 1)
                except (TypeError, ValueError):
                    decoder["Channel"] = 0
                decoder["UserName"] = self._cell_text(row, self.COL_USER) or "admin"
                decoder["PassWord"] = self._cell_text(row, self.COL_PASSWORD)
                decoder["Protocol"] = "TCP" if protocol == "NETIP" else protocol
                decoder["Enable"] = on
                decoder.setdefault("DevType", "IPC")
                decoder.setdefault("Interval", 10)
                decoder.setdefault("MacAddr", "")
                decoder.setdefault("MainRtspUrl", "")
                decoder.setdefault("SerialNo", "")
                decoder.setdefault("StreamType", "MAIN")
                decoder.setdefault("SubRtspUrl", "")
                decoder.setdefault("TransModel", 0)
                if decoders:
                    decoders[0] = decoder
                else:
                    decoders = [decoder]
                entry["Decoder"] = decoders
            config.append(entry)
        time_syn = self._merge_row_entries(
            self._time_syn, time_syn_by_row, "TimeSyn", rows)
        decode_param = self._merge_row_entries(
            self._decode_param, decode_param_by_row, "deleyTimeMs", rows)
        return {
            "channels": config,
            "titles": titles + list(self._titles[table.rowCount():]),
            "time_syn": time_syn,
            "decode_param": decode_param,
        }

    @staticmethod
    def _valid_ip(value, fallback):
        try:
            ipaddress.IPv4Address(str(value or "").strip())
        except (ipaddress.AddressValueError, ValueError):
            return fallback
        return str(value).strip()

    @staticmethod
    def _dig_netcfg(new_ip, mac, hostname, tcp_port, http_port, subnet, gateway):
        netcfg = {
            "GateWay": format_ip_set(gateway),
            "HostIP": format_ip_set(new_ip),
            "Submask": format_ip_set(subnet),
            "MAC": mac,
            "TCPPort": tcp_port,
            "HttpPort": http_port,
        }
        if hostname:
            netcfg["HostName"] = hostname
        return netcfg

    @staticmethod
    def _dig_set_ip_payload(channel, devtype, username, password, netcfg):
        return {
            "Name": "OPDIGSetIP",
            "OPDIGSetIP": {
                "Channel": channel,
                "devtype": devtype,
                "LoginCfg": {
                    "UserName": username,
                    "EncryptType": 1,
                    "Password": sofia_hash(password),
                },
                "Netcfg": netcfg,
            },
        }

    @staticmethod
    def _gateway_on_subnet(new_ip, subnet, gateway):
        """Keep the gateway in new_ip's subnet, preserving its host bits."""
        try:
            network = ipaddress.IPv4Network(
                "%s/%s" % (new_ip, subnet), strict=False)
        except (ipaddress.AddressValueError, ValueError):
            return gateway
        try:
            old = ipaddress.IPv4Address(str(gateway or "").strip())
        except (ipaddress.AddressValueError, ValueError):
            old = None
        if old is not None and old in network:
            return str(old)
        host = (int(old) & ~int(network.netmask)) if old is not None else 1
        base = int(network.network_address)
        for offset in (host, 1, 254, 2):
            value = base + offset
            if value > 0xFFFFFFFF:
                continue
            candidate = ipaddress.IPv4Address(value)
            if (candidate in network
                    and candidate != network.network_address
                    and candidate != network.broadcast_address
                    and candidate != ipaddress.IPv4Address(new_ip)):
                return str(candidate)
        return gateway

    def _dig_defaults(self, new_ip):
        subnet = self._valid_ip(self._subnet, "255.255.255.0")
        gateway = self._valid_ip(
            self._gateway, new_ip.rsplit(".", 1)[0] + ".1")
        return subnet, self._gateway_on_subnet(new_ip, subnet, gateway)

    def _build_dig_ip_payload_for_device(self, device, new_ip, row):
        entry = (self._remote_entries[row]
                 if row is not None and row < len(self._remote_entries) else {})
        decoder = self._decoder(entry) or {}
        mac = (str(device.get("MAC") or "").strip()
               or str(decoder.get("MacAddr") or "").strip())
        username = (self.username_input.text().strip()
                    or str(decoder.get("UserName") or "") or "admin")
        password = (self.password_input.text()
                    or str(decoder.get("PassWord") or ""))
        hostname = str(device.get("HostName") or "").strip()
        if not hostname:
            hostname = str(decoder.get("HostName") or "").strip()
        if not hostname and row is not None:
            hostname = self._cell_text(row, self.COL_CONFNAME)
        tcp_port = device.get("TCPPort") or decoder.get("Port") or 34567
        http_port = decoder.get("HttpPort") or 80
        devtype = str(decoder.get("DevType") or "IPC")
        subnet, gateway = self._dig_defaults(new_ip)
        netcfg = self._dig_netcfg(
            new_ip, mac, hostname, self._to_int(tcp_port, 34567),
            self._to_int(http_port, 80), subnet, gateway)
        channel = (self.channel_table.verticalHeader().visualIndex(row) + 1
                   if row is not None else 0)
        return self._dig_set_ip_payload(
            channel, devtype, username, password, netcfg)

    def _jobs_from_search(self, base_value):
        devices = [device for device in self._local_devices
                   if self._search_key(device) in self._search_checked
                   and format_ipv4(device.get("HostIP"))]
        jobs = []
        for offset, device in enumerate(devices):
            value = base_value + offset
            if value > 0xFFFFFFFF:
                break
            address = str(ipaddress.IPv4Address(value))
            key = self._search_key(device)
            jobs.append({
                "row": self._channel_row_for_device(device),
                "device": device,
                "search_key": key,
                "key": ("search", key, address),
                "ip": address,
            })
        return jobs

    def _provision_ips(self):
        if self._prov_active or self._thread is not None:
            self.provision_status.setText("Another operation is running.")
            return
        base = self.provision_ip_edit.value()
        if not base:
            self.provision_status.setText("Set a valid Start IP first.")
            return
        base_value = int(ipaddress.IPv4Address(base))
        jobs = self._jobs_from_search(base_value)
        if not jobs:
            self.provision_status.setText(
                "Check devices in the search list first.")
            return
        self._prov_queue = jobs
        self._prov_total = len(jobs)
        self._prov_done = 0
        self._prov_failed = 0
        self._prov_attempts = {}
        self._prov_active = True
        for job in jobs:
            self._set_search_row_brush(
                job["search_key"], PROVISION_ACTIVE_BRUSH)
        self.provision_button.setEnabled(False)
        self.provision_status.setText(
            "Provisioning %d device(s) from %s ..." % (self._prov_total, base))
        self._start_next_provision()

    def _start_next_provision(self):
        if not self._prov_queue:
            self._prov_active = False
            self._prov_current = None
            self.provision_button.setEnabled(True)
            self.provision_status.setText(
                "Provisioning done: %d ok, %d failed." % (
                    self._prov_done, self._prov_failed))
            return
        job = self._prov_queue.pop(0)
        self._prov_current = job
        key = job["key"]
        self._prov_attempts[key] = self._prov_attempts.get(key, 0) + 1
        self._set_search_row_brush(job["search_key"], PROVISION_ACTIVE_BRUSH)
        payload = self._build_dig_ip_payload_for_device(
            job["device"], job["ip"], job["row"])
        self._start(
            "dig_set_ip",
            lambda result, current=job: self._on_provision_reply(current, result),
            changes={"payload": payload})

    def _on_provision_reply(self, job, payload):
        reply = payload.get("OPDIGSetIP") if isinstance(payload, dict) else None
        ret = reply.get("Ret") if isinstance(reply, dict) else None
        if ret not in (100, 150, 515):
            reason = self._error_text(ret)
            if self._is_auth_failure(reason):
                self._provision_failed(job, reason)
            else:
                self._provision_retry(job, reason)
            return
        self._prov_done += 1
        device = job["device"]
        search_key = job["search_key"]
        if isinstance(device, dict):
            self._update_channel_device_ip(device, job["ip"])
            device["HostIP"] = job["ip"]
            new_key = self._search_key(device)
            if search_key and new_key != search_key:
                self._search_checked.discard(search_key)
                self._search_checked.add(new_key)
            row_search = self._search_device_row(search_key)
            if row_search is not None:
                check = self.search_table.item(row_search, 0)
                if check is not None:
                    check.setData(Qt.ItemDataRole.UserRole, new_key)
                cell = self.search_table.item(row_search, 1)
                if cell is not None:
                    cell.setText(job["ip"])
            self._set_search_row_brush(new_key, PROVISION_OK_BRUSH)
        self.provision_status.setText(
            "Provisioned %s" % (job["ip"]))

    def _provision_retry(self, job, reason):
        attempts = self._prov_attempts.get(job["key"], 0)
        label = job["search_key"]
        if attempts < self.NUMBER_ATTEMPTS:
            self._prov_queue.append(job)
            self.provision_status.setText(
                "%s failed (%s) — retry %d/%d ..." % (
                    label, reason, attempts + 1, self.NUMBER_ATTEMPTS))
        else:
            self._provision_failed(
                job, reason, timeout=self._is_timeout_failure(reason))

    def _provision_failed(self, job, reason, timeout=False):
        """Finish a provisioning job: red for errors, yellow for timeouts."""
        self._prov_failed += 1
        brush = PROVISION_ACTIVE_BRUSH if timeout else PROVISION_FAILED_BRUSH
        self._set_search_row_brush(job["search_key"], brush)
        self.provision_status.setText(
            "%s %s: %s" % (job["search_key"],
                           "timed out" if timeout else "failed", reason))

    def _apply_channels(self):
        config = self._channel_config()
        problems = self._validate_channels(config)
        if problems:
            QMessageBox.warning(
                self, "Digital channels",
                "Fix these channels before applying:\n\n"
                + "\n".join(problems[:12])
                + ("\n..." if len(problems) > 12 else ""))
            return
        baseline = self._remote_baseline
        items = []
        for index, entry in enumerate(config.get("channels") or []):
            old = baseline[index] if index < len(baseline) else None
            if old != entry:
                items.append((index, entry))
        config["channel_items"] = items
        if not self._edited_titles:
            # Titles are constructor data, not a bulk default: never
            # overwrite names that were not explicitly edited.
            config["titles"] = None
        elif config.get("titles") == self._titles_baseline:
            config["titles"] = None
        if config.get("time_syn") == self._time_syn_baseline:
            config["time_syn"] = None
        if config.get("decode_param") == self._decode_param_baseline:
            config["decode_param"] = None
        self._applied_config = config
        self._reload_pending = True
        self._start(
            "set_remote_devices", self._on_applied, changes=config)

    def _validate_channels(self, config):
        problems = []
        for index, entry in enumerate(config.get("channels") or []):
            label = "Channel %d" % (index + 1)
            if not isinstance(entry, dict):
                problems.append("%s: invalid entry" % label)
                continue
            decoder = self._decoder(entry)
            enabled = bool(entry.get("Enable"))
            ip = ""
            if isinstance(decoder, dict):
                ip = str(decoder.get("IPAddress") or "").strip()
            if enabled and not isinstance(decoder, dict):
                problems.append("%s: enabled without a camera" % label)
                continue
            if ip:
                try:
                    ipaddress.IPv4Address(ip)
                except (ipaddress.AddressValueError, ValueError):
                    problems.append("%s: invalid IP '%s'" % (label, ip))
            elif enabled:
                problems.append("%s: enabled without an IP" % label)
            if ip and isinstance(decoder, dict):
                try:
                    port = int(decoder.get("Port"))
                except (TypeError, ValueError):
                    port = 0
                if not 0 < port < 65536:
                    problems.append("%s: invalid port '%s'" % (
                        label, decoder.get("Port")))
        return problems

    @classmethod
    def _verify_applied(cls, config, actual):
        if not isinstance(config, dict) or not isinstance(actual, list):
            return []
        expected = config.get("channels") or []
        problems = []
        if len(actual) < len(expected):
            problems.append("NVR returned %d of %d channels" % (
                len(actual), len(expected)))
        for index, entry in enumerate(expected):
            if index >= len(actual) or not isinstance(entry, dict):
                continue
            got = actual[index] if isinstance(actual[index], dict) else {}
            label = "Channel %d" % (index + 1)
            if bool(entry.get("Enable")) != bool(got.get("Enable")):
                problems.append("%s: Enable did not persist" % label)
                continue
            if not entry.get("Enable"):
                continue
            want = cls._decoder(entry) or {}
            have = cls._decoder(got) or {}
            for key in ("IPAddress", "Port", "Channel"):
                want_value = want.get(key)
                have_value = have.get(key)
                if key == "IPAddress":
                    want_value = format_ipv4(want_value)
                    have_value = format_ipv4(have_value)
                if want_value != have_value:
                    problems.append(
                        "%s: %s is %r, expected %r" % (
                            label, key, have_value, want_value))
                    break
        return problems

    def _on_applied(self, payload):
        results = dict(payload) if isinstance(payload, dict) else {}
        verify = results.pop("Verify", None)
        failures = []
        ambiguous = False
        for name, reply in results.items():
            ret = reply.get("Ret") if isinstance(reply, dict) else None
            if ret in (100, 150, 515):
                continue
            if name == "RemoteDeviceV3" and ret is None:
                ambiguous = True
                continue
            failures.append("%s Ret=%s (%s)" % (
                name, ret, RESULT_CODES.get(ret, "unknown")))
        config = getattr(self, "_applied_config", None)
        self._applied_config = None
        mismatches = self._verify_applied(config, verify)
        self._reload_pending = True
        messages = []
        if failures:
            messages.append("Apply failed: " + ", ".join(failures))
        if mismatches:
            messages.append(
                "The NVR did not keep all channel changes:\n"
                + "\n".join(mismatches[:12])
                + ("\n..." if len(mismatches) > 12 else ""))
        if messages:
            QMessageBox.warning(self, "Digital channels",
                                "\n\n".join(messages))
            return
        if ambiguous:
            if isinstance(verify, list):
                self.provision_status.setText(
                    "Applied; the NVR restarted its channel manager.")
            else:
                self.provision_status.setText(
                    "Sent, but the NVR disconnected before confirming.")

    def showEvent(self, event):
        super().showEvent(event)
        screen = self.screen()
        if screen is None:
            return
        available = screen.availableGeometry()
        frame = max(0, self.frameGeometry().height() - self.height())
        self.resize(self.width(), max(self.minimumHeight(),
                                      available.height() - frame))
        geometry = self.frameGeometry()
        x = min(max(geometry.x(), available.left()),
                max(available.left(),
                    available.right() - geometry.width() + 1))
        self.move(x, available.top())

    def closeEvent(self, event):
        self._prov_active = False
        self._prov_current = None
        thread = self._thread
        self._thread = None
        if thread is not None:
            thread.wait(10000)
            thread.deleteLater()
        super().closeEvent(event)


class IpcUpgradeDialog(QDialog):
    """Read firmware versions and upgrade IPCs through the connected NVR.

    The camera is always reached through the NVR (NETIP forwarding); this
    dialog never opens a direct connection to an IPC behind the recorder.
    """

    COLUMNS = ("", "Ch", "Name", "IP", "Cloud ID", "Version",
               "Build date", "Cloud", "Status")
    COL_CHECK = 0
    COL_CH = 1
    COL_NAME = 2
    COL_IP = 3
    COL_CLOUD_ID = 4
    COL_VERSION = 5
    COL_BUILD = 6
    COL_CLOUD = 7
    COL_STATUS = 8
    WIDTHS = (30, 40, 140, 115, 160, 170, 140, 180)
    OK_CODES = (0, 100, 515)
    UPGRADE_STATES = {
        1: "Downloading",
        2: "Sending file",
        3: "File sent",
        4: "Upgrading",
        5: "Upgrade complete",
        6: "Complete",
        7: "Verifying",
        8: "Verify complete",
    }

    @classmethod
    def _state_text(cls, state):
        if state is None:
            return ""
        try:
            number = int(state)
        except (TypeError, ValueError):
            return str(state)
        return tr(cls.UPGRADE_STATES.get(number, str(number)))

    @classmethod
    def _terminal_state(cls, state):
        if state is None:
            return False
        try:
            number = int(state)
        except (TypeError, ValueError):
            text = str(state).lower()
            return any(word in text for word in (
                "complete", "success", "done", "finish"))
        return number in (5, 6, 8) or number > 8

    def __init__(self, device, username, password, parent=None):
        super().__init__(parent)
        self._device = dict(device)
        self._address = device.get("ip") or ""
        self._cloud_id = device.get("cloud_id") or ""
        self._rps = bool(device.get("rps", True))
        self._no_md5 = bool(device.get("no_md5"))
        self._port = int(device.get("tcp_port") or 34567)
        self._username = username
        self._password = password
        self._thread = None
        self._queue = []
        self._channels = []
        self._cloud = {}
        self._local_info = {}
        self._stage_progress = {}
        self._first_digital = 0
        self._active_channel = None
        self._closing = False
        self._updating_checks = False

        self.setWindowTitle(tr("IPC upgrade — %s") % (
            self._cloud_id or self._address))
        self.resize(1020, 600)

        self.table = QTableWidget(0, len(self.COLUMNS))
        self.table.setHorizontalHeaderLabels(
            [tr(column) for column in self.COLUMNS])
        self.table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(
            QTableWidget.SelectionMode.SingleSelection)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        header = self.table.horizontalHeader()
        for column, width in enumerate(self.WIDTHS):
            header.resizeSection(column, width)
        header.setStretchLastSection(True)
        self.table.itemChanged.connect(self._on_item_changed)
        self.table.itemSelectionChanged.connect(self._update_buttons)
        self.table.doubleClicked.connect(self._on_double_click)

        self.select_all_check = QCheckBox(tr("Select all"))
        self.select_all_check.setTristate(True)
        self.select_all_check.stateChanged.connect(self._toggle_all_checks)

        self.refresh_button = QPushButton(tr("Refresh versions"))
        self.refresh_button.setToolTip(
            tr("Read the firmware version and build date of every IPC "
               "through the NVR."))
        self.refresh_button.clicked.connect(self._refresh_versions)
        self.check_button = QPushButton(tr("Check marked"))
        self.check_button.setToolTip(
            tr("Ask the NVR to check its cloud service for a newer "
               "firmware for all marked IPCs."))
        self.check_button.clicked.connect(self._check_marked)
        self.check_all_button = QPushButton(tr("Check all"))
        self.check_all_button.clicked.connect(self._check_all)
        self.cloud_button = QPushButton(tr("Cloud upgrade"))
        self.cloud_button.setToolTip(
            tr("Start the cloud upgrade for all marked IPCs with an "
               "available update."))
        self.cloud_button.clicked.connect(self._cloud_upgrade)
        self.local_button = QPushButton(tr("Local upgrade..."))
        self.local_button.setToolTip(
            tr("Send a firmware file to all marked IPCs through the NVR."))
        self.local_button.clicked.connect(self._local_upgrade)
        self.close_button = QPushButton(tr("Close"))
        self.close_button.clicked.connect(self.close)

        top = QHBoxLayout()
        top.addWidget(self.select_all_check)
        top.addWidget(self.refresh_button)
        top.addWidget(self.check_button)
        top.addWidget(self.check_all_button)
        top.addWidget(self.cloud_button)
        top.addWidget(self.local_button)
        top.addStretch(1)
        top.addWidget(self.close_button)

        hint = QLabel(tr(
            "Versions and firmware are forwarded by the NVR. "
            "Cameras behind the recorder are not contacted directly."))
        hint.setWordWrap(True)
        hint.setStyleSheet("color: palette(mid);")

        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setVisible(False)
        self.status = QLabel(tr("Loading channels..."))
        self.status.setWordWrap(True)

        layout = QVBoxLayout(self)
        layout.addLayout(top)
        layout.addWidget(hint)
        layout.addWidget(self.table, 1)
        layout.addWidget(self.progress)
        layout.addWidget(self.status)

        self._update_buttons()
        self._start("ipc_channels", self._on_channels)

    @staticmethod
    def _decoder(entry):
        decoder = entry.get("Decoder") if isinstance(entry, dict) else None
        if isinstance(decoder, dict):
            return decoder
        if (isinstance(decoder, list) and decoder
                and isinstance(decoder[0], dict)):
            return decoder[0]
        return None

    @classmethod
    def _cloud_has_update(cls, value):
        if isinstance(value, str):
            try:
                parsed = json.loads(value)
            except (TypeError, ValueError):
                return bool(value.strip())
            value = parsed
        if isinstance(value, dict):
            for key in ("FileName", "Date", "Version", "UpgradeVersion",
                        "ChangeLog", "Modules"):
                if value.get(key):
                    return True
            for key, child in value.items():
                if key in ("Ret", "SessionID", "Name", "FileSize",
                           "FileLevel", "DevID", "UUID"):
                    continue
                if cls._cloud_has_update(child):
                    return True
        elif isinstance(value, list):
            return any(cls._cloud_has_update(child) for child in value)
        return False

    @classmethod
    def _fields(cls, value, version_keys, build_keys):
        version = ""
        build = ""
        if isinstance(value, str):
            try:
                parsed = json.loads(value)
            except (TypeError, ValueError):
                parsed = None
            if isinstance(parsed, (dict, list)):
                return cls._fields(parsed, version_keys, build_keys)
        if isinstance(value, dict):
            for key in version_keys:
                candidate = value.get(key)
                if (candidate is not None
                        and str(candidate).strip()):
                    version = str(candidate).strip()
                    break
            for key in build_keys:
                candidate = value.get(key)
                if (candidate is not None
                        and str(candidate).strip()):
                    build = str(candidate).strip()
                    break
            if not version or not build:
                for key, child in value.items():
                    if key in ("Ret", "SessionID", "Name"):
                        continue
                    child_version, child_build = cls._fields(
                        child, version_keys, build_keys)
                    version = version or child_version
                    build = build or child_build
                    if version and build:
                        break
        elif isinstance(value, list):
            for child in value:
                child_version, child_build = cls._fields(
                    child, version_keys, build_keys)
                version = version or child_version
                build = build or child_build
                if version and build:
                    break
        return version, build

    @classmethod
    def _local_fields(cls, reply):
        version, build = cls._fields(
            reply,
            ("SoftWareVersion", "SoftwareVersion", "FirmwareVersion",
             "Version"),
            ("BuildTime", "BuildDate", "Date"))
        return version, normalize_build_time(build) or build

    @classmethod
    def _cloud_object(cls, result):
        reply = result.get("reply") if isinstance(result, dict) else None
        if not isinstance(reply, dict):
            return None
        value = (reply.get("OPVersionRep")
                 or reply.get("OPVersionList"))
        return value or reply

    def _cloud_same_as_local(self, channel, value):
        try:
            key = int(channel)
        except (TypeError, ValueError):
            key = channel
        local_version, local_build = self._local_info.get(
            key, ("", ""))
        if not local_version and not local_build:
            return False
        version, build = self._fields(
            value,
            ("UpgradeVersion", "Version", "FileName", "SoftWareVersion"),
            ("Date", "BuildTime", "BuildDate", "ReleaseDate"))
        if build and local_build:
            try:
                cloud_time = datetime.strptime(
                    normalize_build_time(build), "%Y-%m-%d %H:%M:%S")
                local_time = datetime.strptime(
                    normalize_build_time(local_build), "%Y-%m-%d %H:%M:%S")
                if cloud_time <= local_time:
                    return True
            except (TypeError, ValueError):
                pass
        if version and local_version:
            cloud_text = version.strip().lower()
            local_text = local_version.strip().lower()
            if cloud_text == local_text:
                return True
            if local_text and (
                    local_text in cloud_text
                    or cloud_text in local_text):
                return True
        return False

    @classmethod
    def _cloud_fields(cls, value):
        version, build = cls._fields(
            value,
            ("FileName", "UpgradeVersion", "Version", "SoftWareVersion"),
            ("Date", "BuildTime", "BuildDate", "ReleaseDate"))
        parts = []
        if version:
            parts.append(version)
        if build:
            parts.append(normalize_build_time(build) or build)
        if parts:
            return " / ".join(parts)
        text = json.dumps(value, ensure_ascii=False)
        return text[:80] + ("..." if len(text) > 80 else "")

    @staticmethod
    def _size_text(value):
        try:
            value = int(value)
        except (TypeError, ValueError):
            return ""
        for unit in ("B", "KB", "MB", "GB"):
            if value < 1024 or unit == "GB":
                if unit == "B":
                    return "%d %s" % (value, unit)
                return "%.1f %s" % (value, unit)
            value /= 1024.0
        return ""

    @staticmethod
    def _error_text(ret):
        if ret is None:
            return tr("No reply")
        return "%s (Ret=%s)" % (RESULT_CODES.get(ret, tr("error")), ret)

    def _row_for_channel(self, channel):
        try:
            channel = int(channel)
        except (TypeError, ValueError):
            return None
        for row, item in enumerate(self._channels):
            if item.get("channel") == channel:
                return row
        return None

    def _row_for_progress(self, channel):
        try:
            number = int(channel)
        except (TypeError, ValueError):
            return None
        row = self._row_for_channel(self._first_digital + number)
        if row is not None:
            return row
        return self._row_for_channel(number)

    def _set_cell(self, row, column, text, color=None):
        if row is None or not (0 <= row < self.table.rowCount()):
            return
        item = self.table.item(row, column)
        if item is None:
            item = QTableWidgetItem()
            self.table.setItem(row, column, item)
        item.setText("" if text is None else str(text))
        if color:
            item.setForeground(QBrush(QColor(color)))

    def _set_tooltip(self, row, column, value):
        if row is None or not (0 <= row < self.table.rowCount()):
            return
        item = self.table.item(row, column)
        if item is None:
            return
        if isinstance(value, (dict, list)):
            text = json.dumps(value, indent=2, ensure_ascii=False)
        else:
            text = str(value or "")
        item.setToolTip(text)

    def _start(self, action, handler, changes=None, on_failed=None,
               active_channel=None):
        if self._thread is not None:
            self._queue.append(
                (action, handler, changes, on_failed, active_channel))
            return
        self._active_channel = active_channel
        if active_channel is not None:
            row = self._row_for_channel(active_channel)
            label = (tr("Cloud upgrade...")
                     if action == "ipc_cloud_upgrade"
                     else tr("Uploading..."))
            self._set_cell(row, self.COL_STATUS, label, "#EF6C00")
        thread = NetipThread(
            action, self._address, self._username, self._password,
            cloud_id=self._cloud_id, rps=self._rps, changes=changes,
            port=self._port, parent=self, no_md5=self._no_md5)
        thread.fetched.connect(handler)
        thread.applied.connect(handler)
        thread.progress.connect(self._on_progress)
        thread.ipc_progress.connect(self._on_ipc_progress)
        thread.failed.connect(on_failed or self._on_failed)
        thread.finished.connect(self._on_finished)
        self._thread = thread
        self.progress.setRange(0, 0)
        self.progress.setVisible(True)
        self._update_buttons()
        thread.start()

    def _on_finished(self):
        thread = self._thread
        self._thread = None
        if thread is not None:
            thread.deleteLater()
        if self._queue:
            (action, handler, changes, on_failed,
             active_channel) = self._queue.pop(0)
            self._start(action, handler, changes, on_failed,
                        active_channel)
            return
        self.progress.setRange(0, 100)
        self.progress.setVisible(False)
        self._update_buttons()

    def _checked_channels(self):
        if self._updating_checks:
            return []
        checked = []
        for row, channel in enumerate(self._channels):
            if row >= self.table.rowCount():
                break
            item = self.table.item(row, self.COL_CHECK)
            if (item is not None
                    and item.checkState() == Qt.CheckState.Checked):
                checked.append(channel)
        return checked

    def _marked_connected_channels(self):
        return [channel for channel in self._checked_channels()
                if channel.get("enabled")]

    def _on_item_changed(self, item):
        if item is None or item.column() != self.COL_CHECK:
            return
        if self._updating_checks:
            return
        self._update_select_all_state()
        self._update_buttons()

    def _on_double_click(self, index):
        if self._thread is not None:
            return
        if (index.isValid()
                and 0 <= index.row() < len(self._channels)
                and self._channels[index.row()]["enabled"]):
            item = self.table.item(index.row(), self.COL_CHECK)
            if item is not None:
                item.setCheckState(Qt.CheckState.Checked)
        self._check_marked()

    def _toggle_all_checks(self, state):
        if self._updating_checks:
            return
        checked = int(state) != 0
        self._set_all_checks(checked)

    def _set_all_checks(self, checked):
        self._updating_checks = True
        state = (Qt.CheckState.Checked if checked
                 else Qt.CheckState.Unchecked)
        try:
            for row in range(self.table.rowCount()):
                item = self.table.item(row, self.COL_CHECK)
                if item is not None:
                    item.setCheckState(state)
        finally:
            self._updating_checks = False
        self._update_select_all_state()
        self._update_buttons()

    def _update_select_all_state(self):
        if self._updating_checks:
            return
        total = len(self._channels)
        checked = len(self._checked_channels())
        self._updating_checks = True
        try:
            if total and checked == total:
                state = Qt.CheckState.Checked
            elif checked:
                state = Qt.CheckState.PartiallyChecked
            else:
                state = Qt.CheckState.Unchecked
            self.select_all_check.setCheckState(state)
        finally:
            self._updating_checks = False

    def _update_buttons(self):
        busy = self._thread is not None
        checked = self._checked_channels()
        connected = [channel for channel in checked
                     if channel.get("enabled")]
        cloud_ready = any(
            self._cloud.get(channel["channel"])
            and self._cloud_has_update(
                self._cloud_object(self._cloud[channel["channel"]]))
            and not self._cloud_same_as_local(
                channel["channel"],
                self._cloud_object(self._cloud[channel["channel"]]))
            for channel in connected)
        self.refresh_button.setEnabled(
            not busy and bool(self._channels))
        self.check_button.setEnabled(not busy and bool(connected))
        self.check_all_button.setEnabled(
            not busy and bool(self._channels))
        self.cloud_button.setEnabled(not busy and cloud_ready)
        self.local_button.setEnabled(not busy and bool(connected))
        self.select_all_check.setEnabled(bool(self._channels))
        self.close_button.setEnabled(True)

    def _on_progress(self, text):
        self.status.setText(text)
        match = re.search(r"(\d+(?:\.\d+)?)\s*%", str(text or ""))
        if match:
            self.progress.setRange(0, 100)
            self.progress.setVisible(True)
            try:
                self.progress.setValue(int(float(match.group(1))))
            except ValueError:
                pass

    @staticmethod
    def _percent(value):
        try:
            number = float(value)
        except (TypeError, ValueError):
            return None
        return max(0, min(100, int(round(number))))

    def _on_ipc_progress(self, payload):
        if not isinstance(payload, dict):
            return
        channel = payload.get("channel")
        active = self._active_channel
        if active is not None:
            index = active - self._first_digital
            accepted = {
                active, index, active + 1, index + 1,
            }
            if 0 <= active < 31:
                accepted.add(1 << active)
            if 0 <= index < 31:
                accepted.add(1 << index)
            try:
                payload_channel = int(channel)
            except (TypeError, ValueError):
                payload_channel = None
            if (payload_channel is not None
                    and payload_channel not in accepted):
                # A dedicated upgrade connection carries only this
                # channel's events; the NVR may number it as a digital
                # index, 1-based channel or bitmask, so keep it on the
                # active row instead of dropping the progress.
                channel = active
        row = None
        if active is not None:
            row = self._row_for_channel(active)
        if row is None:
            row = self._row_for_progress(channel)
        if row is None:
            return
        if payload.get("stage") == "started":
            self._set_cell(row, self.COL_STATUS,
                           tr("Cloud upgrade..."), "#EF6C00")
            self.status.setText(tr(
                "Waiting for the NVR to report upgrade progress..."))
            return
        if payload.get("stage") == "waiting":
            self._set_cell(row, self.COL_STATUS,
                           tr("Waiting for NVR..."), "#EF6C00")
            self.status.setText(tr(
                "Waiting for the NVR to report upgrade progress..."))
            return
        download = self._percent(payload.get("download"))
        upgrade = self._percent(payload.get("upgrade"))
        process = self._percent(payload.get("process"))
        ret = payload.get("ret")
        state = payload.get("state")
        msgid = payload.get("msgid")
        ret_progress = None
        if ret is not None:
            try:
                raw_ret = float(ret)
            except (TypeError, ValueError):
                raw_ret = None
            if (raw_ret is not None
                    and 0 < raw_ret <= 100):
                ret_progress = int(round(raw_ret))
        if (msgid != 2258 and process is None and download is None
                and upgrade is None and ret_progress is not None):
            process = ret_progress
        is_progress = (
            msgid in (2256, 2257)
            or (msgid != 2258
                and any(value is not None
                        for value in (download, upgrade, process))))
        if (ret is not None and ret not in (0, 100, 515)
                and not is_progress):
            self._set_cell(row, self.COL_STATUS,
                           self._error_text(ret), "#C62828")
            self.status.setText(
                tr("Cloud upgrade failed: %s") % self._error_text(ret))
            return
        channel_key = None
        name = ""
        if 0 <= row < len(self._channels):
            channel_key = self._channels[row].get("channel")
            name = self._channels[row].get("name") or ""
        if channel_key is None:
            return
        stages = self._stage_progress.setdefault(
            channel_key, {"download": None, "upgrade": None})
        if msgid == 2256:
            stage_value = (download if download is not None
                           else ret_progress if ret_progress is not None
                           else process)
            if stage_value is not None:
                stages["download"] = stage_value
        elif msgid == 2257:
            stage_value = (upgrade if upgrade is not None
                           else ret_progress if ret_progress is not None
                           else process)
            if stage_value is not None:
                stages["upgrade"] = stage_value
        else:
            if upgrade is not None:
                stages["upgrade"] = upgrade
            elif download is not None:
                stages["download"] = download
        parts = []
        if stages.get("download") is not None:
            parts.append(tr("Download: %d%%") % stages["download"])
        if stages.get("upgrade") is not None:
            parts.append(tr("Upgrade: %d%%") % stages["upgrade"])
        if parts:
            text = "  ".join(parts)
        elif process is not None:
            text = tr("Progress %d%%") % process
        elif state is not None:
            text = tr("State: %s") % self._state_text(state)
        else:
            return
        if stages.get("upgrade") is not None:
            percent = 50 + stages["upgrade"] // 2
        elif stages.get("download") is not None:
            percent = stages["download"] // 2
        elif process is not None:
            percent = process
        else:
            percent = None
        self._set_cell(row, self.COL_STATUS, text, "#EF6C00")
        self.status.setText(
            ("%s: %s" % (name, text)) if name else text)
        if percent is not None:
            self.progress.setRange(0, 100)
            self.progress.setVisible(True)
            self.progress.setValue(percent)

    def _on_failed(self, text):
        self.status.setText(text)
        channel = self._active_channel
        self._active_channel = None
        if channel is not None:
            row = self._row_for_channel(channel)
            self._set_cell(row, self.COL_STATUS, str(text), "#C62828")
            for pending in self._queue:
                pending_channel = pending[4]
                if pending_channel is None:
                    continue
                pending_row = self._row_for_channel(pending_channel)
                self._set_cell(pending_row, self.COL_STATUS,
                               tr("Cancelled"), "#C62828")
            self._queue.clear()
        if self.isVisible() and not self._closing:
            QMessageBox.warning(self, tr("IPC upgrade"), text)

    def _on_channels(self, payload):
        devices = payload.get("remote_devices") if isinstance(payload, dict) else None
        if not isinstance(devices, list):
            self.status.setText(
                tr("Unexpected reply for NetWork.RemoteDeviceV3."))
            return
        titles = payload.get("channel_titles") or []
        if not isinstance(titles, list):
            titles = []
        statuses = payload.get("chn_status") or []
        if not isinstance(statuses, list):
            statuses = []
        system = payload.get("system")
        if not isinstance(system, dict):
            system = {}
        try:
            video_in = int(str(system.get("VideoInChannel") or 0), 0)
        except (TypeError, ValueError):
            video_in = 0
        try:
            dig_count = int(str(system.get("DigChannel") or 0), 0)
        except (TypeError, ValueError):
            dig_count = 0
        title_count = len(titles)
        status_count = len(statuses) if isinstance(statuses, list) else 0
        remote_count = len(devices)
        count = status_count or remote_count
        # Digital channels follow the analog inputs.  This mirrors the
        # XMEye IPC update page and keeps hybrid DVR channel numbers right.
        if video_in > 0 and title_count > video_in:
            first_digital = video_in
        elif dig_count > 0 and title_count >= dig_count:
            first_digital = title_count - dig_count
        elif count >= title_count:
            first_digital = 0
        else:
            first_digital = title_count - count
        first_digital = max(0, first_digital)
        self._first_digital = first_digital
        digital_slots = min(dig_count, count) if dig_count > 0 else count
        if digital_slots <= 0:
            digital_slots = count
        self._channels = []
        self._cloud.clear()
        self._local_info.clear()
        self._stage_progress.clear()
        table = self.table
        self._updating_checks = True
        table.setUpdatesEnabled(False)
        for index in range(digital_slots):
            remote = devices[index] if index < remote_count else {}
            if not isinstance(remote, dict):
                remote = {}
            status = statuses[index] if index < status_count else {}
            if not isinstance(status, dict):
                status = {}
            decoder = self._decoder(remote) or {}
            channel = first_digital + index
            configured = bool(remote.get("Enable")) or bool(decoder)
            if not configured:
                continue
            state = str(status.get("Status") or "").strip()
            connected = state.lower() == "connected"
            if not status_count:
                connected = bool(remote.get("Enable"))
            name = str(
                status.get("ChnName")
                or (titles[channel] if 0 <= channel < len(titles) else "")
                or decoder.get("ConfName")
                or "Channel %d" % (channel + 1)).strip()
            address = format_ipv4(decoder.get("IPAddress")) or ""
            cloud_id = ""
            for key in ("CloudID", "CloudId", "P2PID", "P2PId",
                        "UUID", "CloudCode", "SerialNo",
                        "SerialNumber", "SN", "CloudIDStr"):
                value = decoder.get(key)
                if value:
                    cloud_id = str(value).strip()
                    break
            self._channels.append({
                "channel": channel,
                "name": name,
                "ip": address,
                "cloud_id": cloud_id,
                "enabled": connected,
                "status": state,
            })
        table.setRowCount(len(self._channels))
        for row, channel in enumerate(self._channels):
            if channel["enabled"]:
                state_text = tr("Waiting")
            elif channel["status"]:
                state_text = tr(channel["status"])
            else:
                state_text = tr("Disconnected")
            check = QTableWidgetItem()
            check.setFlags(
                Qt.ItemFlag.ItemIsUserCheckable
                | Qt.ItemFlag.ItemIsEnabled
                | Qt.ItemFlag.ItemIsSelectable)
            check.setCheckState(
                Qt.CheckState.Checked if channel["enabled"]
                else Qt.CheckState.Unchecked)
            table.setItem(row, self.COL_CHECK, check)
            values = (
                str(channel["channel"] + 1),
                channel["name"],
                channel["ip"],
                channel.get("cloud_id") or "",
                "",
                "",
                "",
                state_text,
            )
            for column, value in enumerate(values, start=self.COL_CH):
                item = QTableWidgetItem(value)
                if not channel["enabled"]:
                    item.setForeground(QBrush(QColor("#9E9E9E")))
                if column == self.COL_CLOUD_ID and value:
                    item.setToolTip(str(value))
                table.setItem(row, column, item)
        table.setUpdatesEnabled(True)
        self._updating_checks = False
        if self._channels:
            table.selectRow(0)
        self._update_select_all_state()
        channels = [item["channel"] for item in self._channels
                    if item["enabled"]]
        if channels:
            self._queue.append((
                "ipc_versions", self._on_versions,
                {"channels": channels}, None, None))
        elif self._channels:
            self.status.setText(tr("No connected IPC channels."))
        else:
            self.status.setText(tr("No IPC channels found."))
        self._update_buttons()

    def _on_versions(self, payload):
        results = (payload.get("ipc_versions")
                   if isinstance(payload, dict) else None)
        if not isinstance(results, dict):
            self.status.setText(tr("Unexpected reply for IPC versions."))
            return
        found = 0
        for channel, reply in results.items():
            row = self._row_for_channel(channel)
            if row is None:
                continue
            version, build = self._local_fields(reply)
            try:
                key = int(channel)
            except (TypeError, ValueError):
                key = channel
            self._local_info[key] = (version, build)
            ret = reply.get("Ret") if isinstance(reply, dict) else None
            if version or build:
                self._set_cell(row, self.COL_VERSION, version or "—")
                self._set_cell(row, self.COL_BUILD, build or "—")
                self._set_cell(row, self.COL_STATUS, tr("Ready"),
                               "#2E7D32")
                self._set_tooltip(row, self.COL_VERSION, reply)
                found += 1
            elif ret == 100:
                self._set_cell(row, self.COL_STATUS,
                               tr("No version info"), "#EF6C00")
            else:
                self._set_cell(row, self.COL_STATUS,
                               self._error_text(ret), "#C62828")
        self.status.setText(tr("Versions read for %d channel(s).") % found)

    def _refresh_versions(self):
        channels = [item["channel"] for item in self._channels
                    if item["enabled"]]
        if channels:
            self._start("ipc_versions", self._on_versions,
                        changes={"channels": channels})
        elif self._channels:
            self.status.setText(tr("No connected IPC channels."))

    def _check_marked(self):
        channels = [channel["channel"]
                    for channel in self._marked_connected_channels()]
        if not channels:
            self.status.setText(tr("Mark at least one connected IPC channel."))
            return
        self._start("ipc_cloud_check", self._on_cloud,
                    changes={"channels": channels})

    def _check_all(self):
        self._set_all_checks(True)
        channels = [item["channel"] for item in self._channels
                    if item["enabled"]]
        if channels:
            self._start("ipc_cloud_check", self._on_cloud,
                        changes={"channels": channels})
        elif self._channels:
            self.status.setText(tr("No connected IPC channels."))

    def _on_cloud(self, payload):
        results = payload.get("ipc_cloud") if isinstance(payload, dict) else None
        if not isinstance(results, dict):
            self.status.setText(tr("Unexpected reply for the cloud check."))
            return
        available = 0
        for channel, result in results.items():
            row = self._row_for_channel(channel)
            if row is None:
                continue
            try:
                key = int(channel)
            except (TypeError, ValueError):
                key = channel
            reply = result.get("reply") if isinstance(result, dict) else None
            ret = reply.get("Ret") if isinstance(reply, dict) else None
            if ret is not None:
                try:
                    ret = int(ret)
                except (TypeError, ValueError):
                    pass
            value = self._cloud_object(result)
            if ret == 0:
                ret = 100
            if isinstance(ret, int) and 0 <= ret < 100:
                self._set_cell(row, self.COL_CLOUD,
                               tr("In progress %d%%") % ret, "#EF6C00")
                self._cloud.pop(key, None)
                continue
            if ret == 0x206 and not self._cloud_has_update(value):
                self._set_cell(row, self.COL_CLOUD,
                               tr("Latest firmware"), "#2E7D32")
                self._cloud[key] = result
                continue
            if ret != 100:
                self._set_cell(row, self.COL_CLOUD,
                               self._error_text(ret), "#C62828")
                self._cloud.pop(key, None)
                continue
            if (not self._cloud_has_update(value)
                    or self._cloud_same_as_local(channel, value)):
                self._set_cell(row, self.COL_CLOUD,
                               tr("Latest firmware"), "#2E7D32")
                self._cloud[key] = result
                continue
            self._set_cell(row, self.COL_CLOUD,
                           self._cloud_fields(value), "#EF6C00")
            self._set_tooltip(row, self.COL_CLOUD, value)
            self._cloud[key] = result
            available += 1
        self.status.setText(
            tr("Cloud check finished: %d update(s) available.") % available)

    def _cloud_upgrade(self):
        marked = self._marked_connected_channels()
        if not marked:
            self.status.setText(tr("Mark at least one connected IPC channel."))
            return
        ready = []
        for channel in marked:
            result = self._cloud.get(channel["channel"])
            if not result:
                continue
            reply = result.get("reply") if isinstance(result, dict) else None
            ret = reply.get("Ret") if isinstance(reply, dict) else None
            value = self._cloud_object(result)
            if (ret == 100 and self._cloud_has_update(value)
                    and not self._cloud_same_as_local(
                        channel["channel"], value)):
                ready.append(channel)
        if not ready:
            QMessageBox.information(
                self, tr("IPC upgrade"),
                tr("No cloud update is available for the marked channels."))
            return
        names = ", ".join(
            channel["name"] for channel in ready[:4])
        if len(ready) > 4:
            names += ", ..."
        answer = QMessageBox.question(
            self, tr("Cloud upgrade"),
            tr("Start the cloud upgrade for %d marked IPC(s)?\n\n%s\n\n"
               "The cameras will reboot after the upgrade.") % (
                   len(ready), names))
        if answer != QMessageBox.StandardButton.Yes:
            return
        for index, channel in enumerate(ready):
            row = self._row_for_channel(channel["channel"])
            self._set_cell(row, self.COL_STATUS, tr("Queued..."),
                           "#EF6C00")
            if index == 0:
                self._set_cell(row, self.COL_STATUS,
                               tr("Cloud upgrade..."), "#EF6C00")
                self._start(
                    "ipc_cloud_upgrade", self._on_cloud_upgrade,
                    changes={"channel": channel["channel"]},
                    active_channel=channel["channel"])
            else:
                self._queue.append((
                    "ipc_cloud_upgrade", self._on_cloud_upgrade,
                    {"channel": channel["channel"]}, None,
                    channel["channel"]))

    def _cancel_pending_cloud(self):
        for pending in self._queue:
            pending_channel = pending[4]
            if pending_channel is None:
                continue
            pending_row = self._row_for_channel(pending_channel)
            self._set_cell(pending_row, self.COL_STATUS,
                           tr("Cancelled"), "#C62828")
        self._queue.clear()

    def _on_cloud_upgrade(self, payload):
        result = (payload.get("ipc_cloud_upgrade")
                  if isinstance(payload, dict) else None)
        if not isinstance(result, dict):
            return
        channel = result.get("channel")
        row = self._row_for_channel(channel)
        self._active_channel = None
        reply = result.get("reply") or {}
        ret = result.get("ret")
        if ret is None:
            ret = reply.get("Ret") if isinstance(reply, dict) else None
        if ret is not None:
            try:
                ret = int(ret)
            except (TypeError, ValueError):
                pass
        state = result.get("state")
        if state is None:
            state = reply.get("State") if isinstance(reply, dict) else None
        stage = result.get("stage")
        msgid = result.get("msgid")
        detail = ""
        if state is not None:
            detail = " (%s)" % self._state_text(state)
        state_terminal = self._terminal_state(state)
        ret_progress = (
            isinstance(ret, int) and 0 <= ret <= 100)
        hard_error = (
            ret is not None
            and ret not in self.OK_CODES
            and (stage == "start" or not ret_progress))
        if ret == 0x206:
            self._set_cell(row, self.COL_STATUS,
                           tr("Latest firmware"), "#2E7D32")
            self.status.setText(
                tr("The NVR reports no update for this channel."))
            return
        if hard_error or (stage == "start" and ret is None):
            self._set_cell(row, self.COL_STATUS,
                           self._error_text(ret), "#C62828")
            message = tr("Cloud upgrade failed: %s") % self._error_text(ret)
            if stage == "start":
                self._cancel_pending_cloud()
                message += " " + tr("Remaining channels cancelled.")
            self.status.setText(message)
            return
        if stage in ("no-progress", "timeout"):
            if stage == "timeout":
                self._set_cell(row, self.COL_STATUS,
                               tr("Timed out"), "#C62828")
                self.status.setText(tr(
                    "Cloud upgrade timed out; the remaining channels "
                    "were cancelled.") + detail)
            else:
                self._set_cell(row, self.COL_STATUS,
                               tr("No progress"), "#EF6C00")
                self.status.setText(tr(
                    "Cloud upgrade started, but the NVR did not report "
                    "progress.") + detail)
            self._cancel_pending_cloud()
            return
        if msgid == 2258 or stage == "finish":
            if (ret in self.OK_CODES or ret is None
                    or state_terminal):
                self._set_cell(row, self.COL_STATUS,
                               tr("Cloud upgrade finished"), "#2E7D32")
                self.status.setText(
                    tr("Cloud upgrade finished.") + detail)
                self.progress.setValue(100)
            else:
                self._set_cell(row, self.COL_STATUS,
                               self._error_text(ret), "#C62828")
                message = (tr("Cloud upgrade failed: %s")
                           % self._error_text(ret))
                self._cancel_pending_cloud()
                self.status.setText(
                    message + " " + tr("Remaining channels cancelled."))
            return
        self._set_cell(row, self.COL_STATUS,
                       tr("Cloud upgrade started"), "#2E7D32")
        self.status.setText(
            tr("Cloud upgrade started. The camera will reboot.") + detail)

    def _local_upgrade(self):
        marked = self._marked_connected_channels()
        if not marked:
            self.status.setText(tr("Mark at least one connected IPC channel."))
            return
        settings = QSettings("xmdm3", "xmdms")
        start_dir = settings.value("ipc_firmware_dir", "", type=str)
        path, _ = QFileDialog.getOpenFileName(
            self, tr("Select IPC firmware"), start_dir,
            tr("Firmware files (*.bin *.img *.zip);;All files (*)"))
        if not path:
            return
        settings.setValue("ipc_firmware_dir", os.path.dirname(path))
        try:
            size = os.path.getsize(path)
        except OSError as error:
            QMessageBox.warning(self, tr("IPC upgrade"), str(error))
            return
        if size <= 0:
            QMessageBox.warning(
                self, tr("IPC upgrade"),
                tr("The selected firmware file is empty."))
            return
        names = ", ".join(channel["name"] for channel in marked[:4])
        if len(marked) > 4:
            names += ", ..."
        answer = QMessageBox.question(
            self, tr("Local IPC upgrade"),
            tr("Send %s (%s) to %d marked IPC(s)?\n\n%s\n\n"
               "The NVR will forward the firmware to the cameras. "
               "The cameras will reboot after the upgrade.") % (
                   os.path.basename(path), self._size_text(size),
                   len(marked), names))
        if answer != QMessageBox.StandardButton.Yes:
            return
        for index, channel in enumerate(marked):
            row = self._row_for_channel(channel["channel"])
            self._set_cell(row, self.COL_STATUS, tr("Queued..."),
                           "#EF6C00")
            if index == 0:
                self._set_cell(row, self.COL_STATUS,
                               tr("Uploading..."), "#EF6C00")
                self.progress.setValue(0)
                self._start(
                    "ipc_file_upgrade", self._on_local_upgrade,
                    changes={"channel": channel["channel"],
                             "filename": path},
                    active_channel=channel["channel"])
            else:
                self._queue.append((
                    "ipc_file_upgrade", self._on_local_upgrade,
                    {"channel": channel["channel"], "filename": path},
                    None, channel["channel"]))

    def _on_local_upgrade(self, payload):
        result = (payload.get("ipc_file_upgrade")
                  if isinstance(payload, dict) else None)
        if not isinstance(result, dict):
            return
        channel = result.get("channel")
        row = self._row_for_channel(channel)
        self._active_channel = None
        reply = result.get("reply") or {}
        ret = reply.get("Ret") if isinstance(reply, dict) else None
        stage = result.get("stage")
        if ret in self.OK_CODES:
            if stage == "finish":
                self._set_cell(row, self.COL_STATUS,
                               tr("Upload complete"), "#2E7D32")
                self.status.setText(
                    tr("Firmware sent to the camera. "
                       "It is rebooting after the upgrade."))
                self.progress.setValue(100)
            else:
                self._set_cell(row, self.COL_STATUS,
                               tr("Uploading..."), "#EF6C00")
        else:
            self._set_cell(row, self.COL_STATUS,
                           self._error_text(ret), "#C62828")
            self.status.setText(
                tr("IPC upgrade failed: %s") % self._error_text(ret))
            self.progress.setVisible(False)

    def closeEvent(self, event):
        self._closing = True
        self._queue.clear()
        thread = self._thread
        self._thread = None
        if thread is not None:
            thread.cancel()
            thread.wait(10000)
            thread.deleteLater()
        super().closeEvent(event)


def alaw_to_linear(value):
    value ^= 0x55
    sign = value & 0x80
    exponent = (value & 0x70) >> 4
    mantissa = value & 0x0F
    sample = mantissa << 4
    if exponent == 0:
        sample += 8
    elif exponent == 1:
        sample += 0x108
    else:
        sample += 0x108
        sample <<= exponent - 1
    return sample if sign else -sample


ALAW_TABLE = tuple(alaw_to_linear(value) for value in range(256))


class LiveStreamDevice(QIODevice):
    """QIODevice that blocks until the NETIP thread feeds more elementary data."""

    MAX_BUFFER = 4 * 1024 * 1024

    def __init__(self, parent=None):
        super().__init__(parent)
        self._buffer = bytearray()
        self._condition = threading.Condition()
        self._ended = False

    def feed(self, data):
        with self._condition:
            self._buffer.extend(data)
            overflow = len(self._buffer) - self.MAX_BUFFER
            if overflow > 0:
                del self._buffer[:overflow]
            self._condition.notify_all()

    def end(self):
        with self._condition:
            self._ended = True
            self._buffer.clear()
            self._condition.notify_all()

    def reset(self):
        with self._condition:
            self._buffer.clear()
            self._ended = False
            self._condition.notify_all()

    def clear(self):
        with self._condition:
            self._buffer.clear()
            self._condition.notify_all()

    def isSequential(self):
        return True

    def atEnd(self):
        with self._condition:
            return self._ended and not self._buffer

    def bytesAvailable(self):
        with self._condition:
            return len(self._buffer) + super().bytesAvailable()

    def readData(self, maxlen):
        with self._condition:
            if not self._buffer and not self._ended:
                self._condition.wait(0.25)
            if not self._buffer:
                return b""
            data = bytes(self._buffer[:maxlen])
            del self._buffer[:maxlen]
            self._condition.notify_all()
            return data

    def writeData(self, data):
        return 0


class PlaybackStreamDevice(LiveStreamDevice):
    """Playback device that keeps every byte instead of dropping stale data.

    Recorded streams can arrive much faster than real time.  The live device
    sacrifices old bytes to stay current, but playback must keep every byte or
    the decoder sees a gap.  The NETIP worker waits for buffer space before
    feeding, so this queue never needs to drop data.
    """

    def feed(self, data):
        with self._condition:
            if self._ended:
                return
            self._buffer.extend(data)
            self._condition.notify_all()

    def buffered_size(self):
        with self._condition:
            return len(self._buffer)

    def finish(self):
        """Mark the end of the recording without discarding buffered data."""
        with self._condition:
            self._ended = True
            self._condition.notify_all()


class G711AudioPlayer(QObject):
    """Plays G.711A NETIP audio through QAudioSink (push mode)."""

    SAMPLE_RATE = 8000

    def __init__(self, parent=None):
        super().__init__(parent)
        self._sink = None
        self._stream = None
        self._written = 0
        self._pending = bytearray()
        self._sink_failed = False
        self._volume = 0.8
        self._muted = True

    def feed(self, data):
        if not data:
            return
        pcm = bytearray(len(data) * 2)
        for index, value in enumerate(data):
            sample = ALAW_TABLE[value]
            pcm[index * 2] = sample & 0xFF
            pcm[index * 2 + 1] = (sample >> 8) & 0xFF
        if self._sink is None:
            if self._sink_failed:
                return
            self._pending.extend(pcm)
            limit = self.SAMPLE_RATE * 8
            if len(self._pending) > limit:
                del self._pending[:len(self._pending) - limit]
            if len(self._pending) < self.SAMPLE_RATE:
                return
            self._start_sink()
            if self._sink is None or self._stream is None:
                self._sink_failed = True
                self._pending.clear()
                return
            chunk = bytes(self._pending)
            self._pending.clear()
            self._written += len(chunk)
            self._stream.write(chunk)
            return
        processed = self._sink.processedUSecs()
        if processed >= 0:
            played = processed * self.SAMPLE_RATE * 2 // 1000000
            if self._written - played > self.SAMPLE_RATE * 4:
                return
        self._written += len(pcm)
        self._stream.write(bytes(pcm))

    def _start_sink(self):
        if not QT_MULTIMEDIA:
            return
        output = QMediaDevices.defaultAudioOutput()
        if output is None:
            return
        fmt = QAudioFormat()
        fmt.setSampleRate(self.SAMPLE_RATE)
        fmt.setChannelCount(1)
        fmt.setSampleFormat(QAudioFormat.SampleFormat.Int16)
        if not output.isFormatSupported(fmt):
            preferred = output.preferredFormat()
            if (preferred.sampleRate() != self.SAMPLE_RATE
                    or preferred.sampleFormat() != QAudioFormat.SampleFormat.Int16
                    or preferred.channelCount() != 1):
                return
            fmt = preferred
        self._sink = QAudioSink(output, fmt, self)
        self._sink.setBufferSize(self.SAMPLE_RATE * 2)
        self._sink.setVolume(0.0 if self._muted else self._volume)
        self._written = 0
        self._stream = self._sink.start()

    def set_volume(self, value):
        self._volume = max(0.0, min(1.0, value))
        if self._sink is not None:
            self._sink.setVolume(0.0 if self._muted else self._volume)

    def set_muted(self, muted):
        self._muted = bool(muted)
        if self._sink is not None:
            self._sink.setVolume(0.0 if self._muted else self._volume)

    def stop(self):
        if self._sink is not None:
            self._sink.stop()
            self._sink.deleteLater()
        self._sink = None
        self._stream = None
        self._pending.clear()
        self._sink_failed = False


class PyAvDecoder(QObject):
    """Optional fallback: decode H.264/H.265 with PyAV (if installed)."""

    image_ready = Signal(object)
    failed = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._condition = threading.Condition()
        self._queue = deque()
        self._stop = True
        self._thread = None
        self.generation = 0
        self.codec = None

    def reset(self):
        with self._condition:
            self._queue.clear()
            self.codec = None

    def restart(self):
        with self._condition:
            self.generation += 1
            self._queue.clear()
            self.codec = None

    def feed(self, data, codec):
        with self._condition:
            if self._stop:
                self._stop = False
                self._thread = threading.Thread(target=self._run, daemon=True)
                self._thread.start()
            self._queue.append((bytes(data), codec))
            self._condition.notify_all()

    def stop(self):
        with self._condition:
            self._stop = True
            self._queue.clear()
            self._condition.notify_all()
        thread = self._thread
        self._thread = None
        if thread is not None:
            thread.join(2.0)

    def _run(self):
        context = None
        current = None
        while True:
            with self._condition:
                while not self._queue and not self._stop:
                    self._condition.wait(0.5)
                if self._stop and not self._queue:
                    return
                data, codec = self._queue.popleft()
            if codec and codec != current:
                name = {"h265": "hevc"}.get(codec, codec)
                try:
                    context = av.CodecContext.create(name, "r")
                except Exception as error:
                    self.failed.emit("PyAV: %s" % error)
                    context = None
                current = codec
            if context is None:
                continue
            try:
                for packet in context.parse(data):
                    for frame in context.decode(packet):
                        rgb = frame.reformat(format="rgb24")
                        plane = rgb.planes[0]
                        image = QImage(
                            bytes(plane), rgb.width, rgb.height, plane.line_size,
                            QImage.Format.Format_RGB888).copy()
                        self.image_ready.emit(image)
            except Exception as error:
                self.failed.emit("PyAV: %s" % error)


class StreamRecorder(QObject):
    """Write the raw NETIP elementary stream to disk while playing."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._handle = None
        self._path = ""
        self._bytes = 0
        self._wait_keyframe = False
        self._lock = threading.Lock()

    def start(self, path, wait_keyframe=True):
        self.stop()
        try:
            handle = open(path, "wb")
        except OSError as error:
            return error
        with self._lock:
            self._handle = handle
            self._path = path
            self._bytes = 0
            self._wait_keyframe = bool(wait_keyframe)
        return None

    @property
    def is_recording(self):
        with self._lock:
            return self._handle is not None

    def feed(self, data, keyframe=False):
        with self._lock:
            handle = self._handle
            if handle is None:
                return
            if self._wait_keyframe:
                if not keyframe:
                    return
                self._wait_keyframe = False
            try:
                handle.write(data)
            except OSError:
                self._close_locked()
                return
            self._bytes += len(data)

    def stop(self):
        with self._lock:
            return self._close_locked()

    def _close_locked(self):
        handle = self._handle
        self._handle = None
        path = self._path
        size = self._bytes
        if handle is not None:
            try:
                handle.close()
            except OSError:
                pass
        if path:
            return path, size
        return None


FOCUS_WIDTH = 320
FOCUS_HEIGHT = 180
FOCUS_INTERVAL = 0.35
FOCUS_MIN_DETAIL = 6.0
FOCUS_LOG_DIVISOR = 5.0


def analyze_focus(image):
    """Return four quadrant sharpness scores (0-100) and an overall score.

    The score is based on the variance of the Laplacian on a downscaled
    grayscale image.  Low-detail regions return ``None`` instead of a
    misleading score: a blank wall has no focus signal to measure.
    """
    empty = [None, None, None, None]
    if not isinstance(image, QImage) or image.isNull():
        return empty, None, False
    small = image.scaled(
        FOCUS_WIDTH, FOCUS_HEIGHT,
        Qt.AspectRatioMode.IgnoreAspectRatio,
        Qt.TransformationMode.SmoothTransformation)
    gray = small.convertToFormat(QImage.Format.Format_Grayscale8)
    if gray.isNull():
        return empty, None, False
    width, height = gray.width(), gray.height()
    stride = gray.bytesPerLine()
    data = memoryview(gray.bits())
    scores = []
    for top, bottom in ((0, height // 2), (height // 2, height)):
        for left, right in ((0, width // 2), (width // 2, width)):
            lap_sum = 0
            lap_sq = 0
            gray_sum = 0
            gray_sq = 0
            count = 0
            for y in range(max(1, top + 1), min(height - 1, bottom - 1)):
                row = y * stride
                for x in range(max(1, left + 1), min(width - 1, right - 1)):
                    index = row + x
                    value = data[index]
                    lap = (4 * value - data[index - 1] - data[index + 1]
                           - data[index - stride] - data[index + stride])
                    lap_sum += lap
                    lap_sq += lap * lap
                    gray_sum += value
                    gray_sq += value * value
                    count += 1
            if count == 0:
                scores.append(None)
                continue
            mean_lap = lap_sum / count
            variance = max(0.0, lap_sq / count - mean_lap * mean_lap)
            mean_gray = gray_sum / count
            gray_variance = max(
                0.0, gray_sq / count - mean_gray * mean_gray)
            if math.sqrt(gray_variance) < FOCUS_MIN_DETAIL:
                scores.append(None)
                continue
            score = round(
                100.0 * math.log10(1.0 + variance) / FOCUS_LOG_DIVISOR)
            scores.append(max(0, min(100, int(score))))
    valid = [score for score in scores if score is not None]
    overall = round(sum(valid) / len(valid)) if valid else None
    return scores, overall, not valid


class FocusOverlay(QWidget):
    """Transparent four-zone sharpness overlay drawn over the video."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._scores = [None, None, None, None]
        self._overall = None
        self._low_detail = False
        self._frame_size = None
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground)
        self.hide()

    def set_frame_size(self, size):
        self._frame_size = tuple(size) if size else None
        self.update()

    def set_scores(self, scores, overall, low_detail=False):
        values = list(scores or [])
        values = (values + [None, None, None, None])[:4]
        self._scores = values
        self._overall = overall
        self._low_detail = bool(low_detail)
        self.update()

    def clear(self):
        self._scores = [None, None, None, None]
        self._overall = None
        self._low_detail = False
        self.update()

    def _content_rect(self):
        rect = self.rect()
        if not self._frame_size:
            return rect
        frame_width, frame_height = self._frame_size
        if frame_width <= 0 or frame_height <= 0:
            return rect
        scale = min(
            rect.width() / float(frame_width),
            rect.height() / float(frame_height))
        width = max(1, int(frame_width * scale))
        height = max(1, int(frame_height * scale))
        return QRect(
            rect.left() + (rect.width() - width) // 2,
            rect.top() + (rect.height() - height) // 2,
            width, height)

    @staticmethod
    def _score_color(score):
        if score is None:
            return QColor(210, 210, 210, 190)
        if score >= 70:
            return QColor(76, 175, 80, 235)
        if score >= 45:
            return QColor(255, 193, 7, 235)
        return QColor(244, 67, 54, 235)

    def paintEvent(self, _event):
        rect = self._content_rect().adjusted(4, 4, -4, -4)
        if rect.width() < 80 or rect.height() < 60:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        banner_font = self.font()
        banner_font.setBold(True)
        banner_font.setPixelSize(max(11, min(18, rect.height() // 24)))
        painter.setFont(banner_font)
        metrics = painter.fontMetrics()
        if self._low_detail:
            text = tr("Low detail — use a target")
        elif self._overall is None:
            text = tr("Analyzing focus...")
        else:
            text = "%s %d" % (tr("Focus"), self._overall)
        text = metrics.elidedText(
            text, Qt.TextElideMode.ElideRight, max(60, rect.width() - 32))
        banner_width = min(
            rect.width() - 8, metrics.horizontalAdvance(text) + 24)
        banner_height = metrics.height() + 10
        banner = QRect(
            rect.left() + (rect.width() - banner_width) // 2,
            rect.top(), banner_width, banner_height)
        painter.setPen(QPen(QColor(255, 255, 255, 150), 1))
        painter.setBrush(QColor(0, 0, 0, 155))
        painter.drawRoundedRect(banner, 6, 6)
        painter.setPen(QColor(255, 255, 255, 235))
        painter.drawText(
            banner, Qt.AlignmentFlag.AlignCenter, text)

        gap = max(4, rect.height() // 60)
        left = rect.left()
        top = rect.top() + banner_height + gap
        width = rect.width()
        height = max(1, rect.bottom() - top + 1)
        cell_width = max(1, (width - gap) // 2)
        cell_height = max(1, (height - gap) // 2)
        cells = (
            QRect(left, top, cell_width, cell_height),
            QRect(left + cell_width + gap, top, cell_width, cell_height),
            QRect(left, top + cell_height + gap, cell_width, cell_height),
            QRect(left + cell_width + gap, top + cell_height + gap,
                  cell_width, cell_height),
        )

        score_font = self.font()
        score_font.setBold(True)
        score_font.setPixelSize(
            max(18, min(48, int(cell_height * 0.30))))
        painter.setFont(score_font)
        for cell, score in zip(cells, self._scores):
            color = self._score_color(score)
            painter.setPen(QPen(QColor(color.red(), color.green(),
                                      color.blue(), 190), 2))
            painter.setBrush(QColor(0, 0, 0, 38))
            painter.drawRect(cell)
            label = "--" if score is None else str(score)
            shadow = cell.adjusted(1, 1, 1, 1)
            painter.setPen(QColor(0, 0, 0, 190))
            painter.drawText(
                shadow, Qt.AlignmentFlag.AlignCenter, label)
            painter.setPen(color)
            painter.drawText(
                cell, Qt.AlignmentFlag.AlignCenter, label)
        painter.end()


class VideoView(QGraphicsView):
    """QGraphicsView-based video surface that supports widget overlays."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setBackgroundBrush(QColor(16, 16, 16))
        # Fast scaling matters more than smoothing for live video.
        self.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, False)
        self.setScene(QGraphicsScene(self))
        self.video_item = QGraphicsVideoItem()
        self.video_item.setAspectRatioMode(
            Qt.AspectRatioMode.KeepAspectRatio)
        self.scene().addItem(self.video_item)
        self.video_item.nativeSizeChanged.connect(self._fit_video)

    def _fit_video(self, *_args):
        size = self.video_item.nativeSize()
        if size.isEmpty():
            return
        if self.video_item.size() != size:
            self.video_item.setSize(size)
        rect = self.video_item.boundingRect()
        if rect.isEmpty():
            return
        self.setSceneRect(rect)
        self.fitInView(
            self.video_item, Qt.AspectRatioMode.KeepAspectRatio)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._fit_video()


class VideoPanel(QWidget):
    status_changed = Signal(str)
    keyframe = Signal()
    notice = Signal(str)
    lost = Signal(str)
    frame_in = Signal(object, object, object)
    jpeg_in = Signal(object)
    audio_in = Signal(object)
    event_status = Signal(str, str)
    playback_started = Signal()
    playback_finished = Signal()
    playback_progress = Signal(int, int)
    ALARM_STYLES = {
        "human": ("HUMAN", "#C62828"),
        "face": ("FACE", "#AD1457"),
        "car": ("CAR", "#1565C0"),
        "plate": ("PLATE", "#0D47A1"),
        "pet": ("PET", "#6A1B9A"),
        "fire": ("FIRE", "#D84315"),
        "leave": ("LEAVE", "#5D4037"),
        "region": ("REGION", "#37474F"),
        "doorbell": ("DOORBELL", "#00838F"),
        "motion": ("MOTION", "#EF6C00"),
        "alarm": ("ALARM", "#B71C1C"),
        "blind": ("BLIND", "#616161"),
        "loss": ("LOSS", "#616161"),
        "io": ("IO", "#8E24AA"),
        "storage": ("STORAGE", "#C62828"),
        "fall": ("FALL", "#6A1B9A"),
        "analyze": ("ANALYZE", "#455A64"),
        "event": ("EVENT", "#455A64"),
    }

    def __init__(self, parent=None, compact=False):
        super().__init__(parent)
        self._compact = bool(compact)
        self._thread = None
        self._image = None
        self._frame_size = None
        self._last_frame_time = 0.0
        self._focus_last = 0.0
        self._stream = "Main"
        self._channel = 0
        self._available_channels = 16
        self._split_count = 1
        self._split_start = 0
        self._split_active = False
        self._device = None
        self._username = "admin"
        self._password = ""
        self._decoded = 0
        self._frames_seen = 0
        self._switch_target = None
        self._switch_mark = 0
        self._switch_deadline = 0.0
        self._switch_timer = QTimer(self)
        self._switch_timer.setInterval(250)
        self._switch_timer.timeout.connect(self._check_switch)
        self._source_dirty = True
        self._qt_codec = None
        self._fallback_started = False
        self._active = False
        self._playback_mode = False
        self._playback_data = None
        self._playback_speed = 1.0
        self._playback_paused = False
        self._playback_pending = 0
        self._playback_space = threading.Condition()
        self._media_generation = 0
        self._retired_devices = []
        self._preroll_active = False
        self._preroll_frames = []
        self._preroll_keyframe = b""
        self._preroll_timer = QTimer(self)
        self._preroll_timer.setSingleShot(True)
        self._preroll_timer.timeout.connect(self._flush_preroll)
        self._preroll_feed_timer = QTimer(self)
        self._preroll_feed_timer.setInterval(20)
        self._preroll_feed_timer.timeout.connect(self._feed_preroll)
        self.codec = None
        self._backend = self._choose_backend()
        self._video_sink = None
        self._video_output = None

        minimum_video = QSize(48, 27) if compact else QSize(320, 180)
        self.video_label = QLabel("no video")
        self.video_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.video_label.setMinimumSize(minimum_video)
        self.video_label.setStyleSheet("background-color: #101010; color: #808080;")
        self.video_widget = QVideoWidget() if QT_MULTIMEDIA else None
        # Compact split tiles never use the focus overlay, so keep them on the
        # fast native video surface only.
        self.video_view = (
            VideoView() if QT_MULTIMEDIA and not compact else None)
        self._stack = QStackedWidget()
        self._stack.addWidget(self.video_label)
        if self.video_widget is not None:
            self.video_widget.setMinimumSize(minimum_video)
            self._stack.addWidget(self.video_widget)
        if self.video_view is not None:
            self.video_view.setMinimumSize(minimum_video)
            self._stack.addWidget(self.video_view)

        self.mute_check = QCheckBox("Mute")
        self.volume_slider = QSlider(Qt.Orientation.Horizontal)
        self.volume_slider.setRange(0, 100)
        self.volume_slider.setValue(30)
        self.volume_slider.setFixedWidth(90)
        self.mute_check.toggled.connect(self._on_mute)
        self.volume_slider.valueChanged.connect(self._on_volume)

        self.record_button = QPushButton("REC")
        self.record_button.setCheckable(True)
        self.record_button.setToolTip(
            "Save the incoming stream to a file while watching.")
        self.record_button.toggled.connect(self._toggle_recording)
        self.record_label = QLabel("")
        self.record_label.setStyleSheet(
            "color: #C62828; font-weight: bold;")
        self._recorder = StreamRecorder(self)

        self.focus_button = QPushButton("Focus")
        self.focus_button.setCheckable(True)
        self.focus_button.setEnabled(False)
        self.focus_button.setToolTip(
            "Show focus sharpness scores for four regions. "
            "Point the camera at a detailed scene.")
        self.focus_button.toggled.connect(self._toggle_focus)

        self.controls_widget = QWidget()
        controls = QHBoxLayout(self.controls_widget)
        controls.setContentsMargins(2, 0, 2, 0)
        controls.addWidget(self.mute_check)
        controls.addWidget(self.volume_slider)
        controls.addSpacing(8)
        controls.addWidget(self.record_button)
        controls.addWidget(self.record_label)
        controls.addWidget(self.focus_button)
        controls.addStretch(1)
        if not compact:
            controls.addWidget(QLabel(tr("Split:")))
            self.split_group = QButtonGroup(self)
            self.split_group.setExclusive(True)
            self.split_buttons = []
            for count in (1, 4, 9, 16, 36):
                button = QPushButton(str(count))
                button.setCheckable(True)
                button.setFixedWidth(30)
                button.setEnabled(False)
                self.split_group.addButton(button, count)
                controls.addWidget(button)
                self.split_buttons.append(button)
                if count == 1:
                    button.setChecked(True)
            self.split_group.idClicked.connect(self._split_selected)
            controls.addSpacing(4)
            self.split_prev_button = QPushButton("<")
            self.split_prev_button.setFixedWidth(30)
            self.split_prev_button.setToolTip(tr("Previous channels"))
            self.split_prev_button.setEnabled(False)
            self.split_prev_button.clicked.connect(self._split_previous)
            controls.addWidget(self.split_prev_button)
            self.split_next_button = QPushButton(">")
            self.split_next_button.setFixedWidth(30)
            self.split_next_button.setToolTip(tr("Next channels"))
            self.split_next_button.setEnabled(False)
            self.split_next_button.clicked.connect(self._split_next)
            controls.addWidget(self.split_next_button)
            self.split_page_label = QLabel("")
            self.split_page_label.setStyleSheet("color: #808080;")
            controls.addWidget(self.split_page_label)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        if compact:
            layout.addWidget(self._stack, 1)
        else:
            self.view_stack = QStackedWidget()
            self.view_stack.addWidget(self._stack)
            self.split_wall = VideoWall(self)
            self.split_wall.maximized_changed.connect(
                self._on_wall_maximized)
            self.view_stack.addWidget(self.split_wall)
            layout.addWidget(self.view_stack, 1)
            layout.addWidget(self.controls_widget)
        self.focus_overlay = FocusOverlay(self)
        self.focus_overlay.hide()
        self._alarm_thread = None
        self._alarm_error_shown = False
        self._alarm_current = None
        self._alarm_seen_at = 0.0
        self._alarm_timer = QTimer(self)
        self._alarm_timer.setSingleShot(True)
        self._alarm_timer.timeout.connect(self._clear_alarm_event)

        self._stream_device = None
        self._player = QMediaPlayer(self) if QT_MULTIMEDIA else None
        if self._player is not None:
            output = self._active_video_output()
            if output is not None:
                self._player.setVideoOutput(output)
                self._video_output = output
            self._player.errorOccurred.connect(self._on_qt_error)
            self._player.mediaStatusChanged.connect(self._on_qt_media_status)
            self._connect_video_sink()
        self._decoder = MjpegDecoder(self)
        self._decoder.frame_ready.connect(self._on_frame)
        self._decoder.failed.connect(self._on_decoder_failed)
        self._av_decoder = PyAvDecoder(self) if AV_AVAILABLE else None
        if self._av_decoder is not None:
            self._av_decoder.image_ready.connect(self._on_image)
            self._av_decoder.failed.connect(self._on_decoder_failed)
        self._audio = (
            G711AudioPlayer(self) if QT_MULTIMEDIA and not compact else None)
        self.mute_check.setChecked(True)
        self._watchdog = QTimer(self)
        self._watchdog.setSingleShot(True)
        self._watchdog.timeout.connect(self._watchdog_fired)

        self.frame_in.connect(self._handle_frame_in)
        self.jpeg_in.connect(self._handle_jpeg_in)
        self.audio_in.connect(self._handle_audio_in)

    @staticmethod
    def available():
        return QT_MULTIMEDIA or AV_AVAILABLE or MjpegDecoder.available()

    @staticmethod
    def _choose_backend():
        override = os.environ.get("XMDM_VIDEO_BACKEND", "").strip().lower()
        if override == "qt" and QT_MULTIMEDIA:
            return "qt"
        if override == "av" and AV_AVAILABLE:
            return "av"
        if override == "ffmpeg" and MjpegDecoder.available():
            return "ffmpeg"
        if QT_MULTIMEDIA:
            return "qt"
        if AV_AVAILABLE:
            return "av"
        return "ffmpeg"

    # -- sink protocol used by NetipVideoThread (worker thread) ------------

    def restart(self):
        self._source_dirty = True
        if self._backend == "ffmpeg":
            self._decoder.restart()
        elif self._backend == "av" and self._av_decoder is not None:
            self._av_decoder.restart()

    def feed(self, data, codec, keyframe=False):
        if codec:
            self.codec = codec
        if self._playback_mode:
            self._wait_playback_space(len(data))
        self._decoded += 1
        self.frame_in.emit(bytes(data), codec, bool(keyframe))

    def push_jpeg(self, data, keyframe=False):
        self._decoded += 1
        self.jpeg_in.emit(bytes(data))

    def feed_audio(self, data):
        self.audio_in.emit(bytes(data))

    # -- queued handlers (GUI thread) --------------------------------------

    def _handle_frame_in(self, data, codec, keyframe=False):
        try:
            self._handle_frame_data(data, codec, keyframe)
        finally:
            if self._playback_mode:
                self._release_playback_space(len(data))

    def _handle_frame_data(self, data, codec, keyframe=False):
        if not self._active:
            return
        self._recorder.feed(data, keyframe)
        if self._backend == "qt":
            if self._player is None:
                return
            if self._source_dirty or (codec and codec != self._qt_codec):
                self._source_dirty = False
                if codec:
                    self._qt_codec = codec
                self._restart_qt_source()
                if keyframe:
                    self._begin_preroll(data)
            if self._preroll_active:
                self._preroll_frames.append(bytes(data))
                return
            if self._stream_device is not None:
                self._stream_device.feed(data)
        elif self._backend == "av" and self._av_decoder is not None:
            self._av_decoder.feed(data, codec)
        else:
            self._decoder.feed(data, codec)

    def _handle_jpeg_in(self, data):
        if not self._active:
            return
        self._recorder.feed(data, True)
        image = QImage.fromData(data, "JPG")
        if image.isNull():
            return
        self._show_image(image)

    def _handle_audio_in(self, data):
        if not self._active:
            return
        if self._audio is not None:
            self._audio.feed(data)

    def _begin_preroll(self, keyframe):
        """Prime Qt's FFmpeg probe with keyframes so it loads instantly.

        Qt's FFmpeg loader waits for about 2.5 s of media before it reports
        LoadedMedia.  On a live source that delay lands playback in the
        middle of a GOP (choppy until the next keyframe).  Feeding copies of
        the current I-frame satisfies the probe immediately; the real frames
        are held until the loader is done, then replayed from the keyframe.
        """
        self._preroll_timer.stop()
        self._preroll_feed_timer.stop()
        self._preroll_active = False
        self._preroll_frames = []
        self._preroll_keyframe = bytes(keyframe or b"")
        device = self._stream_device
        if device is None or not self._preroll_keyframe:
            return
        self._preroll_active = True
        for _ in range(32):
            device.feed(self._preroll_keyframe)
        self._preroll_feed_timer.start()
        self._preroll_timer.start(4000)

    def _feed_preroll(self):
        if not self._preroll_active:
            self._preroll_feed_timer.stop()
            return
        device = self._stream_device
        if device is None:
            self._flush_preroll()
            return
        for _ in range(6):
            device.feed(self._preroll_keyframe)

    def _on_qt_media_status(self, status):
        if not self._preroll_active:
            return
        if status in (QMediaPlayer.MediaStatus.LoadedMedia,
                      QMediaPlayer.MediaStatus.BufferingMedia,
                      QMediaPlayer.MediaStatus.BufferedMedia):
            self._flush_preroll()

    def _flush_preroll(self):
        if not self._preroll_active:
            return
        self._preroll_active = False
        self._preroll_timer.stop()
        self._preroll_feed_timer.stop()
        device = self._stream_device
        frames = self._preroll_frames
        self._preroll_frames = []
        if device is None:
            return
        device.clear()
        for data in frames:
            device.feed(data)

    def _restart_qt_source(self):
        if self._player is None:
            return
        old_device = self._stream_device
        if old_device is not None:
            old_device.end()
            self._retired_devices.append(old_device)
            self._stream_device = None
        self._player.setSource(QUrl())
        device = (PlaybackStreamDevice(self) if self._playback_mode
                  else LiveStreamDevice(self))
        device.open(QIODevice.OpenModeFlag.ReadOnly)
        self._stream_device = device
        suffix = {"h264": "h264", "h265": "h265", "mpeg4": "m4v",
                  "jpeg": "mjpeg"}.get(self._qt_codec or "", "bin")
        self._player.setSourceDevice(device, QUrl("stream." + suffix))
        self._player.play()
        if self._playback_mode:
            self._player.setPlaybackRate(self._playback_speed)
            if self._playback_paused:
                self._player.pause()
        self._apply_video_surface()

    def _on_video_frame(self, frame):
        if frame.isValid():
            self._frames_seen += 1
            self._frame_size = (frame.width(), frame.height())
            if self.focus_button.isChecked() and self._active:
                now = time.monotonic()
                if now - self._focus_last >= FOCUS_INTERVAL:
                    self._focus_last = now
                    image = frame.toImage()
                    if not image.isNull():
                        self._focus_analyze(image)

    def _on_qt_error(self, error, text):
        if not self._active:
            return
        message = text or str(error)
        no_video = (self._frames_seen == 0 if self._playback_mode
                    else self._decoded == 0)
        if no_video and not self._fallback_started:
            self._start_fallback("Qt video failed (%s)" % message)
        else:
            self._set_status("Video error: %s" % message)

    def _watchdog_fired(self):
        if self._thread is None or self._backend != "qt":
            return
        no_video = (self._frames_seen == 0 if self._playback_mode
                    else self._decoded == 0)
        if not no_video:
            return
        self._start_fallback("No Qt video after 6s")

    def _start_fallback(self, reason):
        if not self._active or self._backend != "qt" or self._fallback_started:
            return
        playback = self._playback_data if self._playback_mode else None
        self._fallback_started = True
        self._backend = "av" if self._av_decoder is not None else "ffmpeg"
        self._set_status("%s — using %s decoder" % (reason, self._backend))
        if self._device is not None:
            speed = self._playback_speed
            self.stop()
            started = self._start_thread(playback=playback)
            if started and abs(speed - 1.0) >= 0.001:
                self.set_playback_speed(speed)

    def _show_image(self, image):
        self._image = image
        self._frame_size = (image.width(), image.height())
        if self._stack.currentWidget() is not self.video_label:
            self._stack.setCurrentWidget(self.video_label)
        self._update_pixmap()
        self._focus_maybe_update(image)

    def _on_image(self, image):
        if isinstance(image, QImage) and not image.isNull():
            self._show_image(image)

    def _on_decoder_failed(self, text):
        if not self._active:
            return
        self._set_status("Error: %s" % text)

    def _set_status(self, text):
        self.status_changed.emit(text)

    def _active_video_output(self):
        if self._player is None:
            return None
        if (not self._compact and self.focus_button.isChecked()
                and self.video_view is not None):
            return self.video_view.video_item
        return self.video_widget

    def _active_video_widget(self):
        if (not self._compact and self.focus_button.isChecked()
                and self.video_view is not None):
            return self.video_view
        return self.video_widget

    def _connect_video_sink(self):
        if self._player is None:
            return
        sink = self._player.videoSink()
        if sink is self._video_sink:
            return
        if self._video_sink is not None:
            try:
                self._video_sink.videoFrameChanged.disconnect(
                    self._on_video_frame)
            except (RuntimeError, TypeError):
                pass
        self._video_sink = sink
        if sink is not None:
            sink.videoFrameChanged.connect(self._on_video_frame)

    def _apply_video_surface(self):
        if self._player is None or self._backend != "qt":
            return
        output = self._active_video_output()
        if output is None:
            return
        if output is not self._video_output:
            self._player.setVideoOutput(output)
            self._video_output = output
        self._connect_video_sink()
        widget = self._active_video_widget()
        if widget is not None and self._active:
            self._stack.setCurrentWidget(widget)

    def _toggle_focus(self, checked):
        if checked and not self._active:
            self.focus_button.blockSignals(True)
            self.focus_button.setChecked(False)
            self.focus_button.blockSignals(False)
            return
        if not checked:
            self.focus_overlay.hide()
            self._apply_video_surface()
            return
        self._focus_last = 0.0
        self._apply_video_surface()
        self.focus_overlay.set_frame_size(self._frame_size)
        self.focus_overlay.clear()
        self._position_focus_overlay()
        self.focus_overlay.show()
        self.focus_overlay.raise_()
        if self._image is not None:
            self._focus_analyze(self._image)

    def _focus_analyze(self, image):
        scores, overall, low_detail = analyze_focus(image)
        self.focus_overlay.set_frame_size((image.width(), image.height()))
        self.focus_overlay.set_scores(scores, overall, low_detail)
        self._position_focus_overlay()

    def _focus_maybe_update(self, image):
        if not self.focus_button.isChecked() or not self._active:
            return
        now = time.monotonic()
        if now - self._focus_last < FOCUS_INTERVAL:
            return
        self._focus_last = now
        self._focus_analyze(image)

    def _position_focus_overlay(self):
        if not hasattr(self, "focus_overlay"):
            return
        target = (self._stack if self._compact
                  else getattr(self, "view_stack", self._stack))
        self.focus_overlay.setGeometry(target.geometry())
        if self.focus_button.isChecked():
            self.focus_overlay.raise_()

    def _reset_focus(self):
        self.focus_button.blockSignals(True)
        self.focus_button.setChecked(False)
        self.focus_button.blockSignals(False)
        self.focus_button.setEnabled(False)
        self.focus_overlay.hide()
        self.focus_overlay.clear()

    def is_active(self):
        return self._thread is not None or self._split_active

    def start(self, device, username, password, stream="Main", channel=0):
        self.stop()
        self._playback_mode = False
        self._playback_data = None
        self._device = device
        self._username = username
        self._password = password
        self._stream = stream
        self._channel = int(channel)
        self._fallback_started = False
        self._backend = self._choose_backend()
        return self._start_thread()

    def start_playback(self, device, username, password, playback,
                       stream="Main", channel=0):
        self.stop()
        self._playback_mode = True
        self._playback_data = (
            dict(playback) if isinstance(playback, dict) else None)
        self._device = device
        self._username = username
        self._password = password
        self._stream = stream
        self._channel = int(channel)
        self._fallback_started = False
        self._backend = self._choose_backend()
        self._playback_speed = 1.0
        self._playback_paused = False
        return self._start_thread(playback=playback)

    def set_playback_speed(self, rate):
        try:
            rate = float(rate)
        except (TypeError, ValueError):
            return
        if rate <= 0:
            return
        self._playback_speed = rate
        if self._player is not None and self._playback_mode:
            self._player.setPlaybackRate(rate)
        thread = self._thread
        if thread is not None and hasattr(thread, "set_speed"):
            thread.set_speed(rate)

    def pause_playback(self, paused):
        if not self._playback_mode:
            return
        self._playback_paused = bool(paused)
        thread = self._thread
        if thread is not None:
            thread.set_paused(bool(paused))
        if self._player is not None:
            if paused:
                self._player.pause()
            else:
                self._player.play()

    def _wait_playback_space(self, size):
        """Reserve room before queueing another recorded chunk."""
        with self._playback_space:
            while self._playback_mode and self._active:
                device = self._stream_device
                if isinstance(device, PlaybackStreamDevice):
                    buffered = device.buffered_size()
                    if (buffered + self._playback_pending + size
                            <= device.MAX_BUFFER):
                        self._playback_pending += size
                        return
                elif device is None:
                    pass
                else:
                    self._playback_pending += size
                    return
                self._playback_space.wait(0.05)

    def _release_playback_space(self, size):
        with self._playback_space:
            if self._playback_pending > 0:
                self._playback_pending = max(
                    0, self._playback_pending - int(size))
            self._playback_space.notify_all()

    def playback_buffered(self):
        device = self._stream_device
        buffered = (device.buffered_size()
                    if isinstance(device, PlaybackStreamDevice) else 0)
        with self._playback_space:
            return buffered + self._playback_pending

    def set_available_channels(self, count):
        try:
            count = int(count)
        except (TypeError, ValueError):
            return
        count = max(0, min(256, count))
        if count < 1 or count == self._available_channels:
            return
        self._available_channels = count
        if self._split_active:
            self._start_split(self._split_count)

    def _set_split_enabled(self, enabled):
        if self._compact or not hasattr(self, "split_buttons"):
            return
        for button in self.split_buttons:
            button.setEnabled(bool(enabled))
        if enabled:
            self._update_split_nav()
        elif hasattr(self, "split_prev_button"):
            self.split_prev_button.setEnabled(False)
            self.split_next_button.setEnabled(False)
            self.split_page_label.setText("")

    def _select_split_button(self, count):
        if self._compact or not hasattr(self, "split_group"):
            return
        button = self.split_group.button(int(count))
        if button is not None:
            button.setChecked(True)

    def _split_pages(self, count=None):
        try:
            count = int(count if count is not None else self._split_count)
        except (TypeError, ValueError):
            count = 4
        if count <= 1:
            return 1
        total = max(1, self._available_channels)
        return max(1, (total + count - 1) // count)

    def _update_split_nav(self):
        if self._compact or not hasattr(self, "split_prev_button"):
            return
        active = self._split_active and self._split_count > 1
        pages = self._split_pages(self._split_count) if active else 1
        enabled = active and pages > 1
        self.split_prev_button.setEnabled(enabled)
        self.split_next_button.setEnabled(enabled)
        if enabled:
            page = self._split_start // self._split_count + 1
            self.split_page_label.setText("%d/%d" % (page, pages))
        else:
            self.split_page_label.setText("")

    def _split_previous(self):
        self._split_step(-1)

    def _split_next(self):
        self._split_step(1)

    def _split_step(self, direction):
        if self._compact or not self._split_active:
            return
        count = self._split_count
        if count <= 1:
            return
        pages = self._split_pages(count)
        if pages <= 1:
            self._update_split_nav()
            return
        page = (self._split_start // count + direction) % pages
        self._start_split(count, start=page * count)

    def _split_selected(self, count):
        if self._compact:
            return
        try:
            count = int(count)
        except (TypeError, ValueError):
            return
        if count <= 1:
            self._split_start = 0
            if not self._split_active:
                self._select_split_button(1)
                return
            self._leave_split(wait=True)
            self._split_count = 1
            self._select_split_button(1)
            if self._device is not None:
                self._start_thread()
            else:
                self._set_split_enabled(False)
            return
        if self._device is None:
            self._select_split_button(
                self._split_count if self._split_active else 1)
            return
        if not self._split_active:
            self._stop_main_stream()
        self._split_start = 0
        self._start_split(count)

    def _start_split(self, count, start=None):
        if self._compact:
            return False
        try:
            count = int(count)
        except (TypeError, ValueError):
            count = 4
        if count not in (4, 9, 16, 36):
            count = 4
        self.split_wall.stop(wait=True)
        self._split_count = count
        if start is None:
            pages = self._split_pages(count)
            page = min(max(0, self._split_start // count), pages - 1)
            self._split_start = page * count
        else:
            try:
                start = int(start)
            except (TypeError, ValueError):
                start = 0
            self._split_start = max(0, start)
        self._split_active = True
        self._reset_focus()
        self.focus_button.setEnabled(False)
        self._select_split_button(count)
        self._set_split_enabled(True)
        self.view_stack.setCurrentWidget(self.split_wall)
        if self._device is None:
            self._split_active = False
            self._set_split_enabled(False)
            self.view_stack.setCurrentWidget(self._stack)
            self._select_split_button(1)
            self._update_split_nav()
            return False
        stream = "Sub" if count > 4 else self._stream
        self.split_wall.start(
            self._device, self._username, self._password, stream,
            count, self._available_channels,
            start_channel=self._split_start)
        pages = self._split_pages(count)
        page = self._split_start // count + 1
        suffix = " (%d/%d)" % (page, pages) if pages > 1 else ""
        self._set_status("%s %d — %s%s" % (
            tr("Split view:"), count, tr(stream), suffix))
        self._update_split_nav()
        return True

    def _on_wall_maximized(self, maximized, channel):
        if maximized:
            self._set_status("%s %d — %s" % (
                tr("Maximized:"), channel + 1, tr("Main")))
            return
        stream = "Sub" if self._split_count > 4 else self._stream
        pages = self._split_pages(self._split_count)
        page = self._split_start // self._split_count + 1
        suffix = " (%d/%d)" % (page, pages) if pages > 1 else ""
        self._set_status("%s %d — %s%s" % (
            tr("Split view:"), self._split_count, tr(stream), suffix))

    def _leave_split(self, wait=False):
        if self._compact:
            return
        self.view_stack.setCurrentWidget(self._stack)
        if self._split_active or self.split_wall.is_active():
            self.split_wall.stop(wait=wait)
        self._split_active = False
        self._update_split_nav()

    def _start_thread(self, playback=None):
        if not self.available():
            self._set_status("No video decoder available.")
            return False
        self._playback_mode = playback is not None
        if playback is not None:
            self._playback_data = dict(playback)
        with self._playback_space:
            self._playback_pending = 0
            self._playback_space.notify_all()
        self._source_dirty = True
        self._qt_codec = None
        self.codec = None
        self._decoded = 0
        self._frames_seen = 0
        self._preroll_active = False
        self._preroll_frames = []
        self._preroll_keyframe = b""
        self._preroll_timer.stop()
        self._preroll_feed_timer.stop()
        self._image = None
        self._frame_size = None
        self._last_frame_time = 0.0
        self._stack.setCurrentWidget(self.video_label)
        self.video_label.setText("waiting for video ...")
        self.video_label.setPixmap(QPixmap())
        self._media_generation += 1
        self._decoder.reset()
        if self._av_decoder is not None:
            self._av_decoder.reset()
        thread = NetipVideoThread(
            self._device.get("ip") or "", self._username, self._password, self,
            cloud_id=self._device.get("cloud_id") or "",
            rps=bool(self._device.get("rps", True)),
            port=int(self._device.get("tcp_port") or 34567),
            stream=self._stream, channel=self._channel, parent=self,
            audio_sink=self,
            no_md5=bool(self._device.get("no_md5")),
            playback=playback)
        thread.status.connect(self._set_status)
        thread.stats.connect(self._on_stats)
        thread.failed.connect(self._on_failed)
        thread.keyframe.connect(self._on_keyframe)
        thread.alarm.connect(self._on_alarm_event)
        thread.playback_started.connect(self._forward_playback_started)
        thread.playback_finished.connect(self._on_playback_finished)
        thread.playback_progress.connect(self._forward_playback_progress)
        thread.finished.connect(self._on_finished)
        self._thread = thread
        self._active = True
        self._watchdog.start(8000 if playback is not None else 6000)
        thread.start()
        if playback is not None:
            self.focus_button.setEnabled(False)
            self._set_split_enabled(False)
        else:
            self._start_alarm_listener()
            self.focus_button.setEnabled(True)
            self._set_split_enabled(True)
        return True

    def _forward_playback_started(self):
        if self.sender() is self._thread:
            self.playback_started.emit()

    def _forward_playback_progress(self, received, total):
        if self.sender() is self._thread:
            self.playback_progress.emit(received, total)

    def _on_playback_finished(self):
        if not self._playback_mode or self.sender() is not self._thread:
            return
        device = self._stream_device
        if isinstance(device, PlaybackStreamDevice):
            device.finish()
        self._set_status("End of record")
        self.playback_finished.emit()

    def _start_alarm_listener(self):
        self._stop_alarm_listener()
        if self._compact or not isinstance(self._device, dict):
            return
        self._alarm_error_shown = False
        thread = NetipAlarmThread(
            self._device.get("ip") or "", self._username, self._password,
            cloud_id=self._device.get("cloud_id") or "",
            rps=bool(self._device.get("rps", True)),
            port=int(self._device.get("tcp_port") or 34567),
            no_md5=bool(self._device.get("no_md5")),
            parent=self)
        thread.event.connect(self._on_alarm_event)
        thread.failed.connect(self._on_alarm_failed)
        thread.finished.connect(thread.deleteLater)
        self._alarm_thread = thread
        thread.start()

    def _stop_alarm_listener(self, wait=False):
        thread = self._alarm_thread
        self._alarm_thread = None
        if thread is not None:
            thread.stop()
            if wait:
                thread.wait(3000)
            thread.finished.connect(thread.deleteLater)

    def _on_alarm_failed(self, text):
        if self._alarm_error_shown or not self._active:
            return
        self._alarm_error_shown = True
        self.notice.emit(tr("Events: ") + str(text))

    @staticmethod
    def _alarm_kind(event):
        text = " ".join(str(event.get(key) or "") for key in (
            "Event", "Type", "ObjectType", "MainType", "SubType")).lower()
        if "fire" in text or "smoke" in text:
            return "fire"
        if "plate" in text or "lpr" in text or "license" in text:
            return "plate"
        if "leave" in text:
            return "leave"
        if "fall" in text:
            return "fall"
        if "human" in text or "person" in text or "people" in text:
            return "human"
        if "face" in text:
            return "face"
        if "car" in text or "vehicle" in text:
            return "car"
        if any(word in text for word in ("pet", "dog", "cat")):
            return "pet"
        if ("region" in text or "intrusion" in text
                or "perimeter" in text or "tripwire" in text):
            return "region"
        if "doorbell" in text or "call" in text:
            return "doorbell"
        if "motion" in text or "move" in text:
            return "motion"
        if "blind" in text:
            return "blind"
        if "loss" in text:
            return "loss"
        if any(word in text for word in (
                "localio", "localalarm", "netalarm", "manualalarm")):
            return "io"
        if "storage" in text or "storrage" in text or "disk" in text:
            return "storage"
        if "analyze" in text or "analyse" in text:
            return "analyze"
        if "alarm" in text:
            return "alarm"
        return "event"

    def _on_alarm_event(self, event):
        if not self._active or not isinstance(event, dict):
            return
        channel = event.get("Channel")
        if channel is not None:
            try:
                if int(channel) != self._channel:
                    return
            except (TypeError, ValueError):
                pass
        name = str(event.get("Event") or event.get("Type") or "").strip()
        status = str(event.get("Status") or event.get("Action")
                     or "Start").strip().lower()
        kind = self._alarm_kind(event)
        if status in ("stop", "end", "0", "false", "inactive", "off"):
            self._clear_alarm_event(kind)
            return
        label, color = self.ALARM_STYLES.get(kind, self.ALARM_STYLES["event"])
        if kind == "event" and name:
            label = name.replace("Detect", "").upper()[:16] or "EVENT"
        self._alarm_current = kind
        self._alarm_seen_at = time.monotonic()
        self.event_status.emit(label, color)
        self._alarm_timer.start(8000)

    def _clear_alarm_event(self, kind=None):
        if kind is not None and kind != self._alarm_current:
            return
        if kind is not None:
            remaining = 3.0 - (time.monotonic() - self._alarm_seen_at)
            if remaining > 0:
                self._alarm_timer.start(int(remaining * 1000))
                return
        self._alarm_current = None
        self._alarm_timer.stop()
        self.event_status.emit("", "")

    def _on_keyframe(self):
        self._switch_target = None
        self._switch_timer.stop()
        self.keyframe.emit()

    def switch(self, stream, channel):
        if self._split_active:
            self._stream = stream
            self._channel = int(channel)
            return self._start_split(self._split_count)
        if self._thread is None:
            return False
        if self._recorder.is_recording:
            self._uncheck_record()
            self._stop_recording()
            self.notice.emit("Recording stopped for the channel switch")
        self._stream = stream
        self._channel = int(channel)
        self._clear_alarm_event()
        self._switch_target = (stream, int(channel))
        self._switch_mark = self._decoded
        self._focus_last = 0.0
        if self.focus_button.isChecked():
            self.focus_overlay.clear()
        self._switch_deadline = time.monotonic() + 2.0
        self._thread.switch(stream, channel)
        self._switch_timer.start()
        return True

    def _check_switch(self):
        if self._switch_target is None:
            self._switch_timer.stop()
            return
        if self._decoded > self._switch_mark:
            self._switch_target = None
            self._switch_timer.stop()
            return
        if time.monotonic() >= self._switch_deadline:
            self._switch_target = None
            self._switch_timer.stop()

    def stop(self, wait=False):
        if not self._compact:
            self._leave_split(wait=wait)
            self._split_count = 1
            self._select_split_button(1)
            self._set_split_enabled(False)
        self._stop_main_stream(wait=wait)

    def _stop_main_stream(self, wait=False):
        self._active = False
        with self._playback_space:
            self._playback_pending = 0
            self._playback_space.notify_all()
        self._stop_alarm_listener(wait=wait)
        self._clear_alarm_event()
        self._reset_focus()
        self._watchdog.stop()
        self._switch_timer.stop()
        self._switch_target = None
        self._uncheck_record()
        self._stop_recording()
        # Hide the frame immediately and repaint now; the device/player
        # cleanup runs afterwards and must never delay the visible change.
        self._image = None
        self._frame_size = None
        self.video_label.setPixmap(QPixmap())
        self.video_label.setText("no video")
        self._stack.setCurrentWidget(self.video_label)
        self._stack.repaint()
        self._set_status("")
        thread = self._thread
        self._thread = None
        if thread is not None:
            thread.stop()
            if wait:
                thread.wait(3000)
            thread.finished.connect(thread.deleteLater)
        self._media_generation += 1
        if wait:
            self._stop_media(self._media_generation)
        else:
            generation = self._media_generation
            QTimer.singleShot(0, lambda: self._stop_media(generation))
        self._playback_mode = False
        self._playback_data = None

    def _stop_media(self, generation):
        if generation != self._media_generation:
            return
        self._preroll_active = False
        self._preroll_frames = []
        self._preroll_timer.stop()
        self._preroll_feed_timer.stop()
        if self._stream_device is not None:
            self._stream_device.end()
            self._stream_device = None
        if self._player is not None:
            self._player.stop()
            self._player.setSource(QUrl())
        self._decoder.stop()
        if self._av_decoder is not None:
            self._av_decoder.stop()
        if self._audio is not None:
            self._audio.stop()

    def _on_frame(self, generation, data):
        if generation != self._decoder.generation:
            return
        self._last_frame_time = time.monotonic()
        image = QImage.fromData(data, "JPG")
        if image.isNull():
            return
        self._show_image(image)

    def _update_pixmap(self):
        if self._image is None or self._stack.currentWidget() is not self.video_label:
            return
        pixmap = QPixmap.fromImage(self._image)
        self.video_label.setPixmap(pixmap.scaled(
            self.video_label.size(),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.FastTransformation))

    def resizeEvent(self, event):
        self._update_pixmap()
        self._position_focus_overlay()
        super().resizeEvent(event)

    def showEvent(self, event):
        super().showEvent(event)
        QTimer.singleShot(0, self._position_focus_overlay)

    def _on_stats(self, text):
        if self._frame_size is not None:
            resolution = "%dx%d" % self._frame_size
        elif self._image is not None:
            resolution = "%dx%d" % (self._image.width(), self._image.height())
        else:
            resolution = "?x?"
        self._set_status("%s channel %d — %s  %s" % (
            self._stream, self._channel + 1, resolution, text))

    def _on_failed(self, text):
        if not self._active:
            return
        self._set_status("Error: %s" % text)
        if is_connection_error(text):
            self.lost.emit(str(text))

    def _on_finished(self):
        thread = self.sender()
        if thread is self._thread:
            self._thread = None
            self._stop_alarm_listener()
            self._clear_alarm_event()
        if thread is not None:
            thread.deleteLater()

    def _toggle_recording(self, checked):
        if not checked:
            self._stop_recording()
            return
        if not self._active:
            self._uncheck_record()
            return
        codec = self._qt_codec or self.codec or ""
        suffix = {"h264": ".h264", "h265": ".h265", "mpeg4": ".m4v",
                  "jpeg": ".mjpeg"}.get(codec, ".bin")
        settings = QSettings("xmdm3", "xmdms")
        start_dir = str(settings.value("video_dir", "", type=str) or "")
        device = self._device if isinstance(self._device, dict) else {}
        base = "%s_%s" % ((device.get("ip") or "stream").replace(".", "-"),
                          time.strftime("%Y%m%d-%H%M%S"))
        path, _ = QFileDialog.getSaveFileName(
            self, "Save stream", os.path.join(start_dir, base + suffix),
            "Video stream (*%s);;All files (*)" % suffix)
        if not path:
            self._uncheck_record()
            return
        settings.setValue("video_dir", os.path.dirname(path))
        error = self._recorder.start(path, wait_keyframe=(codec != "jpeg"))
        if error is not None:
            self._uncheck_record()
            self.notice.emit("Cannot save stream: %s" % error)
            return
        self.record_label.setText("REC")
        self.notice.emit("Saving stream to %s" % path)

    def _stop_recording(self):
        result = self._recorder.stop()
        self.record_label.setText("")
        if result is None:
            return
        path, size = result
        if size >= 1048576:
            text = "%.1f MB" % (size / 1048576.0)
        elif size >= 1024:
            text = "%.1f KB" % (size / 1024.0)
        else:
            text = "%d B" % size
        self.notice.emit("Stream saved: %s (%s)" % (path, text))

    def _uncheck_record(self):
        self.record_button.blockSignals(True)
        self.record_button.setChecked(False)
        self.record_button.blockSignals(False)

    def _on_mute(self, checked):
        if self._audio is not None:
            self._audio.set_muted(checked)

    def _on_volume(self, value):
        if self._audio is not None:
            self._audio.set_volume(value / 100.0)


class WallTile(QWidget):
    """Container for one split tile; double-click maximizes it."""

    activated = Signal()

    def mouseDoubleClickEvent(self, event):
        self.activated.emit()
        event.accept()

    def eventFilter(self, watched, event):
        if event.type() == QEvent.Type.MouseButtonDblClick:
            self.activated.emit()
            return True
        return super().eventFilter(watched, event)


class VideoWall(QWidget):
    """Grid of compact video tiles for split playback."""

    COLUMNS = {4: 2, 9: 3, 16: 4, 36: 6}
    lost = Signal(str)
    notice = Signal(str)
    maximized_changed = Signal(bool, int)

    def __init__(self, parent=None):
        super().__init__(parent)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        self._views = QStackedWidget()
        outer.addWidget(self._views)

        self._grid_page = QWidget()
        self._grid = QGridLayout(self._grid_page)
        self._grid.setContentsMargins(0, 0, 0, 0)
        self._grid.setSpacing(2)
        self._views.addWidget(self._grid_page)

        self._max_page = QWidget()
        self._max_layout = QVBoxLayout(self._max_page)
        self._max_layout.setContentsMargins(0, 0, 0, 0)
        self._max_layout.setSpacing(0)
        self._views.addWidget(self._max_page)

        self._views.setCurrentWidget(self._grid_page)
        self._tiles = []
        self._tile_by_index = {}
        self._channel_by_index = {}
        self._containers = []
        self._columns = 2
        self._max_container = None
        self._max_index = None
        self._active = False
        self._device = None
        self._username = "admin"
        self._password = ""
        self._stream = "Main"

    def is_active(self):
        return self._active

    def is_maximized(self):
        return self._max_container is not None

    def toggle_maximized(self, index):
        if self._max_container is not None:
            self.restore_maximized()
            return
        try:
            index = int(index)
        except (TypeError, ValueError):
            return
        if not 0 <= index < len(self._containers):
            return
        container = self._containers[index]
        tile = self._tile_by_index.get(index)
        if tile is None or not tile.is_active():
            return
        self._grid.removeWidget(container)
        container.setParent(self._max_page)
        self._max_layout.addWidget(container)
        self._max_container = container
        self._max_index = index
        self._views.setCurrentWidget(self._max_page)
        # The maximized view always uses the main stream, even when the grid
        # itself is running on substreams.
        if tile._stream != "Main" or not tile.is_active():
            self._start_tile(tile, index, "Main")
        self.maximized_changed.emit(
            True, self._channel_by_index.get(index, index))

    def _start_tile(self, tile, index, stream):
        if self._device is None:
            return
        channel = self._channel_by_index.get(index, index)
        tile.start(
            self._device, self._username, self._password,
            stream=stream, channel=channel)

    def restore_maximized(self):
        container = self._max_container
        index = self._max_index
        if container is None or index is None:
            return
        self._max_layout.removeWidget(container)
        self._grid.addWidget(
            container, index // self._columns, index % self._columns)
        tile = self._tile_by_index.get(index)
        if tile is not None and (
                tile._stream != self._stream or not tile.is_active()):
            self._start_tile(tile, index, self._stream)
        self._max_container = None
        self._max_index = None
        self._views.setCurrentWidget(self._grid_page)
        self.maximized_changed.emit(
            False, self._channel_by_index.get(index, index))

    def start(self, device, username, password, stream, count, channels,
              start_channel=0):
        self.stop(wait=True)
        self._device = device
        self._username = username
        self._password = password
        self._stream = stream
        count = max(1, min(36, int(count)))
        channels = max(0, int(channels))
        try:
            start_channel = max(0, int(start_channel))
        except (TypeError, ValueError):
            start_channel = 0
        columns = self.COLUMNS.get(count)
        if columns is None:
            columns = max(1, int(math.ceil(math.sqrt(count))))
        self._columns = columns
        rows = (count + columns - 1) // columns
        for column in range(columns):
            self._grid.setColumnStretch(column, 1)
        for row in range(rows):
            self._grid.setRowStretch(row, 1)
        for index in range(count):
            container = WallTile()
            channel = start_channel + index
            container.activated.connect(
                lambda idx=index: self.toggle_maximized(idx))
            self._containers.append(container)
            if channel < channels:
                layout = QVBoxLayout(container)
                layout.setContentsMargins(0, 0, 0, 0)
                layout.setSpacing(0)
                label = QLabel(str(channel + 1))
                label.setStyleSheet(
                    "color: #E0E0E0; background-color: #202020; "
                    "padding: 1px 4px;")
                tile = VideoPanel(container, compact=True)
                tile.lost.connect(self.lost.emit)
                tile.notice.connect(self.notice.emit)
                layout.addWidget(label)
                layout.addWidget(tile, 1)
                tile.start(
                    device, username, password, stream=stream,
                    channel=channel)
                self._tiles.append(tile)
                self._tile_by_index[index] = tile
                self._channel_by_index[index] = channel
                container.setToolTip(tr("Double-click to maximize"))
            else:
                label = QLabel("—")
                label.setAlignment(Qt.AlignmentFlag.AlignCenter)
                label.setStyleSheet(
                    "color: #707070; background-color: #101010;")
                layout = QVBoxLayout(container)
                layout.setContentsMargins(0, 0, 0, 0)
                layout.addWidget(label)
            self._grid.addWidget(
                container, index // columns, index % columns)
            for child in container.findChildren(QWidget):
                child.installEventFilter(container)
        self._views.setCurrentWidget(self._grid_page)
        self._active = True

    def stop(self, wait=False):
        self._max_container = None
        self._max_index = None
        self._views.setCurrentWidget(self._grid_page)
        tiles = self._tiles
        self._tiles = []
        self._tile_by_index = {}
        self._channel_by_index = {}
        self._containers = []
        # Tiles own their threads and media objects; stop them synchronously
        # before the containing widgets are deleted.
        for tile in tiles:
            tile.stop(wait=True)
        for layout in (self._grid, self._max_layout):
            while layout.count():
                item = layout.takeAt(0)
                widget = item.widget()
                if widget is not None:
                    widget.hide()
                    widget.deleteLater()
        for column in range(self._grid.columnCount()):
            self._grid.setColumnStretch(column, 0)
        for row in range(self._grid.rowCount()):
            self._grid.setRowStretch(row, 0)
        self._device = None
        self._active = False


class SeekSlider(QSlider):
    """Slider that jumps to the clicked position and supports dragging."""

    def _value_at(self, position):
        span = self.width()
        if span <= 0:
            return self.value()
        return self.style().sliderValueFromPosition(
            self.minimum(), self.maximum(), int(position), span)

    def mousePressEvent(self, event):
        if (event.button() == Qt.MouseButton.LeftButton
                and self.maximum() > self.minimum()
                and self.isEnabled()):
            self.setSliderDown(True)
            value = self._value_at(event.position().x())
            self.setValue(value)
            self.sliderMoved.emit(value)
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self.isSliderDown():
            value = self._value_at(event.position().x())
            self.setValue(value)
            self.sliderMoved.emit(value)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if self.isSliderDown():
            self.setSliderDown(False)
            event.accept()
            return
        super().mouseReleaseEvent(event)


class NetipPlaybackDownloadThread(QThread):
    """Download record fragments over NETIP into raw files or MP4."""

    progress = Signal(int, int)
    status = Signal(str)
    failed = Signal(str)
    message = Signal(str)
    file_done = Signal(str, int)

    def __init__(self, device, username, password, channel, stream, jobs,
                 parent=None):
        super().__init__(parent)
        self._device = dict(device) if isinstance(device, dict) else {}
        self._username = username
        self._password = password
        self._channel = int(channel)
        self._stream = stream
        self._jobs = [dict(job) for job in (jobs or [])]
        self._camera = None
        self._stop = False
        self._buffer = bytearray()
        self._done_bytes = 0
        self._total_bytes = 0
        self._failures = 0
        for job in self._jobs:
            try:
                self._total_bytes += max(0, int(job.get("size") or 0))
            except (TypeError, ValueError):
                pass

    def cancel(self):
        self._stop = True
        camera = self._camera
        if camera is not None:
            try:
                camera.close()
            except Exception:
                pass

    @staticmethod
    def _release_busy(camera):
        try:
            camera.busy.release()
        except (AttributeError, RuntimeError):
            pass

    def _open_camera(self):
        device = self._device
        address = device.get("cloud_id") or device.get("ip") or ""
        camera = DVRIPCam(
            address, user=self._username, password=self._password,
            port=int(device.get("tcp_port") or 34567))
        self._camera = camera
        if device.get("no_md5"):
            camera.hash_pass = self._password
        if device.get("cloud_id"):
            load_cloud_patch()
            if device.get("rps", True):
                os.environ["RPS"] = "1"
            else:
                os.environ.pop("RPS", None)
            camera._cloud_device = True
        elif not tcp_reachable(device.get("ip") or "", camera.port):
            raise RuntimeError("Cannot connect to %s:%s (unreachable)" % (
                device.get("ip") or "", camera.port))
        camera.connect(timeout=8.0)
        if not camera.login():
            raise RuntimeError(login_failure_text(camera))
        camera.timeout = 8
        return camera

    def _recv_exact(self, camera, size, timeout):
        data = bytearray()
        idle = time.monotonic()
        while len(data) < size:
            if self._stop:
                return None
            if self._buffer:
                count = min(size - len(data), len(self._buffer))
                data.extend(self._buffer[:count])
                del self._buffer[:count]
                idle = time.monotonic()
                continue
            socket_obj = getattr(camera, "socket", None)
            if socket_obj is None:
                return None
            try:
                socket_obj.settimeout(0.25)
                chunk = socket_obj.recv(65536)
            except socket.timeout:
                if time.monotonic() - idle > timeout:
                    return None
                continue
            except OSError:
                return None
            if not chunk:
                return None
            self._buffer.extend(chunk)
            idle = time.monotonic()
        return bytes(data)

    def _claim(self, camera, segment, stream_type):
        body = build_playback_payload(
            "Claim", self._channel, stream_type, "ByName",
            str(segment.get("FileName") or ""),
            str(segment.get("BeginTime") or ""),
            str(segment.get("EndTime") or ""))
        try:
            camera.socket.settimeout(camera.timeout or 8)
        except (AttributeError, OSError):
            pass
        reply = camera.send(1424, body)
        self._release_busy(camera)
        ret = reply.get("Ret") if isinstance(reply, dict) else reply
        if isinstance(ret, int) and ret not in camera.OK_CODES:
            raise RuntimeError("Claim failed: Ret=%s (%s)" % (
                ret, RESULT_CODES.get(ret, "unknown")))

    def _stop_download(self, camera, segment, stream_type):
        try:
            body = build_playback_payload(
                "DownloadStop", self._channel, stream_type, "ByName",
                str(segment.get("FileName") or ""),
                str(segment.get("BeginTime") or ""),
                str(segment.get("EndTime") or ""))
            self._release_busy(camera)
            try:
                camera.socket.settimeout(0.5)
            except (AttributeError, OSError):
                pass
            camera.send(1420, body, wait_response=True)
            self._release_busy(camera)
            try:
                camera.socket.settimeout(camera.timeout or 8)
            except (AttributeError, OSError):
                pass
        except Exception:
            pass

    def _download_segment(self, camera, segment, handle, stream_type):
        body = build_playback_payload(
            "DownloadStart", self._channel, stream_type, "ByName",
            str(segment.get("FileName") or ""),
            str(segment.get("BeginTime") or ""),
            str(segment.get("EndTime") or ""))
        self._release_busy(camera)
        camera.send(1420, body, wait_response=False)
        self._release_busy(camera)
        written = 0
        try:
            while not self._stop:
                header = self._recv_exact(camera, 20, 3.0)
                if header is None:
                    if self._stop:
                        return written
                    raise RuntimeError("Download timed out")
                try:
                    head, _version, _session, _seq, msgid, length = (
                        struct.unpack("BB2xII2xHI", header))
                except struct.error:
                    raise RuntimeError("Invalid download header")
                if head != 0xFF:
                    raise RuntimeError("Invalid download stream")
                if length <= 0:
                    break
                if length > (32 << 20):
                    raise RuntimeError("Download payload is too large")
                payload = self._recv_exact(camera, length, 4.0)
                if payload is None:
                    if self._stop:
                        return written
                    raise RuntimeError("Download payload was truncated")
                if msgid in (1421, 1425):
                    continue
                try:
                    payload = camera._crypto_decrypt_payload(
                        payload, msgid)
                except Exception:
                    pass
                if not payload:
                    continue
                handle.write(payload)
                written += len(payload)
                self.progress.emit(
                    self._done_bytes + written, self._total_bytes)
        finally:
            self._stop_download(camera, segment, stream_type)
        return written

    def _convert_to_mp4(self, raw_path, final_path, codec):
        if FFMPEG_BINARY is None:
            return None
        input_format = "hevc" if codec == "h265" else "h264"
        command = [
            FFMPEG_BINARY, "-y", "-hide_banner", "-loglevel", "error",
            "-fflags", "+genpts", "-f", input_format, "-i", raw_path,
            "-c", "copy",
        ]
        if codec == "h265":
            command += ["-tag:v", "hvc1"]
        command += ["-movflags", "+faststart", final_path]
        try:
            process = subprocess.Popen(
                command, stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE)
        except OSError as error:
            self.message.emit("ffmpeg: %s" % error)
            return None
        while process.poll() is None:
            if self._stop:
                try:
                    process.terminate()
                    process.wait(2)
                except Exception:
                    try:
                        process.kill()
                    except OSError:
                        pass
                return None
            time.sleep(0.2)
        detail = b""
        if process.stderr is not None:
            try:
                detail = process.stderr.read()
            except OSError:
                detail = b""
        if (process.returncode != 0 or not os.path.isfile(final_path)
                or os.path.getsize(final_path) <= 0):
            lines = detail.decode(
                "utf-8", "replace").strip().splitlines()
            if lines:
                self.message.emit(lines[-1])
            try:
                os.remove(final_path)
            except OSError:
                pass
            return None
        return final_path

    def _run_job(self, camera, index, job):
        total_jobs = len(self._jobs)
        name = os.path.basename(str(job.get("path") or ""))
        self.status.emit(
            "Downloading %s (%d/%d)" % (name, index + 1, total_jobs))
        container = str(job.get("container") or "raw")
        codec = str(job.get("codec") or "h264")
        final_path = str(job.get("path") or "")
        if not final_path:
            raise RuntimeError("Missing destination path")
        temp_path = final_path + ".part"
        os.makedirs(os.path.dirname(final_path) or ".", exist_ok=True)
        segments = [dict(item) for item in (
            job.get("segments") or []) if isinstance(item, dict)]
        if not segments:
            raise RuntimeError("No fragments to download")
        stream_type = 1 if str(self._stream).lower() == "sub" else 0 if \
            str(self._stream).lower() == "main" else int(self._stream or 0)
        job_bytes = 0
        try:
            with open(temp_path, "wb") as handle:
                for segment in segments:
                    if self._stop:
                        break
                    self._claim(camera, segment, stream_type)
                    chunk = self._download_segment(
                        camera, segment, handle, stream_type)
                    job_bytes += chunk
                    self._done_bytes += chunk
                    if self._stop:
                        break
        except Exception:
            try:
                os.remove(temp_path)
            except OSError:
                pass
            raise

        if self._stop:
            try:
                os.remove(temp_path)
            except OSError:
                pass
            return
        if job_bytes <= 0:
            try:
                os.remove(temp_path)
            except OSError:
                pass
            raise RuntimeError("No data received")

        if container == "mp4":
            self.status.emit("Converting %s to MP4..." % name)
            converted = self._convert_to_mp4(temp_path, final_path, codec)
            if self._stop:
                for path in (temp_path, final_path):
                    try:
                        os.remove(path)
                    except OSError:
                        pass
                return
            if converted:
                os.remove(temp_path)
                final_path = converted
            else:
                raw_ext = "h265" if codec == "h265" else "h264"
                raw_path = os.path.splitext(final_path)[0] + "." + raw_ext
                try:
                    os.replace(temp_path, raw_path)
                except OSError as error:
                    raise RuntimeError("Cannot save raw stream: %s" % error)
                self.message.emit(
                    "MP4 conversion failed; saved raw stream to %s"
                    % raw_path)
                final_path = raw_path
        else:
            try:
                os.replace(temp_path, final_path)
            except OSError as error:
                raise RuntimeError("Cannot save file: %s" % error)

        try:
            size = os.path.getsize(final_path)
        except OSError:
            size = 0
        self.file_done.emit(final_path, size)
        self.status.emit("Saved %s" % final_path)

    def run(self):
        if DVRIPCam is None:
            self.failed.emit("python-dvr (dvrip.py) is not available")
            return
        camera = None
        try:
            self.status.emit("Connecting...")
            camera = self._open_camera()
            self._camera = camera
            if self._stop:
                return
            for index, job in enumerate(self._jobs):
                if self._stop:
                    break
                try:
                    self._run_job(camera, index, job)
                except Exception as error:
                    if self._stop:
                        break
                    self._failures += 1
                    self.message.emit("%s: %s" % (
                        os.path.basename(str(job.get("path") or "file")),
                        error))
            if not self._stop:
                self.status.emit(
                    "Download complete" if self._failures == 0
                    else "Download finished with errors")
        except Exception as error:
            if not self._stop:
                self.failed.emit("%s: %s" % (
                    type(error).__name__, error))
        finally:
            self._camera = None
            if camera is not None:
                try:
                    camera.close()
                except Exception:
                    pass


class PlaybackDownloadDialog(QDialog):
    """Choose destination and container for recorded-fragment downloads."""

    def __init__(self, device, channel, records, parent=None):
        super().__init__(parent)
        self._device = dict(device) if isinstance(device, dict) else {}
        self._channel = max(0, int(channel))
        self._records = [
            dict(record) for record in (records or [])
            if isinstance(record, dict)]
        self._jobs = []
        self.setWindowTitle(tr("Download recordings"))
        self.resize(640, 500)
        self.setMinimumSize(560, 420)

        settings = QSettings("xmdm3", "xmdms")
        start_dir = str(
            settings.value("playback_dir", "", type=str)
            or settings.value("video_dir", "", type=str) or "")
        if not start_dir:
            start_dir = os.path.expanduser("~")

        self.dir_edit = QLineEdit(start_dir)
        self.browse_button = QPushButton(tr("Browse..."))
        self.browse_button.clicked.connect(self._choose_dir)
        dir_row = QHBoxLayout()
        dir_row.addWidget(self.dir_edit, 1)
        dir_row.addWidget(self.browse_button)

        self.raw_radio = QRadioButton()
        self.mp4_radio = QRadioButton(tr("MP4"))
        self.mp4_radio.setChecked(FFMPEG_BINARY is not None)
        self.raw_radio.setChecked(FFMPEG_BINARY is None)
        self.raw_radio.toggled.connect(self._rebuild)
        self.mp4_radio.toggled.connect(self._rebuild)
        if FFMPEG_BINARY is None:
            self.mp4_radio.setEnabled(False)
            self.mp4_radio.setToolTip(
                tr("MP4 conversion requires ffmpeg."))
        format_row = QHBoxLayout()
        format_row.addWidget(self.raw_radio)
        format_row.addWidget(self.mp4_radio)
        format_row.addStretch(1)

        self.list_widget = QListWidget()
        self.list_widget.setMinimumHeight(120)
        self.summary_label = QLabel("")
        self.summary_label.setWordWrap(True)

        form = QFormLayout()
        form.setFieldGrowthPolicy(
            QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        form.addRow(tr("Destination folder:"), dir_row)
        form.addRow(tr("Format:"), format_row)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok
            | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(
            QDialogButtonBox.StandardButton.Ok).setText(tr("Download"))
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(QLabel(tr("Files:")))
        layout.addWidget(self.list_widget, 1)
        layout.addWidget(self.summary_label)
        layout.addWidget(buttons)

        self.dir_edit.textChanged.connect(self._rebuild)
        self._update_raw_label()
        self._rebuild()

    @staticmethod
    def _parse_time(value):
        try:
            return datetime.strptime(
                str(value or ""), "%Y-%m-%d %H:%M:%S")
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _file_size(value):
        if isinstance(value, int):
            return max(0, value)
        text = str(value or "").strip()
        if not text:
            return 0
        try:
            if text.lower().startswith("0x"):
                return int(text, 16)
            return int(text, 10)
        except ValueError:
            return 0

    @staticmethod
    def _size_text(value):
        value = max(0, int(value or 0))
        if value >= 1073741824:
            return "%.1f GB" % (value / 1073741824.0)
        if value >= 1048576:
            return "%.1f MB" % (value / 1048576.0)
        if value >= 1024:
            return "%.1f KB" % (value / 1024.0)
        return "%d B" % value

    @staticmethod
    def _safe_name(value):
        text = str(value or "device").strip()
        text = re.sub(r"[^A-Za-z0-9._-]+", "-", text)
        text = text.replace(".", "-").strip("-_")
        return text or "device"

    @staticmethod
    def _segments(record):
        segments = record.get("segments")
        if isinstance(segments, list) and segments:
            return [dict(item) for item in segments
                    if isinstance(item, dict)]
        return [dict(record)]

    @classmethod
    def _codec(cls, record):
        codec = str(record.get("codec") or "").strip().lower()
        if codec in ("h264", "h265"):
            return codec
        names = " ".join(
            str(item.get("FileName") or "")
            for item in cls._segments(record)).lower()
        if ".h265" in names or ".265" in names or ".hevc" in names:
            return "h265"
        return "h264"

    @classmethod
    def _record_size(cls, record):
        total = 0
        for segment in cls._segments(record):
            total += cls._file_size(segment.get("FileLength"))
        if total == 0:
            total = cls._file_size(record.get("FileLength"))
        return total

    def _container(self):
        return "mp4" if self.mp4_radio.isChecked() else "raw"

    def _extension(self, codec):
        if self._container() == "mp4":
            return ".mp4"
        return ".h265" if codec == "h265" else ".h264"

    def _base_name(self, record):
        segments = self._segments(record)
        begin = self._parse_time(record.get("BeginTime"))
        end = self._parse_time(record.get("EndTime"))
        if begin is not None:
            date_text = begin.strftime("%Y-%m-%d")
            time_text = begin.strftime("%H-%M-%S")
        else:
            date_text = datetime.now().strftime("%Y-%m-%d")
            time_text = datetime.now().strftime("%H-%M-%S")
        multi = len(segments) > 1 or str(
            record.get("mode") or "").lower() == "bytime"
        if multi and end is not None:
            time_text += "_to_" + end.strftime("%H-%M-%S")
        return "%s_ch%02d_%s_%s" % (
            self._safe_name(
                self._device.get("host_name")
                or self._device.get("cloud_id")
                or self._device.get("ip") or "device"),
            self._channel + 1, date_text, time_text)

    def _update_raw_label(self):
        codecs = {self._codec(record) for record in self._records}
        if codecs == {"h265"}:
            self.raw_radio.setText(tr("Raw H.265"))
        elif codecs == {"h264"}:
            self.raw_radio.setText(tr("Raw H.264"))
        else:
            self.raw_radio.setText(tr("Raw stream"))

    def _rebuild(self, *_args):
        if not hasattr(self, "list_widget"):
            return
        self._update_raw_label()
        directory = os.path.abspath(os.path.expanduser(
            self.dir_edit.text().strip() or "."))
        container = self._container()
        self.list_widget.clear()
        self._jobs = []
        used = set()
        total = 0
        for record in self._records:
            codec = self._codec(record)
            extension = self._extension(codec)
            base = self._base_name(record)
            filename = base + extension
            suffix = 1
            while (filename in used
                   or os.path.exists(os.path.join(directory, filename))):
                suffix += 1
                filename = "%s_%d%s" % (base, suffix, extension)
            used.add(filename)
            segments = self._segments(record)
            size = self._record_size(record)
            total += size
            job = {
                "path": os.path.join(directory, filename),
                "segments": segments,
                "begin": str(record.get("BeginTime") or ""),
                "end": str(record.get("EndTime") or ""),
                "codec": codec,
                "size": size,
                "container": container,
                "raw_ext": "h265" if codec == "h265" else "h264",
            }
            self._jobs.append(job)
            self.list_widget.addItem(filename)
        self.summary_label.setText(
            tr("%d file(s), %s") % (
                len(self._jobs), self._size_text(total)))

    def _choose_dir(self):
        directory = QFileDialog.getExistingDirectory(
            self, tr("Select destination folder"),
            self.dir_edit.text().strip() or os.path.expanduser("~"))
        if directory:
            self.dir_edit.setText(directory)

    def accept(self):
        directory = os.path.abspath(os.path.expanduser(
            self.dir_edit.text().strip()))
        if not self.dir_edit.text().strip():
            QMessageBox.warning(
                self, tr("Download recordings"),
                tr("Select a destination folder."))
            return
        try:
            os.makedirs(directory, exist_ok=True)
        except OSError as error:
            QMessageBox.warning(
                self, tr("Download recordings"),
                tr("Cannot create destination folder: ") + str(error))
            return
        self.dir_edit.setText(directory)
        QSettings("xmdm3", "xmdms").setValue("playback_dir", directory)
        self._rebuild()
        super().accept()

    def jobs(self):
        return [dict(job) for job in self._jobs]


class PlaybackWindow(QDialog):
    """Recorded-video search and playback for the connected device."""

    def __init__(self, device, username, password, channel_count=16,
                 channel=1, stream=0, parent=None):
        super().__init__(parent)
        self._device = dict(device) if isinstance(device, dict) else {}
        self._username = username
        self._password = password
        self._search_thread = None
        self._records = []
        self._search_mode = "event"
        self._search_channel = 0
        self._search_stream = "Main"
        self._search_begin = ""
        self._search_end = ""
        self._searching = False
        self._download_thread = None
        self._download_progress = None
        self._download_cancelled = False
        self._current_record = None
        self._started = False
        self._paused = False
        self._closing = False
        self._seeking = False
        self._seek_pending = False
        self._clock_started = None
        self._segment_offset = 0.0
        self._position = 0.0
        self._duration_secs = 0.0
        self._speed = 1.0
        self._file_begin = None
        self._file_end = None
        self._play_channel = 0
        self._play_stream = "Main"
        self._play_codec = "h264"
        self._file_size_bytes = 0
        self._file_label = ""

        self.setWindowTitle(tr("Record playback"))
        self.resize(1120, 700)
        self.setMinimumSize(820, 520)
        self.setSizeGripEnabled(True)

        self._clock_timer = QTimer(self)
        self._clock_timer.setInterval(250)
        self._clock_timer.timeout.connect(self._tick)

        self.device_label = QLabel(
            str(self._device.get("host_name")
                or self._device.get("cloud_id")
                or self._device.get("ip") or "device"))
        self.device_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse)
        self.device_label.setStyleSheet("font-weight: 600;")
        self.device_label.setSizePolicy(
            QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.device_label.setToolTip(self.device_label.text())

        self.channel_combo = QComboBox()
        count = max(1, int(channel_count or 1))
        for index in range(1, count + 1):
            self.channel_combo.addItem("CAM%02d" % index, index)
        position = self.channel_combo.findData(int(channel or 1))
        if position >= 0:
            self.channel_combo.setCurrentIndex(position)

        self.stream_combo = QComboBox()
        self.stream_combo.addItem(tr("Main"), 0)
        self.stream_combo.addItem(tr("Sub"), 1)
        self.stream_combo.setCurrentIndex(1 if int(stream or 0) else 0)

        self.type_combo = QComboBox()
        for label, value in (
                (tr("All"), "*"), (tr("Alarm"), "A"),
                (tr("Motion"), "M"), (tr("Regular"), "R"),
                (tr("Manual"), "H")):
            self.type_combo.addItem(label, value)

        now = QDateTime.currentDateTime()
        self.start_date_edit = QDateEdit(now.date())
        self.start_time_edit = QTimeEdit(QTime(0, 0, 0))
        self.end_date_edit = QDateEdit(now.date())
        self.end_time_edit = QTimeEdit(now.time())
        for edit in (self.start_date_edit, self.end_date_edit):
            edit.setDisplayFormat("yyyy-MM-dd")
            edit.setCalendarPopup(True)
        for edit in (self.start_time_edit, self.end_time_edit):
            edit.setDisplayFormat("HH:mm:ss")
            edit.setTimeRange(QTime(0, 0, 0), QTime(23, 59, 59))

        self.event_radio = QRadioButton(tr("By Event"))
        self.event_radio.setChecked(True)
        self.time_radio = QRadioButton(tr("By Time"))
        self.mode_group = QButtonGroup(self)
        self.mode_group.addButton(self.event_radio)
        self.mode_group.addButton(self.time_radio)
        self.time_radio.toggled.connect(self._mode_changed)
        self.start_date_edit.dateChanged.connect(
            self._sync_time_mode_date)
        mode_row = QHBoxLayout()
        mode_row.setContentsMargins(0, 0, 0, 0)
        mode_row.setSpacing(8)
        mode_row.addWidget(self.event_radio)
        mode_row.addWidget(self.time_radio)
        mode_row.addStretch(1)

        self.search_button = QPushButton(tr("Search"))
        self.search_button.setMinimumHeight(28)
        self.search_button.clicked.connect(self._search)
        self.download_button = QPushButton(tr("Download"))
        self.download_button.setMinimumHeight(28)
        self.download_button.setEnabled(False)
        self.download_button.clicked.connect(self._download_checked)
        action_row = QHBoxLayout()
        action_row.setContentsMargins(0, 0, 0, 0)
        action_row.setSpacing(4)
        action_row.addWidget(self.search_button, 1)
        action_row.addWidget(self.download_button)

        form = QFormLayout()
        form.setContentsMargins(0, 0, 0, 0)
        form.setRowWrapPolicy(
            QFormLayout.RowWrapPolicy.WrapAllRows)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)
        form.setFormAlignment(Qt.AlignmentFlag.AlignTop)
        form.setFieldGrowthPolicy(
            QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        form.setHorizontalSpacing(4)
        form.setVerticalSpacing(4)
        form.addRow(tr("Mode:"), mode_row)
        form.addRow(tr("Channel:"), self.channel_combo)
        form.addRow(tr("Stream:"), self.stream_combo)
        form.addRow(tr("Type:"), self.type_combo)
        form.addRow(
            tr("Start:"),
            self._date_time_widget(
                self.start_date_edit, self.start_time_edit))
        form.addRow(
            tr("End:"),
            self._date_time_widget(
                self.end_date_edit, self.end_time_edit))
        form.addRow(action_row)

        self.table = QTableWidget(0, 2)
        self.table.setHorizontalHeaderLabels(
            [tr("Start"), tr("Size")])
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.setShowGrid(False)
        self.table.verticalHeader().setDefaultSectionSize(24)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(
            0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(
            1, QHeaderView.ResizeMode.ResizeToContents)
        self.table.itemDoubleClicked.connect(
            lambda *_: self._play_selected())
        self.table.itemChanged.connect(
            lambda *_: self._update_download_button())

        self.status_label = QLabel(tr("Select a recording to play."))
        self.status_label.setWordWrap(True)

        left = QWidget()
        left.setObjectName("PlaybackSidebar")
        left.setMinimumWidth(200)
        left.setMaximumWidth(300)
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(6, 6, 6, 6)
        left_layout.setSpacing(6)
        left_layout.addWidget(self.device_label)
        left_layout.addLayout(form)
        left_layout.addWidget(self.table, 1)
        left_layout.addWidget(self.status_label)

        self.title_label = QLabel(tr("Record playback"))
        self.title_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse)
        self.title_label.setStyleSheet("font-weight: 600;")
        self.title_label.setSizePolicy(
            QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.video_status = QLabel("")
        self.video_status.setWordWrap(True)
        self.video_status.setStyleSheet("color: palette(mid);")

        self.video = VideoPanel()
        self.video.controls_widget.hide()
        self.video.setMinimumSize(480, 270)
        self.video.status_changed.connect(self._on_video_status)
        self.video.playback_started.connect(self._on_playback_started)
        self.video.playback_finished.connect(self._on_playback_finished)
        self.video.playback_progress.connect(self._on_playback_progress)
        self.video.lost.connect(self._on_video_lost)
        self.video.notice.connect(self.video_status.setText)

        self.current_time_label = QLabel("00:00:00")
        self.current_time_label.setObjectName("TimeLabel")
        self.current_time_label.setMinimumWidth(72)
        self.current_time_label.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.total_time_label = QLabel("00:00:00")
        self.total_time_label.setObjectName("TimeLabel")
        self.total_time_label.setMinimumWidth(72)
        self.total_time_label.setAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)

        self.seek_slider = SeekSlider(Qt.Orientation.Horizontal)
        self.seek_slider.setRange(0, 0)
        self.seek_slider.setSingleStep(1)
        self.seek_slider.setPageStep(10)
        self.seek_slider.setMinimumHeight(22)
        self.seek_slider.setEnabled(False)
        self.seek_slider.sliderPressed.connect(self._on_seek_pressed)
        self.seek_slider.sliderMoved.connect(self._on_seek_moved)
        self.seek_slider.sliderReleased.connect(self._on_seek_released)
        self.seek_slider.setStyleSheet("""
            QSlider::groove:horizontal {
                height: 8px;
                background: palette(midlight);
                border-radius: 4px;
            }
            QSlider::sub-page:horizontal {
                background: palette(highlight);
                border-radius: 4px;
            }
            QSlider::handle:horizontal {
                width: 16px;
                margin: -6px 0;
                border-radius: 10px;
                background: palette(base);
                border: 2px solid palette(highlight);
            }
            QSlider::handle:horizontal:hover {
                background: palette(alternate-base);
            }
            QSlider::handle:horizontal:pressed {
                background: palette(midlight);
            }
            QSlider::sub-page:horizontal:disabled {
                background: palette(midlight);
            }
            QSlider::handle:horizontal:disabled {
                border-color: palette(mid);
                background: palette(midlight);
            }
        """)

        self.slow_button = self._transport_button(
            "«", tr("Slower"))
        self.slow_button.setObjectName("SpeedButton")
        self.slow_button.clicked.connect(
            lambda: self._step_speed(0.5))
        self.fast_button = self._transport_button(
            "»", tr("Faster"))
        self.fast_button.setObjectName("SpeedButton")
        self.fast_button.clicked.connect(
            lambda: self._step_speed(2.0))
        self.speed_label = QLabel(self._speed_text(1.0))
        self.speed_label.setObjectName("SpeedLabel")
        self.speed_label.setMinimumWidth(38)
        self.speed_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.back_button = self._transport_button(
            icon=self.style().standardIcon(
                QStyle.StandardPixmap.SP_MediaSeekBackward),
            tooltip=tr("Back 10 s"))
        self.back_button.setEnabled(False)
        self.back_button.clicked.connect(
            lambda: self._seek_relative(-10))
        self.play_button = QToolButton()
        self.play_button.setObjectName("PlayPrimary")
        self.play_button.setAutoRaise(True)
        self.play_button.setIcon(self.style().standardIcon(
            QStyle.StandardPixmap.SP_MediaPlay))
        self.play_button.setIconSize(QSize(18, 18))
        self.play_button.setToolTip(tr("Play"))
        self.play_button.setFixedSize(38, 38)
        self.play_button.clicked.connect(self._toggle_playback)
        self.forward_button = self._transport_button(
            icon=self.style().standardIcon(
                QStyle.StandardPixmap.SP_MediaSeekForward),
            tooltip=tr("Forward 10 s"))
        self.forward_button.setEnabled(False)
        self.forward_button.clicked.connect(
            lambda: self._seek_relative(10))
        self.stop_button = self._transport_button(
            icon=self.style().standardIcon(
                QStyle.StandardPixmap.SP_MediaStop),
            tooltip=tr("Stop"))
        self.stop_button.setEnabled(False)
        self.stop_button.clicked.connect(self._stop_playback)

        top_row = QHBoxLayout()
        top_row.setContentsMargins(0, 0, 0, 0)
        top_row.setSpacing(8)
        top_row.addWidget(self.current_time_label)
        top_row.addWidget(self.seek_slider, 1)
        top_row.addWidget(self.total_time_label)

        separator = QFrame()
        separator.setFrameShape(QFrame.Shape.VLine)
        separator.setFrameShadow(QFrame.Shadow.Sunken)

        bottom_row = QHBoxLayout()
        bottom_row.setContentsMargins(0, 0, 0, 0)
        bottom_row.setSpacing(6)
        bottom_row.addStretch(1)
        bottom_row.addWidget(self.slow_button)
        bottom_row.addWidget(self.speed_label)
        bottom_row.addWidget(self.fast_button)
        bottom_row.addWidget(separator)
        bottom_row.addWidget(self.back_button)
        bottom_row.addWidget(self.play_button)
        bottom_row.addWidget(self.forward_button)
        bottom_row.addWidget(self.stop_button)
        bottom_row.addStretch(1)

        transport = QFrame()
        transport.setObjectName("TransportBar")
        transport_layout = QVBoxLayout(transport)
        transport_layout.setContentsMargins(10, 6, 10, 6)
        transport_layout.setSpacing(2)
        transport_layout.addLayout(top_row)
        transport_layout.addLayout(bottom_row)
        transport.setStyleSheet("""
            QFrame#TransportBar {
                background: palette(alternate-base);
                border-top: 1px solid palette(mid);
            }
            QFrame#TransportBar QToolButton {
                border: none;
                border-radius: 7px;
                padding: 5px;
                font-size: 11pt;
            }
            QFrame#TransportBar QToolButton:hover {
                background: rgba(45, 125, 210, 0.14);
            }
            QFrame#TransportBar QToolButton:pressed {
                background: rgba(45, 125, 210, 0.28);
            }
            QFrame#TransportBar QToolButton:disabled {
                color: palette(mid);
            }
            QFrame#TransportBar QToolButton#PlayPrimary {
                background: palette(base);
                border: 2px solid palette(highlight);
                border-radius: 19px;
                padding: 0;
            }
            QFrame#TransportBar QToolButton#PlayPrimary:hover {
                background: palette(alternate-base);
            }
            QFrame#TransportBar QToolButton#PlayPrimary:pressed {
                background: palette(midlight);
            }
            QFrame#TransportBar QToolButton#PlayPrimary:disabled {
                background: palette(window);
                border-color: palette(mid);
            }
            QLabel#TimeLabel {
                color: palette(mid);
                font-family: monospace;
            }
            QLabel#SpeedLabel {
                color: palette(highlight);
                font-weight: 600;
            }
            QFrame#TransportBar QToolButton#SpeedButton {
                font-size: 14pt;
                font-weight: 600;
                color: palette(highlight);
                border: 1px solid palette(midlight);
                border-radius: 7px;
            }
            QFrame#TransportBar QToolButton#SpeedButton:hover {
                background: rgba(45, 125, 210, 0.14);
                border-color: palette(highlight);
            }
        """)

        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(4)
        right_layout.addWidget(self.title_label)
        right_layout.addWidget(self.video, 1)
        right_layout.addWidget(transport)
        right_layout.addWidget(self.video_status)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setChildrenCollapsible(False)
        splitter.setHandleWidth(6)
        splitter.addWidget(left)
        splitter.addWidget(right)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([230, 890])

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(splitter)
        self._update_play_button()

    @staticmethod
    def _speed_text(rate):
        try:
            rate = float(rate)
        except (TypeError, ValueError):
            rate = 1.0
        return "%g×" % rate

    @staticmethod
    def _date_time_widget(date_edit, time_edit):
        widget = QWidget()
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        layout.addWidget(date_edit, 1)
        time_edit.setFixedWidth(82)
        layout.addWidget(time_edit)
        return widget

    def _transport_button(self, text="", tooltip="", icon=None):
        button = QToolButton()
        button.setAutoRaise(True)
        if icon is not None:
            button.setIcon(icon)
            button.setIconSize(QSize(20, 20))
        if text:
            button.setText(text)
        if tooltip:
            button.setToolTip(tooltip)
        button.setMinimumSize(30, 30)
        return button

    @staticmethod
    def _file_size(value):
        if isinstance(value, int):
            return max(0, value)
        text = str(value or "").strip()
        if not text:
            return 0
        try:
            if text.lower().startswith("0x"):
                return int(text, 16)
            return int(text, 10)
        except ValueError:
            return 0

    @staticmethod
    def _size_text(value):
        value = max(0, int(value or 0))
        if value >= 1073741824:
            return "%.1f GB" % (value / 1073741824.0)
        if value >= 1048576:
            return "%.1f MB" % (value / 1048576.0)
        if value >= 1024:
            return "%.1f KB" % (value / 1024.0)
        return "%d B" % value

    @staticmethod
    def _parse_time(value):
        try:
            return datetime.strptime(
                str(value or ""), "%Y-%m-%d %H:%M:%S")
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _format_clock(seconds):
        seconds = max(0, int(seconds or 0))
        hours, remainder = divmod(seconds, 3600)
        minutes, seconds = divmod(remainder, 60)
        return "%02d:%02d:%02d" % (hours, minutes, seconds)

    @staticmethod
    def _short_time(value):
        text = str(value or "")
        if len(text) >= 19:
            return text[5:19]
        return text

    def _set_status(self, text):
        self.status_label.setText(str(text or ""))

    def _sync_time_mode_date(self, *_args):
        if self.time_radio.isChecked():
            self.end_date_edit.setDate(self.start_date_edit.date())

    def _clear_results(self):
        self.table.setRowCount(0)
        self._records = []
        self._set_status(tr("Select a recording to play."))
        self._update_download_button()

    def _mode_changed(self, checked=False):
        if self._closing:
            return
        time_mode = self.time_radio.isChecked()
        self._search_mode = "time" if time_mode else "event"
        self.end_date_edit.setEnabled(not time_mode)
        self.type_combo.setEnabled(not time_mode)
        if time_mode:
            self.end_date_edit.setDate(self.start_date_edit.date())
            self.start_time_edit.setTime(QTime(0, 0, 0))
            self.end_time_edit.setTime(QTime(23, 59, 59))
            index = self.type_combo.findData("*")
            if index >= 0:
                self.type_combo.setCurrentIndex(index)
        if self._started:
            self._stop_playback()
        self._clear_results()

    def _start_datetime(self):
        return QDateTime(
            self.start_date_edit.date(), self.start_time_edit.time())

    def _end_datetime(self):
        date = (self.start_date_edit.date()
                if self.time_radio.isChecked()
                else self.end_date_edit.date())
        return QDateTime(date, self.end_time_edit.time())

    def _checked_records(self):
        result = []
        for row in range(self.table.rowCount()):
            item = self.table.item(row, 0)
            if item is None:
                continue
            if item.checkState() != Qt.CheckState.Checked:
                continue
            record = item.data(Qt.ItemDataRole.UserRole)
            if isinstance(record, dict):
                result.append(record)
        return result

    def _update_download_button(self):
        if (self._closing or self._searching
                or self._download_thread is not None):
            self.download_button.setEnabled(False)
            return
        self.download_button.setEnabled(bool(self._checked_records()))

    def _set_controls_enabled(self, enabled):
        for widget in (
                self.event_radio, self.time_radio, self.channel_combo,
                self.stream_combo, self.type_combo,
                self.start_date_edit, self.start_time_edit,
                self.end_time_edit):
            widget.setEnabled(enabled)
        if enabled:
            time_mode = self.time_radio.isChecked()
            self.end_date_edit.setEnabled(not time_mode)
            self.type_combo.setEnabled(not time_mode)
        else:
            self.end_date_edit.setEnabled(False)
        self.search_button.setEnabled(enabled)
        if not enabled:
            self.download_button.setEnabled(False)

    def _search(self):
        if self._closing or self._searching:
            return
        thread = self._search_thread
        if thread is not None and thread.isRunning():
            return
        begin = self._start_datetime().toString(
            "yyyy-MM-dd HH:mm:ss")
        end = self._end_datetime().toString(
            "yyyy-MM-dd HH:mm:ss")
        if end <= begin:
            self._set_status(tr("Start date is after end date."))
            return
        time_mode = self.time_radio.isChecked()
        self._search_mode = "time" if time_mode else "event"
        self._search_begin = begin
        self._search_end = end
        self._search_channel = int(
            self.channel_combo.currentData() or 1) - 1
        self._search_stream = "Sub" if int(
            self.stream_combo.currentData() or 0) else "Main"
        event = "*" if time_mode else str(
            self.type_combo.currentData() or "*")
        self._searching = True
        self._set_controls_enabled(False)
        self._set_status(tr("Searching recordings..."))
        self.table.setRowCount(0)
        self._records = []
        self._update_play_button()
        self._update_download_button()
        thread = NetipPlaybackSearchThread(
            self._device, self._username, self._password,
            self._search_channel, begin, end,
            stream=1 if self._search_stream == "Sub" else 0,
            event=event,
            parent=self)
        thread.records.connect(self._on_records)
        thread.failed.connect(self._on_search_failed)
        thread.finished.connect(self._on_search_finished)
        self._search_thread = thread
        thread.start()

    def _on_search_finished(self):
        thread = self.sender()
        current = thread is self._search_thread
        if current:
            self._search_thread = None
            self._searching = False
            if not self._closing:
                self._set_controls_enabled(True)
                self._update_download_button()
        if thread is not None:
            thread.deleteLater()

    def _on_search_failed(self, text):
        if self._closing:
            return
        self._set_status(tr("Search failed: ") + str(text))

    def _add_record_row(self, record, checked=False):
        row = self.table.rowCount()
        self.table.insertRow(row)
        begin = str(record.get("BeginTime") or "")
        end = str(record.get("EndTime") or "")
        name = str(record.get("FileName") or "")
        begin_dt = self._parse_time(begin)
        end_dt = self._parse_time(end)
        seconds = 0
        if begin_dt is not None and end_dt is not None:
            seconds = max(0, int(
                (end_dt - begin_dt).total_seconds()))
        duration = self._format_clock(seconds)
        start_item = QTableWidgetItem(self._short_time(begin))
        start_item.setFlags(
            start_item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
        start_item.setCheckState(
            Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked)
        tooltip = begin
        if end:
            tooltip += "\n" + end
        if duration != "00:00:00":
            tooltip += "\n" + duration
        segments = record.get("segments")
        if isinstance(segments, list) and len(segments) > 1:
            tooltip += "\n%d fragments" % len(segments)
        if name:
            tooltip += "\n" + name
        start_item.setToolTip(tooltip)
        start_item.setData(Qt.ItemDataRole.UserRole, record)
        size_item = QTableWidgetItem(
            self._size_text(self._file_size(record.get("FileLength"))))
        size_item.setToolTip(name)
        self.table.setItem(row, 0, start_item)
        self.table.setItem(row, 1, size_item)
        return row

    def _on_records(self, records):
        if self._closing:
            return
        records = [dict(record) for record in (records or [])
                   if isinstance(record, dict)]
        self.table.blockSignals(True)
        self.table.setRowCount(0)
        self._records = []
        if self._search_mode == "time":
            total = 0
            for record in records:
                total += self._file_size(record.get("FileLength"))
            codec = "h264"
            for record in records:
                name = str(record.get("FileName") or "").lower()
                if name.endswith((".h265", ".265", ".hevc")):
                    codec = "h265"
                    break
            if records:
                record = {
                    "BeginTime": self._search_begin,
                    "EndTime": self._search_end,
                    "FileLength": total,
                    "FileName": "",
                    "segments": records,
                    "mode": "ByTime",
                    "codec": codec,
                }
                self._records = [record]
                self._add_record_row(record, checked=True)
        else:
            self._records = records
            for record in records:
                self._add_record_row(record, checked=False)
        self.table.blockSignals(False)
        if self._records:
            self.table.selectRow(0)
            count = len(self._records)
            self._set_status(
                tr("1 recording") if count == 1
                else tr("%d recordings") % count)
        else:
            self._set_status(tr("No recordings found."))
        self._update_play_button()
        self._update_download_button()

    def _selected_record(self):
        row = self.table.currentRow()
        if row < 0 and self.table.rowCount():
            row = 0
        if row < 0:
            return None
        item = self.table.item(row, 0)
        if item is None:
            return None
        record = item.data(Qt.ItemDataRole.UserRole)
        return record if isinstance(record, dict) else None

    def _play_selected(self):
        record = self._selected_record()
        if not isinstance(record, dict):
            self._set_status(tr("Select a recording to play."))
            return
        self._play_record(record)

    def _download_checked(self):
        if self._closing or self._download_thread is not None:
            return
        records = self._checked_records()
        if not records:
            self._set_status(tr("Check at least one fragment to download."))
            return
        channel = (
            self._search_channel if self._search_begin
            else int(self.channel_combo.currentData() or 1) - 1)
        stream = (
            self._search_stream if self._search_begin
            else ("Sub" if int(self.stream_combo.currentData() or 0)
                  else "Main"))
        dialog = PlaybackDownloadDialog(
            self._device, channel, records, self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        jobs = dialog.jobs()
        if not jobs:
            return
        thread = NetipPlaybackDownloadThread(
            self._device, self._username, self._password,
            channel, stream, jobs, self)
        progress = QProgressDialog(
            tr("Downloading..."), tr("Cancel"), 0, 1000, self)
        progress.setWindowTitle(tr("Download recordings"))
        progress.setWindowModality(Qt.WindowModality.WindowModal)
        progress.setMinimumDuration(0)
        progress.setAutoClose(False)
        progress.setAutoReset(False)
        progress.setValue(0)
        self._download_thread = thread
        self._download_progress = progress
        self._download_cancelled = False
        self._download_files = []
        self._download_warnings = []
        self.download_button.setEnabled(False)
        thread.progress.connect(self._on_download_progress)
        thread.status.connect(self._on_download_status)
        thread.message.connect(self._download_warnings.append)
        thread.failed.connect(self._download_warnings.append)
        thread.file_done.connect(
            lambda path, _size: self._download_files.append(path))
        thread.finished.connect(self._download_finished)
        progress.canceled.connect(self._cancel_download)
        thread.start()

    def _on_download_progress(self, done, total):
        progress = self._download_progress
        if progress is None:
            return
        if total > 0:
            progress.setValue(min(1000, int(done * 1000 / total)))
        else:
            progress.setValue(0)

    def _on_download_status(self, text):
        progress = self._download_progress
        if progress is not None:
            progress.setLabelText(tr(text))

    def _cancel_download(self):
        self._download_cancelled = True
        thread = self._download_thread
        if thread is not None:
            self._set_status(tr("Cancelling..."))
            thread.cancel()
        progress = self._download_progress
        if progress is not None:
            progress.setLabelText(tr("Cancelling..."))

    def _download_finished(self):
        thread = self._download_thread
        self._download_thread = None
        files = list(getattr(self, "_download_files", []))
        warnings = list(getattr(self, "_download_warnings", []))
        self._download_files = []
        self._download_warnings = []
        progress = self._download_progress
        self._download_progress = None
        if progress is not None:
            progress.close()
            progress.deleteLater()
        if thread is not None:
            thread.deleteLater()
        self._update_download_button()
        if self._closing:
            return
        if self._download_cancelled and not files:
            self._set_status(tr("Download cancelled."))
            return
        lines = []
        if files:
            lines.append(tr("Downloaded %d file(s):") % len(files))
            lines.extend(files)
        if warnings:
            if lines:
                lines.append("")
            lines.append(tr("Warnings:"))
            lines.extend(str(item) for item in warnings)
        if files:
            self._set_status(tr("Download complete"))
            QMessageBox.information(
                self, tr("Download recordings"),
                "\n".join(lines))
        else:
            self._set_status(tr("Download failed."))
            QMessageBox.warning(
                self, tr("Download recordings"),
                "\n".join(lines) if lines else tr("Download failed."))

    def _reset_clock(self, offset=0.0):
        self._position = max(0.0, float(offset))
        self._segment_offset = self._position
        self._clock_started = None
        self._update_position_ui(self._position)

    def _prepare_timeline(self, begin, end):
        self._file_begin = self._parse_time(begin)
        self._file_end = self._parse_time(end)
        if (self._file_begin is not None and self._file_end is not None
                and self._file_end > self._file_begin):
            self._duration_secs = (
                self._file_end - self._file_begin).total_seconds()
        else:
            self._duration_secs = 0.0
        duration = max(0, int(self._duration_secs))
        if duration > 0:
            self.seek_slider.setRange(0, duration)
            self.seek_slider.setEnabled(True)
            self.total_time_label.setText(self._format_clock(duration))
        else:
            self.seek_slider.setRange(0, 1000)
            self.seek_slider.setEnabled(False)
            self.total_time_label.setText("--:--:--")
        self.seek_slider.setValue(0)
        self.current_time_label.setText(self._format_clock(0))

    def _play_record(self, record):
        if not VideoPanel.available():
            self._set_status(tr("No video decoder is available."))
            return
        record = dict(record)
        filename = str(record.get("FileName") or "")
        begin = str(record.get("BeginTime") or "")
        end = str(record.get("EndTime") or "")
        size = self._file_size(record.get("FileLength"))
        codec = str(record.get("codec") or "").strip().lower()
        if codec not in ("h264", "h265"):
            codec = "h265" if filename.lower().endswith(
                (".h265", ".265", ".hevc")) else "h264"
        by_time = (str(record.get("mode") or "").lower() == "bytime"
                   or not filename)
        self._current_record = record
        self._play_channel = (
            self._search_channel if self._search_begin
            else int(self.channel_combo.currentData() or 1) - 1)
        self._play_stream = (
            self._search_stream if self._search_begin
            else ("Sub" if int(self.stream_combo.currentData() or 0)
                  else "Main"))
        self._play_codec = codec
        self._file_size_bytes = size
        if by_time:
            begin_dt = self._parse_time(begin)
            end_dt = self._parse_time(end)
            if begin_dt is not None and end_dt is not None:
                self._file_label = "%s ch%d %s - %s" % (
                    self.device_label.text(), self._play_channel + 1,
                    begin_dt.strftime("%Y-%m-%d %H:%M:%S"),
                    end_dt.strftime("%H:%M:%S"))
            else:
                self._file_label = "%s ch%d" % (
                    self.device_label.text(), self._play_channel + 1)
        else:
            self._file_label = "%s ch%d %s" % (
                self.device_label.text(), self._play_channel + 1,
                self._short_time(begin))
        self._speed = 1.0
        self._speed_label_update()
        self._paused = False
        self._prepare_timeline(begin, end)
        self._seek_pending = False
        self.title_label.setText(
            tr("Playing: ") + self._file_label)
        self._set_status(tr("Loading recording..."))
        self._start_segment(
            0.0, by_time=by_time, size=0 if by_time else size)

    def _start_segment(self, offset, by_time, size, seek=False):
        if not isinstance(self._current_record, dict):
            return False
        if self._file_begin is not None:
            begin_dt = self._file_begin + timedelta(seconds=offset)
            begin = begin_dt.strftime("%Y-%m-%d %H:%M:%S")
        else:
            begin = str(self._current_record.get("BeginTime") or "")
        end = str(self._current_record.get("EndTime") or "")
        filename = str(self._current_record.get("FileName") or "")
        if by_time:
            filename = ""
        playback = {
            "filename": filename,
            "begin": begin,
            "end": end,
            "stream": self._play_stream,
            "size": 0 if by_time else size,
            "codec": self._play_codec,
            "label": self._file_label,
            "mode": "ByTime" if by_time else "ByName",
        }
        started = self.video.start_playback(
            self._device, self._username, self._password, playback,
            stream=self._play_stream, channel=self._play_channel)
        if not started:
            self._started = False
            self._set_status(tr("No video decoder is available."))
            return False
        self._started = True
        self._speed_label_update()
        if self._speed != 1.0:
            self.video.set_playback_speed(self._speed)
        self._reset_clock(offset)
        self._seek_pending = bool(seek)
        self._clock_timer.stop()
        self._update_play_button()
        self.stop_button.setEnabled(True)
        seekable = self._duration_secs > 0
        self.back_button.setEnabled(seekable)
        self.forward_button.setEnabled(seekable)
        if self._paused:
            self.video.pause_playback(True)
        return True

    def _on_playback_started(self):
        if self._closing or not self._started:
            return
        self._seek_pending = False
        if self._paused:
            self._clock_started = None
            self._clock_timer.stop()
            self._set_status(tr("Paused"))
            return
        self._clock_started = time.monotonic()
        if self._duration_secs > 0:
            self._clock_timer.start()
        self._set_status(tr("Playing"))

    def _current_seconds(self):
        if self._clock_started is None:
            return min(self._duration_secs,
                       max(0.0, self._position))
        elapsed = time.monotonic() - self._clock_started
        position = self._segment_offset + elapsed * self._speed
        if self._duration_secs > 0:
            position = min(self._duration_secs, position)
        return max(0.0, position)

    def _freeze_clock(self):
        self._position = self._current_seconds()
        self._clock_started = None
        self._clock_timer.stop()

    def _tick(self):
        if (not self._started or self._paused or self._seeking
                or self._clock_started is None):
            return
        position = self._current_seconds()
        self._position = position
        self._update_position_ui(position)
        if self._duration_secs > 0 and position >= self._duration_secs:
            self._clock_timer.stop()

    def _update_position_ui(self, position):
        if self._duration_secs <= 0:
            return
        seconds = max(0, min(int(self._duration_secs), int(position)))
        if not self._seeking:
            self.seek_slider.setValue(seconds)
            self.current_time_label.setText(
                self._format_clock(seconds))

    def _on_seek_pressed(self):
        if not self._started:
            return
        self._seeking = True

    def _on_seek_moved(self, value):
        if not self._started:
            return
        self._seeking = True
        self.current_time_label.setText(
            self._format_clock(value))

    def _on_seek_released(self):
        if not self._started:
            self._seeking = False
            return
        value = self.seek_slider.value()
        self._seeking = False
        self._seek_to(float(value))

    def _seek_relative(self, delta):
        if not self._started or self._duration_secs <= 0:
            return
        self._seek_to(self._current_seconds() + delta)

    def _seek_to(self, seconds):
        if not self._started or self._duration_secs <= 0:
            return
        seconds = max(0.0, min(self._duration_secs - 0.5, float(seconds)))
        if abs(seconds - self._current_seconds()) < 1.0:
            self._update_position_ui(seconds)
            return
        was_paused = self._paused
        self._paused = False
        self._seek_pending = True
        self._position = seconds
        self._segment_offset = seconds
        self._clock_started = None
        self._clock_timer.stop()
        self.seek_slider.setValue(int(seconds))
        self.current_time_label.setText(
            self._format_clock(seconds))
        self._set_status(tr("Seeking..."))
        if not self._start_segment(
                seconds, by_time=True, size=0, seek=True):
            self._seek_pending = False
            return
        if was_paused:
            self._paused = True
            self._clock_started = None
            self._position = seconds
            self._clock_timer.stop()
            self.video.pause_playback(True)
            self._update_play_button()
            self._set_status(tr("Paused"))

    def _step_speed(self, factor):
        self._set_speed(self._speed * factor)

    def _set_speed(self, rate):
        try:
            rate = float(rate)
        except (TypeError, ValueError):
            return
        rate = max(0.25, min(8.0, rate))
        if abs(rate - self._speed) < 0.001:
            return
        if (self._started and not self._paused
                and self._clock_started is not None):
            self._freeze_clock()
            self._clock_started = time.monotonic()
            self._clock_timer.start()
        self._speed = rate
        self.video.set_playback_speed(rate)
        self._speed_label_update()
        self._set_status(tr("Speed: ") + self._speed_text(rate))

    def _speed_label_update(self):
        self.speed_label.setText(self._speed_text(self._speed))
        self.slow_button.setEnabled(self._speed > 0.25)
        self.fast_button.setEnabled(self._speed < 8.0)

    def _update_play_button(self):
        playing = self._started and not self._paused
        icon = (QStyle.StandardPixmap.SP_MediaPause if playing
                else QStyle.StandardPixmap.SP_MediaPlay)
        self.play_button.setIcon(self.style().standardIcon(icon))
        self.play_button.setToolTip(tr("Pause") if playing else tr("Play"))
        self.play_button.setEnabled(self._started or bool(self._records))

    def _toggle_playback(self):
        if self._closing:
            return
        if not self._started:
            self._play_selected()
            return
        self._paused = not self._paused
        if self._paused:
            self._freeze_clock()
            self.video.pause_playback(True)
            self._set_status(tr("Paused"))
        else:
            self.video.pause_playback(False)
            if not self._seek_pending:
                self._clock_started = time.monotonic()
                if self._duration_secs > 0:
                    self._clock_timer.start()
            self._set_status(tr("Playing"))
        self._update_play_button()

    def _stop_playback(self):
        self._started = False
        self._paused = False
        self._seeking = False
        self._seek_pending = False
        self._clock_timer.stop()
        self._clock_started = None
        self._position = 0.0
        self._segment_offset = 0.0
        self.video.stop()
        self._update_play_button()
        self.stop_button.setEnabled(False)
        self.back_button.setEnabled(False)
        self.forward_button.setEnabled(False)
        self.seek_slider.setEnabled(False)
        self.seek_slider.setValue(0)
        self.current_time_label.setText(self._format_clock(0))
        self.title_label.setText(tr("Record playback"))
        self._set_status(tr("Playback stopped"))

    def _on_playback_progress(self, received, total):
        if (self._closing or not self._started
                or self._duration_secs > 0):
            return
        if total > 0:
            position = min(1000, int(received * 1000 / total))
            self.seek_slider.setValue(position)
            self.current_time_label.setText(
                "%d%%" % (position // 10))
        else:
            self.current_time_label.setText(
                self._size_text(received))

    def _on_playback_finished(self):
        if self._closing or not self._started:
            return
        self._started = False
        self._paused = False
        self._clock_timer.stop()
        self._clock_started = None
        if self._duration_secs > 0:
            self._position = self._duration_secs
            self.seek_slider.setValue(int(self._duration_secs))
            self.current_time_label.setText(
                self._format_clock(self._duration_secs))
            self.seek_slider.setEnabled(False)
        self.back_button.setEnabled(False)
        self.forward_button.setEnabled(False)
        self._update_play_button()
        self._set_status(tr("End of record"))

    def _on_video_status(self, text):
        self.video_status.setText(str(text or ""))
        lowered = str(text or "").lower()
        if not self._started:
            return
        fatal = lowered.startswith(
            ("error:", "video error:", "playback failed:",
             "no video decoder"))
        if not fatal:
            return
        self._clock_timer.stop()
        if self._seek_pending:
            self._seek_pending = False
            self._set_status(tr("Seek is not supported by this device."))
            QTimer.singleShot(0, self._restart_from_start)
            return
        self._started = False
        self._paused = False
        self.back_button.setEnabled(False)
        self.forward_button.setEnabled(False)
        self.seek_slider.setEnabled(False)
        self._update_play_button()

    def _restart_from_start(self):
        if (self._closing or not self._started
                or not isinstance(self._current_record, dict)):
            return
        record = dict(self._current_record)
        speed = self._speed
        self._play_record(record)
        if abs(speed - 1.0) >= 0.001:
            self._set_speed(speed)

    def _on_video_lost(self, text):
        if self._closing:
            return
        self._clock_timer.stop()
        self._clock_started = None
        self._set_status(tr("Playback connection lost: ") + str(text))
        self._started = False
        self._paused = False
        self.back_button.setEnabled(False)
        self.forward_button.setEnabled(False)
        self.seek_slider.setEnabled(False)
        self._update_play_button()

    def closeEvent(self, event):
        self._closing = True
        self._clock_timer.stop()
        download = self._download_thread
        self._download_thread = None
        if download is not None:
            download.cancel()
            if download.isRunning():
                download.wait(5000)
        progress = self._download_progress
        self._download_progress = None
        if progress is not None:
            progress.close()
            progress.deleteLater()
        thread = self._search_thread
        self._search_thread = None
        if thread is not None:
            thread.cancel()
            if thread.isRunning():
                thread.wait(4000)
        self.video.stop(wait=True)
        super().closeEvent(event)


class CapabilitiesDialog(QDialog):
    def __init__(self, capabilities, device="", parent=None):
        super().__init__(parent)
        if isinstance(capabilities, list) and capabilities:
            capabilities = capabilities[0]
        self._capabilities = (
            capabilities if isinstance(capabilities, dict) else {})
        title = tr("Device capabilities")
        if device:
            title += " — %s" % device
        self.setWindowTitle(title)
        self.resize(1100, 780)
        self._groups = []
        self._rows = []
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText(tr("Filter fields..."))
        self.search_edit.textChanged.connect(self._filter)
        header = QHBoxLayout()
        header.addWidget(QLabel("SystemFunction:"))
        header.addWidget(self.search_edit, 1)

        container = QWidget()
        self._build(container)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(container)
        scroll.verticalScrollBar().setStyleSheet(THIN_SCROLLBAR_STYLE)

        copy_button = QPushButton("Copy JSON")
        copy_button.clicked.connect(self._copy)
        close_button = QPushButton("Close")
        close_button.clicked.connect(self.accept)
        buttons = QHBoxLayout()
        buttons.addStretch(1)
        buttons.addWidget(copy_button)
        buttons.addWidget(close_button)

        layout = QVBoxLayout(self)
        layout.addLayout(header)
        layout.addWidget(scroll, 1)
        layout.addLayout(buttons)

    @staticmethod
    def _flatten(prefix, value):
        if isinstance(value, dict):
            for key, child in value.items():
                name = "%s.%s" % (prefix, key) if prefix else str(key)
                yield from CapabilitiesDialog._flatten(name, child)
        else:
            yield prefix, value

    @staticmethod
    def _value_text(value):
        if isinstance(value, bool):
            return "Yes" if value else "No"
        if value is None:
            return "—"
        if isinstance(value, (dict, list)):
            return json.dumps(value, ensure_ascii=False, default=str)
        return str(value)

    def _build(self, container):
        sections = []
        for section, values in self._capabilities.items():
            if isinstance(values, dict):
                fields = list(self._flatten("", values))
            else:
                fields = [("", values)]
            if fields:
                sections.append((str(section), fields))
        outer = QHBoxLayout(container)
        outer.setContentsMargins(4, 4, 4, 4)
        outer.setSpacing(8)
        columns = (QVBoxLayout(), QVBoxLayout())
        for column in columns:
            column.setSpacing(8)
            outer.addLayout(column, 1)
        if not sections:
            columns[0].addWidget(
                QLabel("No SystemFunction capabilities returned."))
            columns[0].addStretch(1)
            columns[1].addStretch(1)
            return
        heights = [0, 0]
        for section, fields in sections:
            group = QGroupBox(section)
            group.setStyleSheet(GROUP_BOX_STYLE)
            form = QFormLayout(group)
            form.setFieldGrowthPolicy(
                QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
            form.setHorizontalSpacing(8)
            form.setVerticalSpacing(2)
            for field, value in fields:
                field_label = QLabel((field or section) + ":")
                value_text = self._value_text(value)
                value_label = QLabel(value_text)
                value_label.setTextInteractionFlags(
                    Qt.TextInteractionFlag.TextSelectableByMouse)
                if isinstance(value, bool):
                    value_label.setStyleSheet(
                        "color: #2E7D32; font-weight: bold;" if value
                        else "color: #9E9E9E;")
                elif isinstance(value, (dict, list)):
                    value_label.setWordWrap(True)
                form.addRow(field_label, value_label)
                self._rows.append(
                    (section, group, field_label, value_label, value_text))
            self._groups.append((section, group))
            column = 0 if heights[0] <= heights[1] else 1
            columns[column].addWidget(group)
            heights[column] += len(fields) + 2
        for column in columns:
            column.addStretch(1)

    def _filter(self, text):
        query = str(text or "").strip().casefold()
        visible = set()
        for section, _group, field_label, value_label, value_text in self._rows:
            match = (not query or query in section.casefold()
                     or query in field_label.text().casefold()
                     or query in value_text.casefold())
            field_label.setVisible(match)
            value_label.setVisible(match)
            if match:
                visible.add(section)
        for section, group in self._groups:
            group.setVisible(section in visible)

    def _copy(self):
        QApplication.clipboard().setText(json.dumps(
            self._capabilities, indent=2, ensure_ascii=False, default=str))


class QueryConsoleDialog(QDialog):
    def __init__(self, bus, parent=None):
        super().__init__(parent)
        self._bus = bus
        self.setWindowTitle("Query console")
        self.resize(920, 620)

        self.fold_spin = QSpinBox()
        self.fold_spin.setRange(1, 32)
        self.fold_spin.setValue(3)
        self.fold_spin.setSuffix(" levels")
        self.fold_spin.valueChanged.connect(self._apply_fold)
        clear_button = QPushButton("Clear")
        clear_button.clicked.connect(self._clear)

        bar = QHBoxLayout()
        bar.addWidget(QLabel("Fold deeper than:"))
        bar.addWidget(self.fold_spin)
        bar.addStretch(1)
        bar.addWidget(clear_button)

        self.tree = QTreeWidget()
        self.tree.setColumnCount(2)
        self.tree.setHeaderLabels(("Field", "Value"))
        self.tree.header().setStretchLastSection(True)
        self.tree.setColumnWidth(0, 320)
        self.tree.setAlternatingRowColors(True)

        layout = QVBoxLayout(self)
        layout.addLayout(bar)
        layout.addWidget(self.tree, 1)

        for header, payload in bus.history:
            self._append(header, payload)
        bus.record.connect(self._append)

    def _clear(self):
        self.tree.clear()

    def _append(self, header, payload):
        root = QTreeWidgetItem([header, ""])
        self._fill(root, payload, 1)
        self.tree.addTopLevelItem(root)
        self._fold_item(root, 0)
        while self.tree.topLevelItemCount() > 500:
            self.tree.takeTopLevelItem(0)
        self.tree.scrollToItem(root)

    def _fill(self, parent, value, depth):
        if isinstance(value, dict):
            for key, child in value.items():
                self._add_node(parent, key, child, depth)
        elif isinstance(value, list):
            for index, child in enumerate(value):
                self._add_node(parent, index, child, depth)
        else:
            parent.setText(1, self._scalar(value))

    def _add_node(self, parent, key, value, depth):
        item = QTreeWidgetItem([self._text(key), ""])
        parent.addChild(item)
        if isinstance(value, dict):
            item.setText(1, "{ %d }" % len(value))
            self._fill(item, value, depth + 1)
        elif isinstance(value, list):
            item.setText(1, "[ %d ]" % len(value))
            self._fill(item, value, depth + 1)
        else:
            item.setText(1, self._scalar(value))

    @staticmethod
    def _text(value):
        return "" if value is None else str(value)

    @staticmethod
    def _scalar(value):
        if value is None:
            return "null"
        if value is True:
            return "true"
        if value is False:
            return "false"
        return str(value)

    def _fold_item(self, item, depth):
        item.setExpanded(depth <= self.fold_spin.value())
        for index in range(item.childCount()):
            self._fold_item(item.child(index), depth + 1)

    def _apply_fold(self):
        for index in range(self.tree.topLevelItemCount()):
            self._fold_item(self.tree.topLevelItem(index), 0)


DB_FIELDS = ("area", "name", "host", "port", "username",
             "password", "description", "hidden")
DB_FIELD_LABELS = {
    "area": "Area",
    "name": "Name",
    "host": "Host",
    "port": "Port",
    "username": "Username",
    "password": "Password",
    "description": "Description",
    "hidden": "Hidden",
}
DB_SYNONYMS = {
    "area": ("area", "group", "location", "zone", "region"),
    "name": ("name", "title", "device", "device_name", "devicename"),
    "host": ("host", "ip", "address", "ip_address", "ipaddress", "hostname"),
    "port": ("port", "tcp_port", "tcpport", "netport"),
    "username": ("username", "user", "login", "user_name"),
    "password": ("password", "pass", "pwd"),
    "description": ("description", "desc", "comment", "notes", "note"),
    "hidden": ("hidden", "hide", "is_hidden", "disabled"),
}
DB_CONFIG_KEY = "database/config"
DB_PANEL_VISIBLE_KEY = "database/panel_visible"
DB_PANEL_WIDTH_KEY = "database/panel_width"
CMS_KEY = b"\x01\x09\x07\x09\x01\x01\x01\x02"
CMS_PATTERN = re.compile(r"^(?=.*[A-Z])(?=.*[0-9])[A-Z0-9]+$")


def default_database_config():
    return {
        "type": "sqlite",
        "sqlite": "",
        "host": "127.0.0.1",
        "port": 3306,
        "user": "root",
        "database": "",
        "table": "",
        "mapping": {},
        "cms": False,
    }


def cms_decrypt_password(value):
    text = db_text(value).strip()
    if not text or _Blowfish is None or not CMS_PATTERN.match(text):
        return text
    try:
        cipher = _Blowfish.new(CMS_KEY, _Blowfish.MODE_ECB)
        padded = cipher.decrypt(bytearray.fromhex(text))
        return padded.rstrip(b"\0").decode()
    except Exception:
        return text


def db_quote_identifier(kind, value):
    value = str(value)
    if kind == "mysql":
        return "`%s`" % value.replace("`", "``")
    return '"%s"' % value.replace('"', '""')


def db_connect(config, password=""):
    kind = str(config.get("type") or "sqlite").lower()
    if kind == "sqlite":
        path = str(config.get("sqlite") or "").strip()
        if not path:
            raise ValueError("Select a SQLite database file.")
        if not os.path.isfile(path):
            raise ValueError("SQLite database file not found.")
        connection = sqlite3.connect(path, timeout=5)
        connection.row_factory = sqlite3.Row
        return connection
    if kind == "mysql":
        if pymysql is None:
            raise RuntimeError("MySQL support requires PyMySQL.")
        return pymysql.connect(
            host=str(config.get("host") or "127.0.0.1").strip(),
            port=int(config.get("port") or 3306),
            user=str(config.get("user") or "").strip(),
            password=password or "",
            database=str(config.get("database") or "").strip(),
            connect_timeout=5,
            read_timeout=15,
            write_timeout=15,
            charset="utf8mb4",
        )
    raise ValueError("Unsupported database type.")


def db_tables(connection, kind):
    cursor = connection.cursor()
    try:
        if kind == "sqlite":
            cursor.execute(
                "SELECT name FROM sqlite_master "
                "WHERE type = 'table' AND name NOT LIKE 'sqlite_%' "
                "ORDER BY name")
        else:
            cursor.execute("SHOW TABLES")
        return [str(row[0]) for row in cursor.fetchall()]
    finally:
        cursor.close()


def db_columns(connection, kind, table):
    cursor = connection.cursor()
    try:
        if kind == "sqlite":
            cursor.execute(
                "PRAGMA table_info(%s)" % db_quote_identifier(kind, table))
            return [str(row[1]) for row in cursor.fetchall()]
        cursor.execute(
            "SHOW COLUMNS FROM %s" % db_quote_identifier(kind, table))
        return [str(row[0]) for row in cursor.fetchall()]
    finally:
        cursor.close()


def db_text(value):
    if value is None:
        return ""
    if isinstance(value, bytes):
        return value.decode("utf-8", "replace")
    return str(value)


def db_truthy(value):
    if value is None:
        return False
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return value != 0
    text = db_text(value).strip().lower()
    return text in ("1", "true", "yes", "y", "on", "hidden", "hide")


def db_port(value):
    try:
        port = int(float(db_text(value).strip()))
    except (TypeError, ValueError):
        return 34567
    if 1 <= port <= 65535:
        return port
    return 34567


def db_load_devices(connection, config):
    mapping = config.get("mapping") or {}
    if not isinstance(mapping, dict):
        mapping = {}
    table = str(config.get("table") or "").strip()
    host_column = str(mapping.get("host") or "").strip()
    if not table:
        raise ValueError("Select a table.")
    if not host_column:
        raise ValueError("Map the host field.")
    columns = []
    for key in DB_FIELDS:
        column = str(mapping.get(key) or "").strip()
        if column and column not in columns:
            columns.append(column)
    if not columns:
        raise ValueError("Map at least the host field.")
    kind = str(config.get("type") or "sqlite").lower()
    query = "SELECT %s FROM %s" % (
        ", ".join(db_quote_identifier(kind, column) for column in columns),
        db_quote_identifier(kind, table))
    cursor = connection.cursor()
    try:
        cursor.execute(query)
        rows = cursor.fetchall()
    finally:
        cursor.close()
    devices = []
    hidden_count = 0
    for row in rows:
        values = {column: row[index] for index, column in enumerate(columns)}
        hidden_column = str(mapping.get("hidden") or "").strip()
        if hidden_column and db_truthy(values.get(hidden_column)):
            hidden_count += 1
            continue
        host = db_text(values.get(host_column)).strip()
        if not host:
            continue
        name_column = str(mapping.get("name") or "").strip()
        area_column = str(mapping.get("area") or "").strip()
        port_column = str(mapping.get("port") or "").strip()
        user_column = str(mapping.get("username") or "").strip()
        password_column = str(mapping.get("password") or "").strip()
        description_column = str(mapping.get("description") or "").strip()
        name = db_text(values.get(name_column)).strip() if name_column else ""
        area = db_text(values.get(area_column)).strip() if area_column else ""
        description = (db_text(values.get(description_column)).strip()
                       if description_column else "")
        username = (db_text(values.get(user_column)).strip()
                    if user_column else "admin")
        password = (db_text(values.get(password_column))
                    if password_column else "")
        if password and bool(config.get("cms")):
            password = cms_decrypt_password(password)
        port = db_port(values.get(port_column)) if port_column else 34567
        if device_host_kind(host) == "sn":
            cloud_id = host
            address = ""
        else:
            cloud_id = ""
            address = host
        device = manual_device(
            address, port, username or "admin", password,
            cloud_id=cloud_id, rps=bool(cloud_id))
        device["host_raw"] = host
        device["name"] = name or host
        device["area"] = area
        device["description"] = description
        device["db_table"] = table
        devices.append(device)
    return devices, hidden_count


class DeviceLogsDialog(QDialog):
    """Device log viewer with a selectable start/end date range."""

    refresh_requested = Signal(str, str)

    def __init__(self, device_name="", parent=None):
        super().__init__(parent)
        title = tr("Device logs")
        if device_name:
            title = "%s — %s" % (title, device_name)
        self.setWindowTitle(title)
        self.resize(900, 600)

        self.start_date = QDateEdit()
        self.start_date.setCalendarPopup(True)
        self.start_date.setDisplayFormat("yyyy-MM-dd")
        self.start_date.setDate(QDate.currentDate().addDays(-3))
        self.end_date = QDateEdit()
        self.end_date.setCalendarPopup(True)
        self.end_date.setDisplayFormat("yyyy-MM-dd")
        self.end_date.setDate(QDate.currentDate())

        self.refresh_button = QPushButton(tr("Refresh"))
        self.refresh_button.clicked.connect(self.refresh)
        self.status_label = QLabel("")
        self.status_label.setWordWrap(True)
        self.status_label.setProperty("i18nDynamic", True)

        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(
            [tr("Time"), tr("User"), tr("Event"), tr("Text")])
        self.table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(
            QTableWidget.SelectionMode.SingleSelection)
        self.table.setAlternatingRowColors(True)
        self.table.setWordWrap(False)
        self.table.verticalHeader().setVisible(False)
        header = self.table.horizontalHeader()
        header.setHighlightSections(False)
        header.setSectionResizeMode(
            0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(
            1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(
            2, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(
            3, QHeaderView.ResizeMode.Stretch)

        date_row = QHBoxLayout()
        date_row.addWidget(QLabel(tr("From:")))
        date_row.addWidget(self.start_date)
        date_row.addSpacing(8)
        date_row.addWidget(QLabel(tr("To:")))
        date_row.addWidget(self.end_date)
        date_row.addSpacing(8)
        date_row.addWidget(self.refresh_button)
        date_row.addStretch(1)

        layout = QVBoxLayout(self)
        layout.addLayout(date_row)
        layout.addWidget(self.table, 1)
        layout.addWidget(self.status_label)

    def refresh(self):
        start = self.start_date.date()
        end = self.end_date.date()
        if start > end:
            self.status_label.setText(
                tr("Start date is after end date."))
            return
        self.refresh_button.setEnabled(False)
        self.status_label.setText(tr("Loading..."))
        self.refresh_requested.emit(
            start.toString("yyyy-MM-dd") + " 00:00:00",
            end.toString("yyyy-MM-dd") + " 23:59:59")

    def set_logs(self, logs):
        self.table.clearContents()
        self.table.setRowCount(0)
        rows = []
        for log in logs:
            if not isinstance(log, dict):
                continue
            rows.append((
                str(log.get("Time") or ""),
                str(log.get("User") or ""),
                str(log.get("Type") or ""),
                str(log.get("Data") or ""),
            ))
        self.table.setRowCount(len(rows))
        for row, values in enumerate(rows):
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                item.setToolTip(value)
                self.table.setItem(row, column, item)
        self.status_label.setText(
            "%d %s" % (len(rows), tr("entries")))
        self.refresh_button.setEnabled(True)

    def set_error(self, text):
        self.status_label.setText(str(text))
        self.refresh_button.setEnabled(True)


class DatabaseDialog(QDialog):
    def __init__(self, config=None, password="", parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Database connection"))
        self.resize(680, 520)
        self._saved_config = dict(config or {})
        self._saved_mapping = dict(self._saved_config.get("mapping") or {})
        self._saved_table = str(self._saved_config.get("table") or "")
        self._result = None
        self._password = password or ""
        self._tables = []
        self._columns = []

        self.type_combo = QComboBox()
        self.type_combo.addItem("SQLite", "sqlite")
        self.type_combo.addItem("MySQL", "mysql")
        self.type_combo.currentIndexChanged.connect(self._type_changed)

        self.sqlite_container = QWidget()
        sqlite_grid = QGridLayout(self.sqlite_container)
        sqlite_grid.setContentsMargins(0, 0, 0, 0)
        self.sqlite_edit = QLineEdit()
        self.sqlite_browse = QPushButton(tr("Browse..."))
        self.sqlite_browse.clicked.connect(self._browse_sqlite)
        sqlite_grid.addWidget(QLabel(tr("SQLite file:")), 0, 0)
        sqlite_grid.addWidget(self.sqlite_edit, 0, 1)
        sqlite_grid.addWidget(self.sqlite_browse, 0, 2)

        self.mysql_container = QWidget()
        mysql_grid = QGridLayout(self.mysql_container)
        mysql_grid.setContentsMargins(0, 0, 0, 0)
        self.host_edit = QLineEdit("127.0.0.1")
        self.port_spin = QSpinBox()
        self.port_spin.setRange(1, 65535)
        self.port_spin.setValue(3306)
        self.user_edit = QLineEdit("root")
        self.password_edit = QLineEdit()
        self.password_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.password_edit.setText(self._password)
        self.database_edit = QLineEdit()
        mysql_grid.addWidget(QLabel(tr("Host:")), 0, 0)
        mysql_grid.addWidget(self.host_edit, 0, 1)
        mysql_grid.addWidget(QLabel(tr("Port:")), 0, 2)
        mysql_grid.addWidget(self.port_spin, 0, 3)
        mysql_grid.addWidget(QLabel(tr("User:")), 1, 0)
        mysql_grid.addWidget(self.user_edit, 1, 1)
        mysql_grid.addWidget(QLabel(tr("Password:")), 1, 2)
        mysql_grid.addWidget(self.password_edit, 1, 3)
        mysql_grid.addWidget(QLabel(tr("Database:")), 2, 0)
        mysql_grid.addWidget(self.database_edit, 2, 1, 1, 3)

        self.connect_button = QPushButton(tr("Connect"))
        self.connect_button.clicked.connect(self._connect)
        self.status_label = QLabel(tr("Select a database and press Connect."))
        self.status_label.setWordWrap(True)
        connect_row = QHBoxLayout()
        connect_row.addWidget(self.connect_button)
        connect_row.addWidget(self.status_label, 1)

        self.table_combo = QComboBox()
        self.table_combo.setEnabled(False)
        self.table_combo.currentIndexChanged.connect(self._table_changed)
        table_row = QHBoxLayout()
        table_row.addWidget(QLabel(tr("Table:")))
        table_row.addWidget(self.table_combo, 1)

        mapping_group = QGroupBox(tr("Field mapping"))
        mapping_grid = QGridLayout(mapping_group)
        mapping_grid.setHorizontalSpacing(8)
        mapping_grid.setVerticalSpacing(4)
        self.cms_check = QCheckBox("CMS")
        self.cms_check.setToolTip(
            tr("Decrypt CMS-encrypted password values"))
        self.mapping_combos = {}
        for index, key in enumerate(DB_FIELDS):
            row = index // 2
            column = (index % 2) * 2
            combo = QComboBox()
            combo.addItem(tr("(none)"), "")
            combo.setMinimumWidth(150)
            self.mapping_combos[key] = combo
            mapping_grid.addWidget(
                QLabel(tr(DB_FIELD_LABELS[key] + ":")), row, column)
            if key == "password":
                password_box = QWidget()
                password_row = QHBoxLayout(password_box)
                password_row.setContentsMargins(0, 0, 0, 0)
                password_row.setSpacing(6)
                password_row.addWidget(combo, 1)
                password_row.addWidget(self.cms_check)
                mapping_grid.addWidget(password_box, row, column + 1)
            else:
                mapping_grid.addWidget(combo, row, column + 1)
        mapping_grid.setColumnStretch(1, 1)
        mapping_grid.setColumnStretch(3, 1)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok
            | QDialogButtonBox.StandardButton.Cancel)
        self._ok_button = buttons.button(
            QDialogButtonBox.StandardButton.Ok)
        self._ok_button.setEnabled(False)
        buttons.accepted.connect(self._accept)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        type_row = QHBoxLayout()
        type_row.addWidget(QLabel(tr("Type:")))
        type_row.addWidget(self.type_combo, 1)
        type_row.addStretch(1)
        layout.addLayout(type_row)
        layout.addWidget(self.sqlite_container)
        layout.addWidget(self.mysql_container)
        layout.addLayout(connect_row)
        layout.addLayout(table_row)
        layout.addWidget(mapping_group)
        layout.addStretch(1)
        layout.addWidget(buttons)

        self._type_changed()
        self._apply_saved()
        if self._saved_config and (
                str(self._saved_config.get("type") or "sqlite") == "sqlite"
                or self._password):
            QTimer.singleShot(0, self._connect)

    def _browse_sqlite(self):
        start = self.sqlite_edit.text().strip() or os.path.expanduser("~")
        path, _ = QFileDialog.getOpenFileName(
            self, tr("Select SQLite database"), start,
            "SQLite database (*.db *.sqlite *.sqlite3);;All files (*)")
        if path:
            self.sqlite_edit.setText(path)

    def _apply_saved(self):
        config = self._saved_config
        if not config:
            return
        index = self.type_combo.findData(str(config.get("type") or "sqlite"))
        if index >= 0:
            self.type_combo.blockSignals(True)
            self.type_combo.setCurrentIndex(index)
            self.type_combo.blockSignals(False)
        self.sqlite_edit.setText(str(config.get("sqlite") or ""))
        self.host_edit.setText(str(config.get("host") or "127.0.0.1"))
        self.port_spin.setValue(int(config.get("port") or 3306))
        self.user_edit.setText(str(config.get("user") or "root"))
        self.database_edit.setText(str(config.get("database") or ""))
        self.cms_check.setChecked(bool(config.get("cms")))
        self._type_changed()

    def _type_changed(self, *_):
        kind = str(self.type_combo.currentData() or "sqlite")
        self.sqlite_container.setVisible(kind == "sqlite")
        self.mysql_container.setVisible(kind == "mysql")
        self.table_combo.blockSignals(True)
        self.table_combo.clear()
        self.table_combo.blockSignals(False)
        self.table_combo.setEnabled(False)
        self._columns = []
        self._fill_mapping([])
        self._status(tr("Select a database and press Connect."))

    def _status(self, text):
        self.status_label.setText(text)

    def _config(self):
        kind = str(self.type_combo.currentData() or "sqlite")
        mapping = {}
        for key, combo in self.mapping_combos.items():
            mapping[key] = str(combo.currentData() or "")
        return {
            "type": kind,
            "sqlite": self.sqlite_edit.text().strip(),
            "host": self.host_edit.text().strip(),
            "port": int(self.port_spin.value()),
            "user": self.user_edit.text().strip(),
            "database": self.database_edit.text().strip(),
            "table": self.table_combo.currentText().strip(),
            "mapping": mapping,
            "cms": bool(self.cms_check.isChecked()),
        }

    def _connection_config(self):
        config = self._config()
        config["table"] = ""
        config["mapping"] = {}
        return config

    def _connect(self):
        config = self._connection_config()
        kind = config["type"]
        if kind == "sqlite":
            if not config["sqlite"] or not os.path.isfile(config["sqlite"]):
                self._status(tr("Select an existing SQLite database file."))
                return
        elif not config["host"] or not config["user"] or not config["database"]:
            self._status(tr("Enter the MySQL host, user and database."))
            return
        password = self.password_edit.text() if kind == "mysql" else ""
        try:
            connection = db_connect(config, password)
            try:
                tables = db_tables(connection, kind)
            finally:
                connection.close()
        except Exception as error:
            self._status(tr("Connection failed: ") + str(error))
            return
        self._tables = tables
        self.table_combo.blockSignals(True)
        self.table_combo.clear()
        for table in tables:
            self.table_combo.addItem(table, table)
        self.table_combo.setEnabled(bool(tables))
        self._columns = []
        self._fill_mapping([])
        if tables:
            preferred = self._saved_table if self._saved_table in tables else tables[0]
            self.table_combo.setCurrentIndex(tables.index(preferred))
        self.table_combo.blockSignals(False)
        if not tables:
            self._status(tr("No tables found."))
            self._ok_button.setEnabled(False)
            return
        self._load_columns()
        if self._columns:
            self._status(tr("Connected."))

    def _table_changed(self, *_):
        self._load_columns()

    def _load_columns(self):
        table = self.table_combo.currentText().strip()
        if not table:
            self._columns = []
            self._fill_mapping([])
            self._ok_button.setEnabled(False)
            return
        config = self._connection_config()
        config["table"] = table
        try:
            connection = db_connect(
                config,
                self.password_edit.text()
                if config["type"] == "mysql" else "")
            try:
                columns = db_columns(connection, config["type"], table)
            finally:
                connection.close()
        except Exception as error:
            self._columns = []
            self._fill_mapping([])
            self._ok_button.setEnabled(False)
            self._status(tr("Connection failed: ") + str(error))
            return
        self._columns = columns
        saved = self._saved_mapping if table == self._saved_table else {}
        self._fill_mapping(columns, saved)
        self._ok_button.setEnabled(bool(columns))

    @staticmethod
    def _auto_column(key, columns):
        lowered = {column.lower(): column for column in columns}
        for synonym in DB_SYNONYMS.get(key, ()):
            if synonym in lowered:
                return lowered[synonym]
        for synonym in DB_SYNONYMS.get(key, ()):
            for column in columns:
                if synonym in column.lower():
                    return column
        return ""

    def _fill_mapping(self, columns, saved=None):
        saved = saved or {}
        for key, combo in self.mapping_combos.items():
            combo.blockSignals(True)
            combo.clear()
            combo.addItem(tr("(none)"), "")
            for column in columns:
                combo.addItem(column, column)
            target = str(saved.get(key) or "") if saved else ""
            if target not in columns:
                target = self._auto_column(key, columns)
            index = combo.findData(target)
            combo.setCurrentIndex(max(0, index))
            combo.blockSignals(False)

    def _accept(self):
        config = self._config()
        if not self._columns or not config["table"]:
            self._status(tr("Select a table first."))
            return
        if not config["mapping"].get("host"):
            self._status(tr("Map the host field."))
            return
        self._result = config
        self._password = (
            self.password_edit.text()
            if config["type"] == "mysql" else "")
        super().accept()

    def config(self):
        return self._result or self._saved_config

    def password(self):
        return self._password


class DatabasePanel(QWidget):
    device_activated = Signal(dict)
    channel_activated = Signal(dict, int, str)
    disconnect_requested = Signal(dict)
    message = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumWidth(270)
        self.password = ""
        self.config = self._read_config()
        self._devices = []
        self._hidden_count = 0
        self._loaded = False
        self._channel_counts = {}
        self._channel_titles = {}
        self._titles_ready = set()
        self._device_items = {}
        self._title_threads = []
        self._loading = set()
        self._connected_identity = None

        self.title_label = QLabel(tr("Devices"))
        title_font = self.title_label.font()
        title_font.setBold(True)
        self.title_label.setFont(title_font)

        self.configure_button = QToolButton()
        self.configure_button.setToolButtonStyle(
            Qt.ToolButtonStyle.ToolButtonIconOnly)
        self.configure_button.setIcon(self._gear_icon())
        self.configure_button.setIconSize(QSize(16, 16))
        self.configure_button.setFixedSize(24, 24)
        self.configure_button.setAutoRaise(True)
        self.configure_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.configure_button.setToolTip(tr("Database connection"))
        self.configure_button.clicked.connect(self.configure)

        self.refresh_button = QToolButton()
        self.refresh_button.setToolButtonStyle(
            Qt.ToolButtonStyle.ToolButtonIconOnly)
        self.refresh_button.setIcon(
            self.style().standardIcon(QStyle.StandardPixmap.SP_BrowserReload))
        self.refresh_button.setIconSize(QSize(16, 16))
        self.refresh_button.setFixedSize(24, 24)
        self.refresh_button.setAutoRaise(True)
        self.refresh_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.refresh_button.setToolTip(tr("Reload database contents"))
        self.refresh_button.clicked.connect(self.refresh)

        header = QHBoxLayout()
        header.setContentsMargins(0, 0, 0, 0)
        header.addWidget(self.title_label)
        header.addStretch(1)
        header.addWidget(self.refresh_button)
        header.addWidget(self.configure_button)

        self.filter_edit = QLineEdit()
        self.filter_edit.setClearButtonEnabled(True)
        self.filter_edit.setPlaceholderText(tr("Filter devices..."))
        self.filter_edit.textChanged.connect(self._apply_filter)

        self.tree = QTreeWidget()
        self.tree.setColumnCount(1)
        self.tree.setHeaderHidden(True)
        self.tree.setAlternatingRowColors(True)
        self.tree.setUniformRowHeights(True)
        self.tree.header().setStretchLastSection(True)
        self.tree.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.tree.setToolTip(tr("Double-click a device to connect and load channels."))
        self.tree.itemDoubleClicked.connect(self._activate)
        self.tree.setContextMenuPolicy(
            Qt.ContextMenuPolicy.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(self._context_menu)

        self.status_label = QLabel()
        self.status_label.setWordWrap(True)
        self.status_label.setProperty("i18nDynamic", True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.addLayout(header)
        layout.addWidget(self.filter_edit)
        layout.addWidget(self.tree, 1)
        layout.addWidget(self.status_label)

        self._update_initial_status()

    @staticmethod
    def _gear_icon():
        size = 16
        pixmap = QPixmap(size, size)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setPen(QPen(QColor("#5A5A5A"), 1.5))
        center = size / 2.0
        for index in range(8):
            angle = index * math.pi / 4.0
            inner = 3.7
            outer = 6.4
            painter.drawLine(
                int(round(center + math.cos(angle) * inner)),
                int(round(center + math.sin(angle) * inner)),
                int(round(center + math.cos(angle) * outer)),
                int(round(center + math.sin(angle) * outer)))
        painter.drawEllipse(QRectF(3.3, 3.3, 9.4, 9.4))
        painter.drawEllipse(QRectF(6.4, 6.4, 3.2, 3.2))
        painter.end()
        return QIcon(pixmap)

    def _read_config(self):
        raw = QSettings("xmdm3", "xmdms").value(DB_CONFIG_KEY, "")
        config = default_database_config()
        if isinstance(raw, str) and raw.strip():
            try:
                data = json.loads(raw)
            except (TypeError, ValueError):
                data = {}
            if isinstance(data, dict):
                config.update(data)
        self.password = str(config.pop("password", "") or "")
        return config

    def _save_config(self):
        settings = QSettings("xmdm3", "xmdms")
        saved = dict(self.config)
        saved["password"] = self.password
        settings.setValue(DB_CONFIG_KEY, json.dumps(saved))
        settings.sync()

    def _configured(self):
        kind = str(self.config.get("type") or "sqlite")
        if kind == "sqlite":
            return bool(str(self.config.get("sqlite") or "").strip())
        return bool(str(self.config.get("host") or "").strip()
                    and str(self.config.get("database") or "").strip())

    def _update_initial_status(self):
        if self._configured():
            self.status_label.setText(tr("Database configured."))
        else:
            self.status_label.setText(tr("No database configured."))

    def retranslate(self):
        self.title_label.setText(tr("Devices"))
        self.configure_button.setToolTip(tr("Database connection"))
        self.refresh_button.setToolTip(tr("Reload database contents"))
        self.filter_edit.setPlaceholderText(tr("Filter devices..."))
        for identity, item in self._device_items.items():
            titles = self._channel_titles.get(identity) or []
            for index in range(item.childCount()):
                child = item.child(index)
                data = child.data(0, Qt.ItemDataRole.UserRole)
                if isinstance(data, dict) and data.get("kind") == "channel":
                    child.setText(
                        0, self._channel_label(
                            index + 1,
                            titles[index] if index < len(titles) else ""))
        if self._loaded:
            self._update_status()
        else:
            self._update_initial_status()

    def configure(self):
        dialog = DatabaseDialog(self.config, self.password, self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        self.config = dialog.config()
        self.password = dialog.password()
        self._save_config()
        self.refresh()

    def ensure_loaded(self):
        if self._loaded or not self._configured():
            return
        if (str(self.config.get("type") or "sqlite") == "sqlite"
                or self.password):
            self.refresh()
        else:
            self.status_label.setText(
                tr("Open Configure and enter the database password."))

    def refresh(self):
        if not self._configured():
            self.configure()
            return
        self.stop()
        self._channel_counts.clear()
        self._channel_titles.clear()
        self._titles_ready.clear()
        self._loading.clear()
        self.status_label.setText(tr("Loading..."))
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            connection = db_connect(self.config, self.password)
            try:
                devices, hidden_count = db_load_devices(
                    connection, self.config)
            finally:
                connection.close()
        except Exception as error:
            self._loaded = False
            self._devices = []
            self.tree.clear()
            self.status_label.setText(
                tr("Database error: ") + str(error))
            return
        finally:
            QApplication.restoreOverrideCursor()
        self._devices = devices
        self._hidden_count = hidden_count
        self._loaded = True
        self._populate()
        self.message.emit(tr("Database loaded."))

    @staticmethod
    def _device_label(device):
        return str(device.get("name")
                   or device.get("host_raw")
                   or device.get("ip")
                   or device.get("cloud_id") or "")

    @classmethod
    def _device_search_text(cls, device):
        values = []
        for key in ("area", "name", "host_raw", "ip", "cloud_id",
                    "description"):
            value = str(device.get(key) or "").strip()
            if value:
                values.append(value)
        return " ".join(values).casefold()

    def _apply_filter(self, *_):
        query = self.filter_edit.text().strip().casefold()
        for group_index in range(self.tree.topLevelItemCount()):
            group = self.tree.topLevelItem(group_index)
            visible = False
            for child_index in range(group.childCount()):
                child = group.child(child_index)
                device = child.data(0, Qt.ItemDataRole.UserRole)
                matches = (
                    not query
                    or (isinstance(device, dict)
                        and query in self._device_search_text(device)))
                child.setHidden(not matches)
                visible = visible or matches
            group.setHidden(not visible)
            if query and visible:
                group.setExpanded(True)

    def _populate(self):
        self.tree.clear()
        self._device_items = {}
        ungrouped = tr("Ungrouped")
        grouped = {}
        for device in self._devices:
            area = str(device.get("area") or "").strip() or ungrouped
            grouped.setdefault(area, []).append(device)
        for area in sorted(
                grouped, key=lambda name: (name == ungrouped, name.casefold())):
            group = QTreeWidgetItem([area])
            font = group.font(0)
            font.setBold(True)
            group.setFont(0, font)
            self.tree.addTopLevelItem(group)
            devices = sorted(
                grouped[area],
                key=lambda device: (
                    self._device_label(device).casefold(),
                    str(device.get("host_raw") or device.get("ip")
                        or device.get("cloud_id") or "").casefold()))
            for device in devices:
                item = QTreeWidgetItem([self._device_label(device)])
                item.setData(0, Qt.ItemDataRole.UserRole, device)
                item.setToolTip(0, self._device_tooltip(device))
                group.addChild(item)
                self._device_items[DeviceTableModel.identity(device)] = item
            group.setExpanded(True)
        self._apply_filter()
        self._update_status()

    @staticmethod
    def _device_tooltip(device):
        lines = []
        area = str(device.get("area") or "").strip()
        host = str(device.get("host_raw") or device.get("ip")
                   or device.get("cloud_id") or "").strip()
        if area:
            lines.append("%s: %s" % (tr("Area"), area))
        lines.append("%s: %s" % (tr("Host"), host))
        if device.get("cloud_id"):
            lines.append(tr("Cloud/RPS"))
        lines.append("%s: %s" % (
            tr("Port"), device.get("tcp_port") or 34567))
        username = str(device.get("username") or "").strip()
        if username:
            lines.append("%s: %s" % (tr("Username"), username))
        password = str(device.get("password") or "")
        if password:
            lines.append("%s: %s" % (
                tr("Password"),
                password if passwords_visible() else "********"))
        description = str(device.get("description") or "").strip()
        if description:
            lines.append("%s: %s" % (tr("Description"), description))
        table = str(device.get("db_table") or "").strip()
        if table:
            lines.append("%s: %s" % (tr("Table"), table))
        return "\n".join(lines)

    @staticmethod
    def _channel_label(channel, title=""):
        title = str(title or "").strip()
        return "%d - %s" % (channel, title) if title else str(channel)

    def _expand_channels(self, item, device):
        identity = DeviceTableModel.identity(device)
        count = int(self._channel_counts.get(identity, 16))
        count = max(1, min(256, count))
        titles = self._channel_titles.get(identity) or []
        children_ok = item.childCount() == count
        if children_ok:
            for index in range(item.childCount()):
                data = item.child(index).data(
                    0, Qt.ItemDataRole.UserRole)
                if not isinstance(data, dict) or data.get("kind") != "channel":
                    children_ok = False
                    break
        if not children_ok:
            item.takeChildren()
            for channel in range(1, count + 1):
                title = titles[channel - 1] if channel - 1 < len(titles) else ""
                child = QTreeWidgetItem(
                    [self._channel_label(channel, title)])
                child.setData(0, Qt.ItemDataRole.UserRole, {
                    "kind": "channel",
                    "channel": channel,
                    "device": device,
                })
                child.setToolTip(
                    0, tr("Double-click a channel to start playback."))
                item.addChild(child)
        item.setExpanded(True)

    def set_channel_count(self, identity, count):
        try:
            count = int(count)
        except (TypeError, ValueError):
            return
        if count < 1:
            return
        self._channel_counts[identity] = min(256, count)
        item = self._device_items.get(identity)
        if item is not None and item.childCount():
            first = item.child(0).data(0, Qt.ItemDataRole.UserRole)
            if isinstance(first, dict) and first.get("kind") == "channel":
                device = item.data(0, Qt.ItemDataRole.UserRole)
                if isinstance(device, dict):
                    self._expand_channels(item, device)

    def _update_status(self):
        if self._devices:
            text = "%d %s" % (len(self._devices), tr("device(s)"))
            if self._hidden_count:
                text += " — %d %s" % (self._hidden_count, tr("hidden"))
            self.status_label.setText(text)
        elif self._hidden_count:
            self.status_label.setText(
                "0 %s — %d %s" % (
                    tr("device(s)"), self._hidden_count, tr("hidden")))
        else:
            self.status_label.setText(tr("No devices"))

    def _activate(self, item, _column):
        data = item.data(0, Qt.ItemDataRole.UserRole)
        if not isinstance(data, dict):
            return
        if data.get("kind") == "channel":
            device = data.get("device")
            if isinstance(device, dict):
                self.channel_activated.emit(
                    dict(device), int(data.get("channel") or 0), "Main")
            return
        self.device_activated.emit(dict(data))

    @staticmethod
    def _titles_list(value):
        if isinstance(value, dict):
            value = value.get("ChannelTitle") or []
        if not isinstance(value, list):
            return []
        return [str(item or "").strip() for item in value]

    def set_connected(self, identity):
        self._connected_identity = identity

    def collapse_device(self, identity):
        item = self._device_items.get(identity)
        if item is not None:
            item.takeChildren()
            item.setExpanded(False)
        self._channel_counts.pop(identity, None)
        self._channel_titles.pop(identity, None)
        self._titles_ready.discard(identity)
        self._loading.discard(identity)
        if self._connected_identity == identity:
            self._connected_identity = None

    def begin_connect(self, identity):
        self._loading.add(identity)
        item = self._device_items.get(identity)
        self._channel_counts.pop(identity, None)
        self._channel_titles.pop(identity, None)
        self._titles_ready.discard(identity)
        if item is not None:
            item.takeChildren()
            loading = QTreeWidgetItem([tr("Connecting...")])
            loading.setFlags(
                loading.flags() & ~Qt.ItemFlag.ItemIsSelectable)
            item.addChild(loading)
            item.setExpanded(True)
        self.status_label.setText(tr("Connecting..."))

    def channels_failed(self, identity, text):
        if identity not in self._loading:
            return
        self._loading.discard(identity)
        self._channels_failed(identity, text)

    def _channels_failed(self, identity, text):
        item = self._device_items.get(identity)
        if item is not None:
            item.takeChildren()
        self.status_label.setText(tr("Connection failed: ") + str(text))

    def is_loading(self, identity):
        return identity in self._loading

    def set_channels(self, identity, count, titles=()):
        try:
            count = int(count)
        except (TypeError, ValueError):
            return
        if count < 1:
            return
        count = min(256, count)
        self._loading.discard(identity)
        self._channel_counts[identity] = count
        self._channel_titles[identity] = list(titles)[:count]
        if titles and len(titles) >= count:
            self._titles_ready.add(identity)
        else:
            self._titles_ready.discard(identity)
        item = self._device_items.get(identity)
        if item is not None:
            device = item.data(0, Qt.ItemDataRole.UserRole)
            if isinstance(device, dict):
                item.takeChildren()
                self._expand_channels(item, device)
        self._update_status()

    def stop(self):
        for thread in list(self._title_threads):
            thread.cancel()
            thread.wait(2000)
        self._title_threads = []

    def _context_menu(self, point):
        item = self.tree.itemAt(point)
        if item is None:
            return
        data = item.data(0, Qt.ItemDataRole.UserRole)
        if not isinstance(data, dict):
            return
        menu = QMenu(self)
        if data.get("kind") == "channel":
            device = data.get("device")
            channel = int(data.get("channel") or 0)
            if not isinstance(device, dict) or channel < 1:
                return
            main = menu.addAction(tr("Main"))
            main.triggered.connect(
                lambda: self.channel_activated.emit(
                    dict(device), channel, "Main"))
            sub = menu.addAction(tr("Sub"))
            sub.triggered.connect(
                lambda: self.channel_activated.emit(
                    dict(device), channel, "Sub"))
            rename = menu.addAction(tr("Rename"))
            rename.triggered.connect(
                lambda: self._rename_channel(item, device, channel))
            if (self._connected_identity
                    == DeviceTableModel.identity(device)):
                menu.addSeparator()
                disconnect = menu.addAction(tr("Disconnect"))
                disconnect.triggered.connect(
                    lambda: self.disconnect_requested.emit(dict(device)))
        else:
            identity = DeviceTableModel.identity(data)
            connected = self._connected_identity == identity
            connect = menu.addAction(tr("Connect"))
            connect.setEnabled(not connected)
            connect.triggered.connect(
                lambda: self.device_activated.emit(dict(data)))
            disconnect = menu.addAction(tr("Disconnect"))
            disconnect.setEnabled(connected)
            disconnect.triggered.connect(
                lambda: self.disconnect_requested.emit(dict(data)))
            copy_action = menu.addAction(tr("Copy address"))
            copy_action.triggered.connect(
                lambda: QApplication.clipboard().setText(
                    str(data.get("ip") or data.get("cloud_id") or "")))
        menu.exec(self.tree.viewport().mapToGlobal(point))

    def _rename_channel(self, item, device, channel):
        identity = DeviceTableModel.identity(device)
        titles = list(self._channel_titles.get(identity) or [])
        while len(titles) < channel:
            titles.append("")
        text, accepted = QInputDialog.getText(
            self, tr("Rename channel"), tr("Channel title:"),
            text=titles[channel - 1])
        if not accepted:
            return
        titles[channel - 1] = text.strip()
        self._channel_titles[identity] = titles
        item.setText(0, self._channel_label(channel, titles[channel - 1]))
        count = int(self._channel_counts.get(identity, len(titles)) or len(titles))
        if identity in self._titles_ready and len(titles) >= count:
            self._send_channel_titles(device, titles)

    def _check_reboot(self, results, device):
        parent = self.parent()
        while parent is not None:
            check = getattr(parent, "_check_reboot_required", None)
            if callable(check):
                check(results, device)
                return
            parent = parent.parent()

    def _send_channel_titles(self, device, titles):
        if not titles:
            return
        thread = NetipThread(
            "set_channel_title",
            device.get("ip") or "",
            str(device.get("username") or "admin"),
            str(device.get("password") or ""),
            cloud_id=device.get("cloud_id") or "",
            rps=bool(device.get("rps", True)),
            changes={"titles": list(titles)},
            port=int(device.get("tcp_port") or 34567),
            no_md5=bool(device.get("no_md5")),
            parent=self)
        def applied(result, dev=device):
            self.status_label.setText(tr("Channel renamed."))
            self._check_reboot(result, dev)
        thread.applied.connect(applied)
        thread.failed.connect(
            lambda text: self.status_label.setText(
                tr("Rename failed: ") + str(text)))
        thread.finished.connect(
            lambda: self._title_threads.remove(thread)
            if thread in self._title_threads else None)
        thread.finished.connect(thread.deleteLater)
        self._title_threads.append(thread)
        thread.start()


class MainWindow(QMainWindow):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("XiongMai DMS")
        self.setWindowIcon(app_icon())
        self.resize(1280, 560)
        self._thread = None
        self._ipset_thread = None
        self._session_thread = None
        self._ptz_thread = None
        self._ptz_hold_command = None
        self._ipset_target = None
        self._search_seen = set()
        self._search_devices = {}
        self._search_error = False
        self._pass_thread = None
        self._pass_queue = []
        self._pass_active = False
        self._pass_total = 0
        self._pass_done = 0
        self._pass_failed = 0
        self._upgrade_threads = []
        self._upgrade_uploading = set()
        self._upgrade_disconnect = set()
        self._disconnect_after_upgrade = None
        self._upgrade_queue = []
        self._upgrade_active = False
        self._upgrade_total = 0
        self._upgrade_done = 0
        self._upgrade_failed = 0
        self._upgrade_filename = ""
        self._probe_thread = None
        self._release_thread = None
        self._updates_checked = False
        self._about_state = ("idle", None)
        self._netip_thread = None
        self._netip_queue = deque()
        self._network_thread = None
        self._pending_network = None
        self._network_dhcp_config = []
        self._channels_dialog = None
        self._snapshot_windows = []
        self._console_dialog = None
        self._logs_dialog = None
        self._logs_pending = False
        self._db_panel_width = 300
        self._db_panel_open = False
        self._db_panel_shift = 0
        self._video_device = None
        self._video_credentials = ("admin", "")
        self._system_payload = None
        self._fetched_payload = None
        self._fetched_identity = None
        self._fetched_keys = set()
        self._pending_fetch_keys = set()
        self._fetch_in_progress = False
        self._system_error = False
        self._channel_count = 0
        self._stale_threads = []
        self._connect_pending = None
        self._connected_identity = None
        self._age_build_time = None
        self._age_runtime = None
        self._age_timer = QTimer(self)
        self._age_timer.setInterval(60000)
        self._age_timer.timeout.connect(self._refresh_age_label)
        self._age_timer.start()
        self._paused = False
        self._status_text = "Idle"
        self._idle_text = "Stopped"
        self._number_queue = []
        self._number_active = False
        self._number_total = 0
        self._number_done = 0
        self._number_failed = 0
        self._number_attempts = {}
        self._number_device_map = {}
        self._number_interface = {}
        self._private_tabs = {}

        self.model = DeviceTableModel(self)
        self._interfaces = list_interfaces()

        self.user_edit = QLineEdit("admin")
        self.user_edit.setMaximumWidth(110)
        self.password_edit = QLineEdit()
        configure_password_edit(self.password_edit)
        self.password_edit.setMaximumWidth(100)
        self.new_password_edit = QLineEdit()
        configure_password_edit(self.new_password_edit)
        self.new_password_edit.setMaximumWidth(100)

        self.initial_ip_edit = IpAddressEdit()
        self.initial_ip_edit.setValue("0.0.0.0")
        self.initial_ip_edit.setToolTip(
            "First IP to assign. Set automatically to the selected device IP + 1; "
            "can be edited manually.")
        self.number_button = QPushButton("Provision")
        self.number_button.clicked.connect(self._number_devices)

        self.interface_combo = QComboBox()
        for interface in self._interfaces:
            label = "%s (%s)" % (interface["name"], interface["ip"]) if interface["ip"] else interface["name"]
            self.interface_combo.addItem(label, interface)
        default_index = 0
        for index, interface in enumerate(self._interfaces):
            if interface.get("default"):
                default_index = index
                break
        self.interface_combo.setCurrentIndex(default_index)

        self.search_button = QPushButton("Search")
        self.search_button.setCheckable(True)
        self.search_button.toggled.connect(self._toggle_search)

        self.status_label = QLabel(self._refresh_status_text())
        self.status_label.setProperty("i18nDynamic", True)
        self.status_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse |
            Qt.TextInteractionFlag.TextSelectableByKeyboard)

        controls = QHBoxLayout()
        controls.addWidget(QLabel("User:"))
        controls.addWidget(self.user_edit)
        controls.addWidget(QLabel("Password:"))
        controls.addWidget(self.password_edit)
        controls.addWidget(QLabel("New password:"))
        controls.addWidget(self.new_password_edit)
        self.change_button = QPushButton("Change")
        self.change_button.setToolTip(
            "Change the password on all checked devices (or the selected one).")
        self.change_button.clicked.connect(self._change_passwords)
        controls.addWidget(self.change_button)
        controls.addWidget(QLabel("Start IP:"))
        controls.addWidget(self.initial_ip_edit)
        controls.addWidget(self.number_button)
        controls.addWidget(QLabel("Interface:"))
        controls.addWidget(self.interface_combo, 1)

        self.table = QTableView()
        self.table.setModel(self.model)
        self.table.setSortingEnabled(True)
        self.table.sortByColumn(2, Qt.SortOrder.AscendingOrder)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QTableView.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.header = CheckableHeaderView(self.table)
        self.table.setHorizontalHeader(self.header)
        self.table.sortByColumn(2, Qt.SortOrder.AscendingOrder)
        self.header.setSectionsClickable(True)
        self.header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.header.setStretchLastSection(True)
        self._host_name_column = next(
            (index for index, (_title, key) in enumerate(
                DeviceTableModel.COLUMNS) if key == "host_name"),
            len(DeviceTableModel.COLUMNS) - 1)
        self.table.setItemDelegate(ConnectedRowDelegate(self.table))
        self.table.setItemDelegateForColumn(
            self._host_name_column, DeviceProgressDelegate(self.table))
        self.header.toggled.connect(self._set_all_checked_filtered)
        self.model.check_state_changed.connect(self._update_header_check_state)
        self.model.check_state_changed.connect(self._update_upgrade_controls)
        metrics = self.table.fontMetrics()
        indicator = self.style().pixelMetric(QStyle.PixelMetric.PM_IndicatorWidth)
        self.header.setMinimumSectionSize(indicator + 10)
        self.table.setColumnWidth(0, indicator + 10)
        measurements = (
            "999",
            "255.255.255.255",
            "FF:FF:FF:FF:FF:FF",
            "F" * 20,
            "V5.00.R02.00030695",
            "0000-00-00 00:00:00",
        )
        sn_column = next(
            (index for index, (_title, key) in enumerate(
                DeviceTableModel.COLUMNS) if key == "sn"), 4)
        for column, sample in enumerate(measurements, start=1):
            width = metrics.horizontalAdvance(sample) + 16
            if column == sn_column:
                width += 1
            self.table.setColumnWidth(column, width)

        self.filter_edits = {}
        self.filter_table = QTableWidget(
            1, len(DeviceTableModel.COLUMNS))
        self.filter_table.horizontalHeader().setVisible(False)
        self.filter_table.horizontalHeader().setMinimumSectionSize(1)
        self.filter_table.verticalHeader().setVisible(False)
        self.filter_table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers)
        self.filter_table.setSelectionMode(
            QTableWidget.SelectionMode.NoSelection)
        self.filter_table.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.filter_table.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.filter_table.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.filter_table.setShowGrid(False)
        self.filter_table.setFrameShape(QFrame.Shape.NoFrame)
        self.filter_table.setRowHeight(0, 24)
        self.filter_table.setFixedHeight(24)
        for column, (title, key) in enumerate(DeviceTableModel.COLUMNS):
            if not key or key == "check":
                continue
            edit = QLineEdit()
            edit.setClearButtonEnabled(True)
            # Keep the English source so retranslate_widgets can switch back.
            edit.setPlaceholderText(title)
            edit.textChanged.connect(self._apply_table_filter)
            self.filter_edits[key] = edit
            self.filter_table.setCellWidget(0, column, edit)
        self.filter_bar = self.filter_table
        self.header.sectionResized.connect(self._sync_filter_columns)
        self.header.geometriesChanged.connect(self._sync_filter_columns)
        QTimer.singleShot(0, self._sync_filter_columns)

        self.table.selectionModel().selectionChanged.connect(self._on_table_selection)
        self.model.layoutChanged.connect(self._on_model_layout_changed)
        self.model.rowsInserted.connect(lambda *_: self._apply_table_filter())
        self.model.rowsRemoved.connect(lambda *_: self._apply_table_filter())
        self.model.modelReset.connect(lambda *_: self._apply_table_filter())
        self.model.dataChanged.connect(self._on_table_data_changed)
        self.table.doubleClicked.connect(self._connect_device)
        self.table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self._table_context_menu)

        self.add_button = QPushButton("Add")
        self.add_button.clicked.connect(self._add_device)
        self.export_button = QPushButton("Export")
        self.export_button.clicked.connect(self._export_devices)
        self.rtsp_button = QPushButton("RTSP")
        self.rtsp_button.clicked.connect(self._copy_rtsp)
        self.snap_button = QPushButton("SNAP")
        self.snap_button.clicked.connect(self._open_snapshot)
        self.video_button = QPushButton("START VIDEO")
        self.video_button.clicked.connect(self._toggle_video)
        self.playback_menu = QMenu(self)
        self.playback_action = self.playback_menu.addAction("Playback...")
        self.playback_action.triggered.connect(self._open_playback)
        self.playback_menu_button = QToolButton()
        self.playback_menu_button.setArrowType(Qt.ArrowType.DownArrow)
        self.playback_menu_button.setPopupMode(
            QToolButton.ToolButtonPopupMode.InstantPopup)
        self.playback_menu_button.setMenu(self.playback_menu)
        self.playback_menu_button.setToolTip("Playback")
        self.playback_menu_button.setFixedWidth(24)
        self.playback_menu_button.setMinimumHeight(
            self.video_button.sizeHint().height())
        video_control = QWidget()
        video_control_layout = QHBoxLayout(video_control)
        video_control_layout.setContentsMargins(0, 0, 0, 0)
        video_control_layout.setSpacing(0)
        video_control_layout.addWidget(self.video_button)
        video_control_layout.addWidget(self.playback_menu_button)

        self.stream_main_radio = QRadioButton("Main")
        self.stream_sub_radio = QRadioButton("Sub")
        self.stream_main_radio.setChecked(True)
        self.channel_combo = QComboBox()
        self._set_channel_count(16)
        self.channel_combo.currentIndexChanged.connect(self._video_source_changed)
        self.stream_main_radio.toggled.connect(self._stream_radio_changed)
        self.stream_sub_radio.toggled.connect(self._stream_radio_changed)

        bottom = QHBoxLayout()
        bottom.addWidget(self.search_button)
        bottom.addWidget(self.add_button)
        bottom.addWidget(self.export_button)
        bottom.addWidget(self.rtsp_button)
        bottom.addWidget(self.snap_button)
        bottom.addWidget(video_control)
        bottom.addWidget(QLabel("Channel:"))
        bottom.addWidget(self.channel_combo)
        bottom.addWidget(QLabel("Stream:"))
        bottom.addWidget(self.stream_main_radio)
        bottom.addWidget(self.stream_sub_radio)
        bottom.addStretch(1)

        self.video_panel = VideoPanel()
        self.db_panel = DatabasePanel(self)
        self.db_panel.device_activated.connect(self._connect_database_device)
        self.db_panel.channel_activated.connect(self._play_database_channel)
        self.db_panel.disconnect_requested.connect(
            self._disconnect_database_device)
        self.db_panel.message.connect(self._message)
        self.table_stack = QStackedWidget()
        self.table_stack.addWidget(self.table)
        self.table_stack.addWidget(self.video_panel)

        table_panel = QWidget()
        table_layout = QVBoxLayout(table_panel)
        table_layout.setContentsMargins(0, 0, 0, 0)
        table_layout.addWidget(self.filter_bar)
        table_layout.addWidget(self.table_stack, 1)
        table_layout.addLayout(bottom)
        self.table_stack.currentChanged.connect(
            self._table_stack_changed)

        self.network_name_edit = QLineEdit()
        self.network_address_edit = IpAddressEdit()
        self.network_submask_edit = IpAddressEdit()
        self.network_gateway_edit = IpAddressEdit()
        self._gateway_manual = False
        self.network_address_edit.changed.connect(self._network_ip_changed)
        self.network_submask_edit.changed.connect(self._network_mask_changed)
        self.network_gateway_edit.changed.connect(
            self._network_gateway_changed)
        self.network_dns1_edit = IpAddressEdit()
        self.network_dns2_edit = IpAddressEdit()
        self.network_default_ip_button = QPushButton("Default IP")
        self.network_default_ip_button.clicked.connect(self._set_default_ip)
        self.network_default_dns_button = QPushButton("Default DNS")
        self.network_default_dns_button.clicked.connect(self._set_default_dns)
        self.network_adaptive_check = QCheckBox("IP adaptive")
        self.network_dhcp_check = QCheckBox("DHCP")
        self.network_smartnet_check = QCheckBox("SmartNet")
        self.network_smartnet_auto_check = QCheckBox("Auto connect")
        self.network_smartnet_change_ip_check = QCheckBox("Change IP")
        self.network_upnp_check = QCheckBox("UPnP")
        self.network_onvif_pwd_check = QCheckBox("OnvifPwdCheckout")
        self.network_pms_check = QCheckBox("PMS")
        self.network_force_dhcp_check = QCheckBox("ForceNetDHCP")
        self.network_hsdownload_check = QCheckBox("UseHSDownLoad")
        self.network_vnic_check = QCheckBox("VNIC")
        self._network_ability_config = {}
        self.network_transfer_combo = QComboBox()
        self.network_transfer_combo.setEditable(True)
        self.network_transfer_combo.addItems(
            ["Quality", "Fluency", "Transmission", "AutoAdapt"])
        self._network_disable_conn_config = {}
        self._network_oemcfg_config = {}
        self.network_disable_conn_container = QWidget()
        self.network_disable_conn_layout = QHBoxLayout(self.network_disable_conn_container)
        self.network_disable_conn_layout.setContentsMargins(0, 0, 0, 0)
        self.network_disable_conn_layout.setSpacing(6)
        self._disable_conn_checks = {}
        self.network_disable_conn_layout.addStretch(1)
        for key in ("DisableAll", "DisableDSS", "DisableNAT", "DisableRPS"):
            check = QCheckBox(key)
            check.setEnabled(False)
            self.network_disable_conn_layout.addWidget(check)
            self._disable_conn_checks[key] = check
        self.network_disable_conn_layout.addStretch(1)
        self.network_nat_addr_edit = QLineEdit()
        self.network_nat_dns1_edit = IpAddressEdit()
        self.network_nat_dns2_edit = IpAddressEdit()
        self.network_nat_port_edit = build_port_edit(8000)
        self.network_nat_port_edit.setMaximumWidth(60)
        self.network_nat_mtu_edit = build_port_edit(1280)
        self.network_nat_mtu_edit.setMaximumWidth(60)
        self._network_nat_config = {}
        self.network_ntp_auto_radio = QRadioButton("Auto")
        self.network_ntp_manual_radio = QRadioButton("Manual")
        self.network_ntp_server_edit = QLineEdit()
        self.network_ntp_server_edit.setEnabled(False)
        self.network_ntp_manual_radio.toggled.connect(self.network_ntp_server_edit.setEnabled)
        self.network_ntp_default_button = QPushButton("Default")
        self.network_ntp_default_button.clicked.connect(
            lambda: self.network_ntp_server_edit.setText("ru.pool.ntp.org"))
        self.network_ntp_period_edit = QLineEdit("60")
        self.network_ntp_period_edit.setValidator(
            QIntValidator(0, 999, self.network_ntp_period_edit))
        self.network_ntp_period_edit.setMaximumWidth(46)
        self.network_pubcfg_edit = QLineEdit()
        self.network_caps_edit = QLineEdit()
        self._network_upnp_config = {}
        self._network_onvif_pwd_config = {}
        self._network_pms_config = {}
        self._network_ntp_config = {}
        self.network_wifi_ssid_edit = QComboBox()
        self.network_wifi_ssid_edit.setEditable(True)
        self.network_wifi_ssid_edit.activated.connect(
            self._wifi_ssid_activated)
        self.network_wifi_scan_button = QPushButton("Scan")
        self.network_wifi_scan_button.setToolTip(
            "Scan for Wi-Fi networks on the device.")
        self.network_wifi_scan_button.clicked.connect(self._wifi_scan)
        self.network_wifi_password_edit = QLineEdit()
        configure_password_edit(self.network_wifi_password_edit)
        self.network_wifi_auth_combo = QComboBox()
        self.network_wifi_auth_combo.addItems(
            ["OPEN", "SHARED", "WEPAUTO", "WPAPSK", "WPA2PSK", "WPANONE", "WPA", "WPA2"])
        self.network_wifi_encrypt_combo = QComboBox()
        self.network_wifi_encrypt_combo.addItems(["NONE", "WEP", "TKIP", "AES"])
        self.network_wifi_nettype_combo = QComboBox()
        self.network_wifi_nettype_combo.addItems(["Infra", "Adhoc"])
        self._network_wifi_config = {}
        self._network_rtsp_config = {}
        self.network_upgrade_server_edit = QLineEdit()
        self.network_upgrade_server_edit.setMaximumWidth(150)
        self.network_upgrade_button = QPushButton("Upgrade")
        self.network_upgrade_button.clicked.connect(self._upgrade_firmware)
        self.network_cloud_upgrade_button = QPushButton("Cloud upgrade")
        self.network_cloud_upgrade_button.clicked.connect(self._cloud_upgrade)
        self.network_upgrade_file_edit = QLineEdit()
        self.network_upgrade_file_edit.setReadOnly(True)
        self.network_upgrade_file_edit.setPlaceholderText("firmware...")
        pick_action = self.network_upgrade_file_edit.addAction(
            self.style().standardIcon(QStyle.StandardPixmap.SP_DirOpenIcon),
            QLineEdit.ActionPosition.TrailingPosition)
        pick_action.triggered.connect(self._browse_firmware)
        self.network_upgrade_port_edit = build_port_edit(8083)
        self.network_upgrade_autocheck_check = QCheckBox("Auto check")
        self.network_upgrade_autoimp_check = QCheckBox("Auto upgrade")
        self.network_upgrade_ignore_all_check = QCheckBox("Ignore all ver")
        self.network_upgrade_ignore_all_check.setToolTip("IgnoreAllVersion")
        self.network_upgrade_ignore_time_check = QCheckBox("Ignore cur time")
        self.network_upgrade_ignore_time_check.setToolTip("IgnoreCurTime")
        self.network_upgrade_ignore_version_check = QCheckBox("Ignore cur ver")
        self.network_upgrade_ignore_version_check.setToolTip("IgnoreCurVersion")
        self.network_upgrade_just_imp_check = QCheckBox("Just imp ver")
        self.network_upgrade_just_imp_check.setToolTip("JustImpVersion")
        self._network_upgrade_config = {}
        self.network_http_edit = build_port_edit(80)
        self.network_tcp_edit = build_port_edit(34567)
        self.network_rtsp_edit = build_port_edit(554)
        self.network_onvif_edit = build_port_edit(8899)
        self.network_dns1_edit.setEnabled(False)
        self.network_dns2_edit.setEnabled(False)
        self.network_default_dns_button.setEnabled(False)
        self.network_adaptive_check.setEnabled(False)
        self.network_dhcp_check.setEnabled(False)
        self.network_smartnet_check.setEnabled(False)
        self.network_smartnet_auto_check.setEnabled(False)
        self.network_smartnet_change_ip_check.setEnabled(False)

        lan_group = QGroupBox("LAN")
        lan_group.setStyleSheet(GROUP_BOX_STYLE)
        form = QGridLayout(lan_group)
        form.setVerticalSpacing(3)
        form.setColumnStretch(1, 1)
        form.addWidget(QLabel("Name:"), 0, 0)
        form.addWidget(self.network_name_edit, 0, 1)
        form.addWidget(self.network_transfer_combo, 0, 2)
        form.addWidget(QLabel("IP:"), 1, 0)
        form.addWidget(self.network_address_edit, 1, 1)
        form.addWidget(self.network_default_ip_button, 1, 2)
        form.addWidget(QLabel("Subnet:"), 2, 0)
        form.addWidget(self.network_submask_edit, 2, 1)
        form.addWidget(QLabel("Gateway:"), 3, 0)
        form.addWidget(self.network_gateway_edit, 3, 1)
        form.setRowMinimumHeight(4, 6)
        form.addWidget(QLabel("DNS 1:"), 5, 0)
        form.addWidget(self.network_dns1_edit, 5, 1)
        form.addWidget(QLabel("DNS 2:"), 6, 0)
        form.addWidget(self.network_dns2_edit, 6, 1)
        form.addWidget(self.network_default_dns_button, 6, 2)
        form.setRowMinimumHeight(7, 6)
        checkbox_grid = QGridLayout()
        checkbox_grid.setHorizontalSpacing(6)
        checkbox_grid.setVerticalSpacing(3)
        checkbox_grid.addWidget(self.network_dhcp_check, 0, 0)
        checkbox_grid.addWidget(self.network_upnp_check, 0, 1)
        checkbox_grid.addWidget(self.network_smartnet_check, 0, 2)
        checkbox_grid.addWidget(self.network_force_dhcp_check, 1, 0)
        checkbox_grid.addWidget(self.network_pms_check, 1, 1)
        checkbox_grid.addWidget(self.network_smartnet_change_ip_check, 1, 2)
        checkbox_grid.addWidget(self.network_adaptive_check, 2, 0)
        checkbox_grid.addWidget(self.network_onvif_pwd_check, 2, 1)
        checkbox_grid.addWidget(self.network_smartnet_auto_check, 2, 2)
        checkbox_grid.addWidget(self.network_vnic_check, 3, 0)
        checkbox_grid.addWidget(self.network_hsdownload_check, 3, 1)
        form.addLayout(checkbox_grid, 8, 0, 4, 3)

        ports = QVBoxLayout()
        ports.setSpacing(2)
        ports.addWidget(QLabel("HTTP"))
        ports.addWidget(self.network_http_edit)
        ports.addWidget(QLabel("TCP"))
        ports.addWidget(self.network_tcp_edit)
        ports.addWidget(QLabel("RTSP"))
        ports.addWidget(self.network_rtsp_edit)
        ports.addWidget(QLabel("ONVIF"))
        ports.addWidget(self.network_onvif_edit)
        ports.addStretch(1)

        wifi_group = QGroupBox("Wi-Fi")
        wifi_group.setCheckable(True)
        wifi_group.setStyleSheet(GROUP_BOX_STYLE)
        self.wifi_group = wifi_group
        wifi_grid = QGridLayout(wifi_group)
        wifi_grid.setHorizontalSpacing(6)
        wifi_grid.setVerticalSpacing(3)
        wifi_grid.addWidget(QLabel("SSID:"), 1, 0)
        ssid_row = QHBoxLayout()
        ssid_row.setContentsMargins(0, 0, 0, 0)
        ssid_row.setSpacing(4)
        ssid_row.addWidget(self.network_wifi_ssid_edit, 1)
        ssid_row.addWidget(self.network_wifi_scan_button)
        wifi_grid.addLayout(ssid_row, 1, 1)
        wifi_grid.addWidget(QLabel("Pass:"), 2, 0)
        wifi_grid.addWidget(self.network_wifi_password_edit, 2, 1)
        wifi_modes = QHBoxLayout()
        wifi_modes.setSpacing(4)
        wifi_modes.addWidget(QLabel("Sec:"))
        wifi_modes.addWidget(self.network_wifi_auth_combo, 1)
        wifi_modes.addWidget(QLabel("Enc:"))
        wifi_modes.addWidget(self.network_wifi_encrypt_combo, 1)
        wifi_modes.addWidget(QLabel("Net:"))
        wifi_modes.addWidget(self.network_wifi_nettype_combo, 1)
        wifi_grid.addLayout(wifi_modes, 3, 0, 1, 2)
        wifi_grid.setColumnStretch(1, 1)

        upgrade_group = QGroupBox("Upgrade")
        upgrade_group.setCheckable(True)
        upgrade_group.setStyleSheet(GROUP_BOX_STYLE)
        upgrade_group.toggled.connect(self._update_upgrade_controls)
        self.upgrade_group = upgrade_group
        upgrade_grid = QGridLayout(upgrade_group)
        upgrade_grid.setHorizontalSpacing(6)
        upgrade_grid.setVerticalSpacing(3)
        upgrade_grid.addWidget(QLabel("Server:"), 1, 0)
        upgrade_grid.addWidget(self.network_upgrade_server_edit, 1, 1, 1, 2)
        upgrade_grid.addWidget(QLabel("Port:"), 1, 3)
        upgrade_grid.addWidget(self.network_upgrade_port_edit, 1, 4)
        upgrade_grid.addWidget(self.network_cloud_upgrade_button, 1, 5)
        upgrade_grid.addWidget(self.network_upgrade_file_edit, 2, 0, 1, 5)
        upgrade_grid.addWidget(self.network_upgrade_button, 2, 5)
        upgrade_grid.addWidget(self.network_upgrade_autocheck_check, 3, 0, 1, 2)
        upgrade_grid.addWidget(self.network_upgrade_autoimp_check, 3, 2, 1, 2)
        upgrade_grid.addWidget(self.network_upgrade_ignore_all_check, 3, 4, 1, 2)
        upgrade_grid.addWidget(self.network_upgrade_ignore_time_check, 4, 0, 1, 2)
        upgrade_grid.addWidget(self.network_upgrade_ignore_version_check, 4, 2, 1, 2)
        upgrade_grid.addWidget(self.network_upgrade_just_imp_check, 4, 4, 1, 2)
        upgrade_grid.setColumnStretch(1, 1)

        nat_group = QGroupBox("Nat")
        nat_group.setCheckable(True)
        nat_group.setStyleSheet(GROUP_BOX_STYLE)
        self.nat_group = nat_group
        nat_grid = QGridLayout(nat_group)
        nat_grid.setHorizontalSpacing(6)
        nat_grid.setVerticalSpacing(3)
        nat_grid.setColumnMinimumWidth(
            0, self.fontMetrics().horizontalAdvance("PubCfg:"))
        nat_grid.addWidget(QLabel("Addr:"), 0, 0)
        nat_grid.addWidget(self.network_nat_addr_edit, 0, 1, 1, 4)
        nat_grid.addWidget(QLabel("DNS 1:"), 1, 0)
        nat_grid.addWidget(self.network_nat_dns1_edit, 1, 1, 1, 2)
        nat_grid.addWidget(QLabel("Port:"), 1, 3)
        nat_grid.addWidget(self.network_nat_port_edit, 1, 4)
        nat_grid.addWidget(QLabel("DNS 2:"), 2, 0)
        nat_grid.addWidget(self.network_nat_dns2_edit, 2, 1, 1, 2)
        nat_grid.addWidget(QLabel("MTU:"), 2, 3)
        nat_grid.addWidget(self.network_nat_mtu_edit, 2, 4)
        domains_row = QHBoxLayout()
        domains_row.setSpacing(6)
        domains_row.addWidget(QLabel("PubCfg:"))
        domains_row.addWidget(self.network_pubcfg_edit, 1)
        domains_row.addWidget(QLabel("Caps:"))
        domains_row.addWidget(self.network_caps_edit, 1)
        nat_grid.addLayout(domains_row, 3, 0, 1, 5)
        nat_grid.addWidget(self.network_disable_conn_container, 4, 0, 1, 5)
        nat_grid.setColumnStretch(1, 1)
        nat_grid.setColumnStretch(4, 1)
        nat_grid.setColumnStretch(3, 1)

        ntp_group = QGroupBox("NTP")
        ntp_group.setCheckable(True)
        ntp_group.setStyleSheet(GROUP_BOX_STYLE)
        self.ntp_group = ntp_group
        ntp_grid = QGridLayout(ntp_group)
        ntp_grid.setHorizontalSpacing(6)
        ntp_grid.setVerticalSpacing(3)
        ntp_row = QHBoxLayout()
        ntp_row.setSpacing(6)
        ntp_row.addWidget(QLabel("Period:"))
        ntp_row.addWidget(self.network_ntp_period_edit)
        ntp_row.addWidget(self.network_ntp_auto_radio)
        ntp_row.addWidget(self.network_ntp_manual_radio)
        ntp_row.addWidget(self.network_ntp_server_edit, 1)
        ntp_row.addWidget(self.network_ntp_default_button)
        ntp_grid.addLayout(ntp_row, 0, 0, 1, 2)
        ntp_grid.setColumnStretch(0, 1)

        lan_row = QHBoxLayout()
        lan_row.addWidget(lan_group, 1)
        lan_row.addLayout(ports)

        network_panel = QWidget()
        network_layout = QVBoxLayout(network_panel)
        network_layout.addLayout(lan_row)
        network_layout.addWidget(nat_group)
        network_layout.addWidget(ntp_group)
        network_layout.addWidget(upgrade_group)
        network_layout.addWidget(wifi_group)
        network_layout.addStretch(1)

        self.tabs = QTabWidget()
        self.tabs.setTabPosition(QTabWidget.TabPosition.East)
        self.tabs.addTab(network_panel, "Network")

        self.settings_timeout_spin = QSpinBox()
        self.settings_timeout_spin.setRange(1, 600)
        self.settings_timeout_spin.setSuffix(" s")
        saved_timeout = QSettings("xmdm3", "xmdms").value(
            "search_timeout", 5, type=int)
        self.settings_timeout_spin.setValue(
            min(max(int(saved_timeout or 5), 1), 600))
        self.settings_attempts_spin = QSpinBox()
        self.settings_attempts_spin.setRange(3, 100)
        saved_attempts = QSettings("xmdm3", "xmdms").value(
            "search_attempts", 3, type=int)
        self.settings_attempts_spin.setValue(
            min(max(int(saved_attempts or 3), 3), 100))
        self.settings_theme_combo = QComboBox()
        for label, code in (("Auto", "auto"), ("Light", "light"),
                            ("Dark", "dark")):
            self.settings_theme_combo.addItem(tr(label), code)
        self.settings_theme_combo.currentIndexChanged.connect(
            self._theme_changed)
        self.settings_passwords_combo = QComboBox()
        self.settings_passwords_combo.addItem(tr("Show"), True)
        self.settings_passwords_combo.addItem(tr("Hide"), False)
        password_index = self.settings_passwords_combo.findData(
            bool(passwords_visible()))
        if password_index >= 0:
            self.settings_passwords_combo.setCurrentIndex(password_index)
        self.settings_passwords_combo.currentIndexChanged.connect(
            self._passwords_changed)
        self.settings_language_combo = QComboBox()
        self.settings_language_combo.addItem(tr("Auto"), "auto")
        self.settings_language_combo.addItem(tr("English"), "en")
        self.settings_language_combo.addItem("Русский", "ru")
        saved_language = str(QSettings("xmdm3", "xmdms").value(
            "language", "auto", type=str) or "auto").strip().lower()
        language_index = self.settings_language_combo.findData(saved_language)
        if language_index < 0:
            language_index = 0
        self.settings_language_combo.blockSignals(True)
        self.settings_language_combo.setCurrentIndex(language_index)
        self.settings_language_combo.blockSignals(False)
        self.settings_language_combo.currentIndexChanged.connect(
            self._language_changed)
        self.settings_timeout_spin.valueChanged.connect(
            lambda value: self._save_setting(
                "search_timeout", int(value)))
        self.settings_attempts_spin.valueChanged.connect(
            lambda value: self._save_setting(
                "search_attempts", int(value)))
        settings_layout = QGridLayout()
        settings_layout.addWidget(QLabel("Search timeout:"), 0, 0)
        settings_layout.addWidget(self.settings_timeout_spin, 0, 1)
        settings_layout.addWidget(QLabel("Search attempts:"), 1, 0)
        settings_layout.addWidget(self.settings_attempts_spin, 1, 1)
        settings_layout.addWidget(QLabel("Theme:"), 2, 0)
        settings_layout.addWidget(self.settings_theme_combo, 2, 1)
        settings_layout.addWidget(QLabel("Passwords:"), 3, 0)
        settings_layout.addWidget(self.settings_passwords_combo, 3, 1)
        settings_layout.addWidget(QLabel("Language:"), 4, 0)
        settings_layout.addWidget(self.settings_language_combo, 4, 1)
        settings_layout.setRowStretch(5, 1)

        about_group = QGroupBox("About")
        about_group.setStyleSheet(GROUP_BOX_STYLE)
        self.about_group = about_group
        about_layout = QVBoxLayout(about_group)
        about_layout.setSpacing(4)
        version_row = QHBoxLayout()
        self.about_version_label = QLabel(
            "XMDMS %s%s" % (
                APP_VERSION,
                " (%s)" % BUILD_COMMIT if BUILD_COMMIT else ""))
        if BUILD_DATE:
            self.about_version_label.setToolTip(
                "Build date: %s" % BUILD_DATE)
        self._update_url = ""
        self.about_update_button = QPushButton("Open release")
        self.about_update_button.setVisible(False)
        self.about_update_button.clicked.connect(self._open_update_link)
        self.about_check_button = QPushButton("Check for updates")
        self.about_check_button.clicked.connect(self._check_updates)
        version_row.addWidget(self.about_version_label)
        version_row.addStretch(1)
        version_row.addWidget(self.about_update_button)
        version_row.addWidget(self.about_check_button)
        about_layout.addLayout(version_row)
        self.about_status_label = QLabel(tr("Not checked"))
        self.about_status_label.setProperty("i18nDynamic", True)
        self.about_status_label.setWordWrap(True)
        about_layout.addWidget(self.about_status_label)
        self.about_notes = QTextBrowser()
        self.about_notes.setOpenExternalLinks(True)
        self.about_notes.setFixedHeight(170)
        self.about_notes.setPlaceholderText(tr("No release notes."))
        about_layout.addWidget(self.about_notes)
        year = datetime.now().year
        self.about_copyright = QLabel(
            'Copyright %d <a href="%s">@dimerr</a>' % (year, GITHUB_PROFILE))
        self.about_copyright.setOpenExternalLinks(True)
        self.about_copyright.setTextFormat(Qt.TextFormat.RichText)
        self.about_copyright.setAlignment(Qt.AlignmentFlag.AlignCenter)
        about_layout.addWidget(self.about_copyright)
        separator = QFrame()
        separator.setFrameShape(QFrame.Shape.HLine)
        separator.setFrameShadow(QFrame.Shadow.Sunken)
        settings_layout.addWidget(separator, 6, 0, 1, 2)
        settings_layout.addWidget(about_group, 7, 0, 1, 2)
        settings_panel = QWidget()
        settings_panel.setLayout(settings_layout)
        self._settings_panel = settings_panel
        settings_scroll = QScrollArea()
        settings_scroll.setWidgetResizable(True)
        settings_scroll.setFrameShape(QFrame.Shape.NoFrame)
        settings_scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        settings_scroll.verticalScrollBar().setStyleSheet(
            THIN_SCROLLBAR_STYLE)
        settings_scroll.setWidget(settings_panel)
        self._settings_scroll = settings_scroll
        saved_theme = str(QSettings("xmdm3", "xmdms").value(
            "theme", "auto") or "auto").strip().lower()
        index = self.settings_theme_combo.findData(saved_theme)
        if index < 0:
            index = self.settings_theme_combo.findData("auto")
        if index >= 0:
            self.settings_theme_combo.blockSignals(True)
            self.settings_theme_combo.setCurrentIndex(index)
            self.settings_theme_combo.blockSignals(False)


        self.system_hardware_edit = QLineEdit()
        self.system_hardware_edit.setReadOnly(True)
        self.system_software_edit = QLineEdit()
        self.system_software_edit.setReadOnly(True)
        self.system_cloud_edit = QLineEdit()
        self.system_cloud_edit.setReadOnly(True)
        self.system_tv_combo = QComboBox()
        self.system_tv_combo.setEditable(True)
        self.system_tv_combo.addItems(["PAL", "NTSC"])
        self.system_language_combo = QComboBox()
        self.system_language_combo.setEditable(True)
        self.system_language_combo.addItems(
            ["English", "Russian", "Spanish", "German", "French", "Italian"])
        self.system_build_edit = QLineEdit()
        self.system_build_edit.setReadOnly(True)
        self.system_type_edit = QLineEdit()
        self.system_type_edit.setReadOnly(True)
        self.system_restart_day_combo = QComboBox()
        self.system_restart_day_combo.addItems(
            ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"])
        self.system_restart_day_combo.setCurrentIndex(-1)
        self.system_restart_hour_combo = QComboBox()
        for hour in range(24):
            self.system_restart_hour_combo.addItem("%02d:00" % hour, hour)
        self.system_age_edit = QLineEdit()
        self.system_age_edit.setReadOnly(True)
        self.system_channels_edit = QLineEdit()
        self.system_channels_edit.setReadOnly(True)
        self.system_channels_edit.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.system_maxchannels_combo = QComboBox()
        self.system_nat_status_edit = QLineEdit()
        self.system_nat_status_edit.setReadOnly(True)
        self.system_nat_info_edit = QLineEdit()
        self.system_nat_info_edit.setReadOnly(True)
        self.system_timezone_combo = QComboBox()
        for label, offset in TIME_ZONE_CHOICES:
            self.system_timezone_combo.addItem(label, offset)
        self._system_timezone_config = {}
        self.system_date_combo = QComboBox()
        self.system_date_combo.setEditable(True)
        self.system_date_combo.addItems(["YYYYMMDD", "MMDDYY", "DDMMYY", "YYMMDD"])
        self.system_separator_combo = QComboBox()
        self.system_separator_combo.setEditable(True)
        self.system_separator_combo.addItems(["-", "/", "."])
        self.system_hour_combo = QComboBox()
        self.system_hour_combo.addItems(["24-hour", "12-hour"])
        self.system_beeper_check = QCheckBox("Beeper")
        self.display_face_check = QCheckBox("Face function")
        self.display_debug_check = QCheckBox("Enable debug")
        self.display_debug_check.setToolTip(
            "Ability.DeviceDesc.EnableDebugMode")
        self.display_audio_edit = QLineEdit()
        self.display_audio_edit.setReadOnly(True)
        self._system_device_desc_config = {}
        self.system_date_edit = QDateEdit()
        self.system_date_edit.setCalendarPopup(True)
        self.system_date_edit.setDisplayFormat("yyyy-MM-dd")
        self.system_date_edit.setDate(QDate.currentDate())
        self.system_date_edit.setMinimumWidth(112)
        self.system_date_edit.setMaximumWidth(132)
        self.system_date_edit.setToolTip(
            "Device date; press Save to apply.")
        self.system_time_edit = QTimeEdit()
        self.system_time_edit.setDisplayFormat("HH:mm:ss")
        self.system_time_edit.setTime(QTime.currentTime())
        self.system_time_edit.setMinimumWidth(100)
        self.system_time_edit.setMaximumWidth(120)
        self.system_time_edit.setToolTip(
            "Device time; press Save to apply.")
        self._system_time_initial = self._system_time_fields_value()
        self.system_sync_button = QPushButton("Sync time")
        self.system_sync_button.clicked.connect(self._system_sync_time)
        self.system_channels_button = QPushButton("Digital channels")
        self.system_channels_button.clicked.connect(self._open_channels)
        self.system_ipc_upgrade_button = QPushButton(tr("IPC Upgrade"))
        self.system_ipc_upgrade_button.setToolTip(
            "Read IPC firmware versions, check the cloud, or upload a "
            "firmware file through this NVR.")
        self.system_ipc_upgrade_button.setEnabled(False)
        self.system_ipc_upgrade_button.clicked.connect(
            self._open_system_ipc_upgrade)
        self.system_reboot_button = QPushButton("Reboot")
        self.system_reboot_button.clicked.connect(self._system_reboot)
        self.system_import_button = QPushButton("Import config")
        self.system_import_button.clicked.connect(self._import_config)
        self.system_export_button = QPushButton("Export config")
        self.system_export_button.clicked.connect(self._export_config)
        self.system_reset_button = QPushButton("Reset config")
        self.system_reset_button.clicked.connect(self._reset_config)
        self.system_logs_button = QPushButton("View logs")
        self.system_logs_button.clicked.connect(self._view_logs)
        self.system_erase_logs_button = QPushButton("Erase logs")
        self.system_erase_logs_button.clicked.connect(self._erase_logs)
        self.system_caps_button = QPushButton("Capabilities")
        self.system_caps_button.clicked.connect(self._show_capabilities)
        self.system_recovery_button = QPushButton("Recovery")
        self.system_recovery_button.setToolTip(
            "Build an XM-DVR recovery image (.img) from a firmware .bin.")
        self.system_recovery_button.clicked.connect(self._recovery_image)
        self.system_dump_button = QPushButton("Dump")
        self.system_dump_button.setToolTip(
            "Build a flash dump (.dump) from the uImages in a firmware .bin.")
        self.system_dump_button.clicked.connect(self._dump_image)
        self.system_open_dir_button = QPushButton("Open dir")
        self.system_open_dir_button.setToolTip(
            "Open the application folder (configs are saved in the cfgs "
            "subfolder).")
        self.system_open_dir_button.clicked.connect(self._open_app_dir)
        self._system_general_keys = {}
        metrics = self.fontMetrics()

        def field_width(label, widget, sample=None, minimum=60):
            label_widget = QLabel(label)
            width = max(label_widget.sizeHint().width(), minimum)
            if sample:
                extra = 30 if isinstance(widget, QComboBox) else 10
                width = max(width, metrics.horizontalAdvance(sample) + extra)
            return width

        def field_block(label, widget, sample=None, minimum=60):
            label_widget = QLabel(label)
            width = field_width(label, widget, sample, minimum)
            widget.setMinimumWidth(width)
            widget.setMaximumWidth(width)
            block = QVBoxLayout()
            block.setSpacing(1)
            block.addWidget(label_widget)
            block.addWidget(widget)
            return block

        for button in (self.system_import_button, self.system_export_button,
                       self.system_reset_button, self.system_logs_button,
                       self.system_erase_logs_button, self.system_caps_button,
                       self.system_recovery_button, self.system_dump_button,
                       self.system_open_dir_button):
            button.setMaximumWidth(84)

        info_grid = QGridLayout()
        info_grid.setContentsMargins(4, 4, 4, 4)
        info_grid.setHorizontalSpacing(4)

        hardware_row = QHBoxLayout()
        hardware_row.setSpacing(4)
        hardware_row.addLayout(field_block(
            "Hardware:", self.system_hardware_edit, minimum=180))
        hardware_row.addLayout(field_block(
            "Cloud ID:", self.system_cloud_edit, sample="0" * 20))
        hardware_row.addStretch(1)
        info_grid.addLayout(hardware_row, 0, 0)

        software_row = QHBoxLayout()
        software_row.setSpacing(4)
        software_row.addLayout(field_block(
            "Software:", self.system_software_edit,
            sample="V4.03.R11.00000233.12201.140000.0000000"))
        software_row.addStretch(1)
        info_grid.addLayout(software_row, 1, 0)

        info_row = QHBoxLayout()
        info_row.setSpacing(4)
        info_row.addLayout(field_block(
            "Build time:", self.system_build_edit, sample="2021-06-11 10:30:00"))
        info_row.addLayout(field_block("Age", self.system_age_edit, minimum=80))
        info_row.addLayout(field_block("Channels:", self.system_channels_edit, minimum=50))
        info_row.addLayout(field_block(
            "Type:", self.system_type_edit, sample="000000000", minimum=50))
        info_row.addStretch(1)
        info_grid.addLayout(info_row, 2, 0)

        nat_row = QHBoxLayout()
        nat_row.setSpacing(4)
        nat_row.addLayout(field_block(
            "NAT status:", self.system_nat_status_edit, sample="Connected", minimum=180))
        nat_row.addLayout(field_block(
            "NAT info:", self.system_nat_info_edit,
            minimum=160))
        nat_row.addStretch(1)
        info_grid.addLayout(nat_row, 3, 0)

        general_grid = QGridLayout()
        general_grid.setContentsMargins(4, 4, 4, 4)
        general_grid.setHorizontalSpacing(4)

        media_row = QHBoxLayout()
        media_row.setSpacing(4)
        media_row.addLayout(field_block("TV standard:", self.system_tv_combo, sample="NTSC"))
        media_row.addLayout(field_block(
            "Language:", self.system_language_combo, sample="Russian"))
        language_width = round(self.system_language_combo.maximumWidth() * 1.2)
        self.system_language_combo.setMinimumWidth(language_width)
        self.system_language_combo.setMaximumWidth(language_width)
        media_row.addLayout(field_block(
            "Restart day:", self.system_restart_day_combo, sample="Wednesday"))
        media_row.addLayout(field_block(
            "Hour:", self.system_restart_hour_combo, sample="02:00"))
        media_row.addStretch(1)
        general_grid.addLayout(media_row, 0, 0)

        format_row = QHBoxLayout()
        format_row.setSpacing(4)
        format_row.addLayout(field_block(
            "Time zone:", self.system_timezone_combo, sample="UTC+03:30"))
        format_row.addLayout(field_block(
            "Date format:", self.system_date_combo, sample="YYMMDD"))
        format_row.addLayout(field_block(
            "Separator:", self.system_separator_combo, sample="W"))
        format_row.addLayout(field_block(
            "Format:", self.system_hour_combo, sample="24-hour"))
        format_row.addLayout(field_block(
            "MaxChannels:", self.system_maxchannels_combo, sample="000", minimum=50))
        format_row.addStretch(1)
        general_grid.addLayout(format_row, 1, 0)

        format_widths = (
            field_width("Time zone:", self.system_timezone_combo, "UTC+03:30"),
            field_width("Date format:", self.system_date_combo, "YYMMDD"),
            field_width("Separator:", self.system_separator_combo, "W"),
            field_width("Format:", self.system_hour_combo, "24-hour"),
            field_width("MaxChannels:", self.system_maxchannels_combo, "000", 50),
        )
        row_left = general_grid.contentsMargins().left() + 1
        format_right = (row_left + sum(format_widths)
                        + 4 * (len(format_widths) - 1))
        maxchannels_left = format_right - format_widths[-1]

        audio_label = QLabel("AudioIn:")
        audio_block = QVBoxLayout()
        audio_block.setSpacing(1)
        audio_block.addWidget(audio_label)
        audio_block.addWidget(self.display_audio_edit)
        self.display_audio_edit.setFixedWidth(format_widths[-1])

        checkbox_row = QHBoxLayout()
        checkbox_row.setSpacing(6)
        checkbox_row.addWidget(
            self.system_beeper_check, 0, Qt.AlignmentFlag.AlignBottom)
        checkbox_row.addWidget(
            self.display_face_check, 0, Qt.AlignmentFlag.AlignBottom)
        checkbox_row.addWidget(
            self.display_debug_check, 0, Qt.AlignmentFlag.AlignBottom)
        used_left = (row_left + self.system_beeper_check.sizeHint().width()
                     + 6 + self.display_face_check.sizeHint().width()
                     + 6 + self.display_debug_check.sizeHint().width() + 6)
        checkbox_row.addSpacing(max(0, maxchannels_left - used_left))
        checkbox_row.addLayout(audio_block)
        checkbox_row.addStretch(1)
        general_grid.addLayout(checkbox_row, 2, 0)
        general_grid.setColumnStretch(0, 1)

        info_group = QGroupBox("Info")
        info_group.setStyleSheet(GROUP_BOX_STYLE)
        info_group.setLayout(info_grid)
        general_group = QGroupBox("General")
        general_group.setStyleSheet(GROUP_BOX_STYLE)
        general_group.setLayout(general_grid)

        left_buttons = QVBoxLayout()
        left_buttons.setSpacing(6)
        time_row = QHBoxLayout()
        time_row.setSpacing(6)
        date_block = QVBoxLayout()
        date_block.setSpacing(1)
        date_block.addWidget(QLabel("Device date:"))
        date_block.addWidget(self.system_date_edit)
        time_block = QVBoxLayout()
        time_block.setSpacing(1)
        time_block.addWidget(QLabel("Device time:"))
        time_block.addWidget(self.system_time_edit)
        time_row.addLayout(date_block)
        time_row.addLayout(time_block)
        sync_block = QVBoxLayout()
        sync_block.addStretch(1)
        sync_block.addWidget(self.system_sync_button)
        time_row.addLayout(sync_block, 1)
        left_buttons.addLayout(time_row)
        left_buttons.addWidget(self.system_channels_button)
        left_buttons.addWidget(self.system_ipc_upgrade_button)
        left_buttons.addWidget(self.system_reboot_button)
        self.system_qr_label = QLabel()
        self.system_qr_label.setFixedSize(210, 210)
        self.system_qr_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.system_qr_label.setStyleSheet(
            "background-color: white; border: 1px solid #BDBDBD;")
        self.system_qr_label.setVisible(False)
        left_buttons.addSpacing(8)
        left_buttons.addWidget(
            self.system_qr_label, 0, Qt.AlignmentFlag.AlignHCenter)
        left_buttons.addStretch(1)
        self.system_cloud_edit.textChanged.connect(self._update_cloud_qr)

        right_buttons = QGridLayout()
        right_buttons.setHorizontalSpacing(6)
        right_buttons.addWidget(self.system_import_button, 0, 0)
        right_buttons.addWidget(self.system_export_button, 1, 0)
        right_buttons.addWidget(self.system_reset_button, 2, 0)
        right_buttons.addWidget(self.system_logs_button, 3, 0)
        right_buttons.addWidget(self.system_erase_logs_button, 4, 0)
        right_buttons.addWidget(self.system_caps_button, 5, 0)
        right_buttons.addWidget(self.system_recovery_button, 6, 0)
        right_buttons.addWidget(self.system_dump_button, 7, 0)
        right_buttons.addWidget(self.system_open_dir_button, 8, 0)
        self.system_buttons_grid = right_buttons

        buttons_area = QHBoxLayout()
        buttons_area.setSpacing(6)
        buttons_area.addLayout(left_buttons, 1)
        buttons_area.addLayout(right_buttons, 0)

        system_layout = QVBoxLayout()
        system_layout.addWidget(info_group)
        system_layout.addWidget(general_group)
        system_layout.addLayout(buttons_area)
        system_layout.addStretch(1)
        system_panel = QWidget()
        system_panel.setLayout(system_layout)
        self.tabs.addTab(system_panel, "System")

        self.display_resolution_combo = QComboBox()
        self.display_resolution_combo.setEditable(True)
        self.display_resolution_combo.setMinimumContentsLength(16)
        self.display_resolution_combo.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToContents)
        self._display_video_out_config = {}
        self._display_gui_checks = {}
        self.display_window_alpha_spin = QSpinBox()
        self.display_window_alpha_spin.setRange(0, 255)
        self._display_gui_set_config = {}

        video_out_group = QGroupBox("Video out")
        video_out_group.setStyleSheet(GROUP_BOX_STYLE)
        video_out_layout = QHBoxLayout(video_out_group)
        video_out_layout.addWidget(QLabel("Resolution:"))
        video_out_layout.addWidget(self.display_resolution_combo)
        video_out_layout.addStretch(1)

        gui_group = QGroupBox("GUI set")
        gui_group.setStyleSheet(GROUP_BOX_STYLE)
        gui_grid = QGridLayout(gui_group)
        gui_grid.setHorizontalSpacing(6)
        gui_grid.setVerticalSpacing(3)
        for index, key in enumerate(GUI_SET_KEYS):
            check = QCheckBox(key)
            check.setEnabled(False)
            self._display_gui_checks[key] = check
            gui_grid.addWidget(check, index // 2, index % 2)
        alpha_row = QHBoxLayout()
        alpha_row.addWidget(QLabel("Window alpha:"))
        alpha_row.addWidget(self.display_window_alpha_spin)
        alpha_row.addStretch(1)
        gui_grid.addLayout(alpha_row, (len(GUI_SET_KEYS) + 1) // 2, 0, 1, 2)

        display_layout = QVBoxLayout()
        display_layout.addWidget(video_out_group)
        display_layout.addWidget(gui_group)
        display_layout.addStretch(1)
        display_panel = QWidget()
        display_panel.setLayout(display_layout)
        self.tabs.addTab(display_panel, "Display")

        self.encode_channel_combo = QComboBox()
        self.encode_channel_combo.currentIndexChanged.connect(self._encode_channel_changed)
        self.encode_widgets = {}
        self._build_encode_fields()
        self._encode_mode = None
        self._encode_configs = []
        self._encode_av_enc = None
        self._encode_av_entries = []
        self._encode_smart = []
        self._encode_ability = []
        self._encode_current = None
        self._encode_max_fps = 25
        self._encode_resolution_names = []
        self._encode_channel_names = []
        self._encode_channel_statuses = []

        encode_grid = QGridLayout()
        encode_grid.setHorizontalSpacing(8)
        encode_grid.setVerticalSpacing(3)
        encode_grid.addWidget(QLabel("Channel:"), 0, 0)
        encode_grid.addWidget(self.encode_channel_combo, 0, 1, 1, 2)
        self.encode_table_button = QPushButton("All channels")
        self.encode_table_button.clicked.connect(self._open_encode_table)
        self.encode_table_button.setEnabled(False)
        encode_grid.addWidget(self.encode_table_button, 0, 3)
        encode_grid.addWidget(QLabel("Main stream"), 1, 1)
        encode_grid.addWidget(QLabel("Substream"), 1, 2)
        encode_grid.setColumnStretch(1, 1)
        encode_grid.setColumnStretch(2, 1)
        row_labels = (("Compression", "codec"), ("Resolution", "res"), ("FPS", "fps"),
                      ("RC type", "rc"), ("Quality", "quality"), ("Bitrate", "bitrate"),
                      ("I-frame int", "gop"))
        row = 2
        for label, key in row_labels:
            encode_grid.addWidget(QLabel(label + ":"), row, 0)
            encode_grid.addWidget(self.encode_widgets["main"][key], row, 1)
            encode_grid.addWidget(self.encode_widgets["sub"][key], row, 2)
            row += 1
        encode_grid.addWidget(QLabel("Enable:"), row, 0)
        for prefix, column in (("main", 1), ("sub", 2)):
            box = QHBoxLayout()
            box.setSpacing(6)
            box.addWidget(self.encode_widgets[prefix]["video"])
            box.addWidget(self.encode_widgets[prefix]["audio"])
            box.addStretch(1)
            encode_grid.addLayout(box, row, column)
        row += 1
        encode_grid.addWidget(QLabel("Smart encode:"), row, 0)
        encode_grid.addWidget(self.encode_widgets["main"]["smart"], row, 1)
        encode_grid.addWidget(self.encode_widgets["sub"]["smart"], row, 2)
        encode_grid.setRowStretch(row + 1, 1)

        self.encode_summary_group = QGroupBox("Channels")
        self.encode_summary_group.setStyleSheet(GROUP_BOX_STYLE)
        self.encode_summary_grid = QGridLayout(self.encode_summary_group)
        self.encode_summary_grid.setContentsMargins(4, 4, 4, 4)
        self.encode_summary_grid.setHorizontalSpacing(10)
        self.encode_summary_grid.setVerticalSpacing(2)
        self.encode_summary_group.setVisible(False)

        self.encode_status_group = QGroupBox("Status")
        self.encode_status_group.setStyleSheet(GROUP_BOX_STYLE)
        self.encode_status_grid = QGridLayout(self.encode_status_group)
        self.encode_status_grid.setContentsMargins(4, 4, 4, 4)
        self.encode_status_grid.setHorizontalSpacing(10)
        self.encode_status_grid.setVerticalSpacing(2)
        self.encode_status_group.setVisible(False)

        encode_panel = QWidget()
        encode_layout = QVBoxLayout(encode_panel)
        encode_layout.setContentsMargins(4, 4, 4, 4)
        encode_layout.addLayout(encode_grid)
        encode_layout.addWidget(self.encode_summary_group)
        encode_layout.addWidget(self.encode_status_group)
        encode_layout.addStretch(1)
        self.tabs.addTab(encode_panel, "Encode")

        self.camera_channel_combo = QComboBox()
        self.camera_channel_combo.currentIndexChanged.connect(self._camera_channel_changed)
        self.camera_widgets = {}
        self.camera_ex_widgets = {}
        self._camera_configs = []
        self._camera_ex_configs = []
        self._white_light_configs = []
        self._camera_indexed = False
        self._camera_current = None
        self._camera_last_channel = 0
        self._camera_dirty = {}
        self._camera_initial = {}
        self._camera_initial_chn = None
        camera_grid = QGridLayout()
        camera_grid.setHorizontalSpacing(8)
        camera_grid.setVerticalSpacing(3)
        camera_grid.addWidget(QLabel("Channel:"), 0, 0)
        camera_grid.addWidget(self.camera_channel_combo, 0, 1, 1, 2)
        self.camera_table_button = QPushButton("All channels")
        self.camera_table_button.clicked.connect(self._open_camera_table)
        self.camera_table_button.setEnabled(False)
        camera_grid.addWidget(self.camera_table_button, 0, 3)
        camera_fields = (
            ("Day/Night", "DayNightColor", "combo",
             (("Starlight", 0), ("Color", 1), ("B&W", 2), ("HumanSense", 3),
              ("ColorSense", 4), ("SmartExir", 5), ("LicensePlate", 6))),
            ("White balance", "WhiteBalance", "combo",
             (("Auto", 0), ("Indoor", 1), ("Outdoor", 2))),
            ("BLC", "BLCMode", "combo",
             (("Close", 0), ("Open", 1))),
            ("Aperture", "ApertureMode", "combo", (("Close", 0), ("Open", 1))),
            ("Exposure level", "ExposureLevel", "spin", (0, 15)),
            ("Shutter", "EsShutter", "combo",
             (("None", 0), ("Low", 1), ("Mid", 2), ("High", 3))),
            ("Auto gain", "AutoGain", "check", None),
            ("Gain", "Gain", "spin", (0, 100)),
            ("Elec level", "ElecLevel", "spin", (0, 100)),
            ("AE sensitivity", "AeSensitivity", "spin", (1, 10)),
            ("Day NF level", "Day_nfLevel", "spin", (0, 5)),
            ("Night NF level", "Night_nfLevel", "spin", (0, 5)),
            ("IR-CUT mode", "IRCUTMode", "combo",
             (("Sync switch", 0), ("Auto switch", 1))),
            ("DNC threshold", "DncThr", "spin", (0, 100)),
        )
        for index, (label, key, kind, extra) in enumerate(camera_fields):
            column = (index % 2) * 2
            row = 1 + index // 2
            if kind == "combo":
                widget = QComboBox()
                for text, value in extra:
                    widget.addItem(text, value)
            elif kind == "spin":
                widget = QSpinBox()
                widget.setRange(extra[0], extra[1])
            else:
                widget = QCheckBox()
            self.camera_widgets[key] = widget
            camera_grid.addWidget(QLabel(label + ":"), row, column)
            camera_grid.addWidget(widget, row, column + 1)
        self.camera_widgets["DayNightColor"].setToolTip(
            "Day/Night switch Day or Night mode overrides this setting.")
        camera_grid.setColumnStretch(1, 1)
        camera_grid.setColumnStretch(3, 1)

        ex_row = 1 + (len(camera_fields) + 1) // 2
        automatic = QSpinBox()
        automatic.setRange(1, 5)
        automatic.setToolTip("Camera.ParamEx.AutomaticAdjustment")
        self.camera_ex_widgets["AutomaticAdjustment"] = automatic
        style = QComboBox()
        for text, value in (("Style 1", "typedefault"),
                            ("Style 2", "style1"),
                            ("Style 3", "style2")):
            style.addItem(text, value)
        style.setToolTip("Camera.ParamEx.Style")
        self.camera_ex_widgets["Style"] = style
        daynight_switch = QComboBox()
        for text, value in (("Auto change", 0), ("Day mode", 1),
                            ("Night mode", 2), ("Clock mode", 3)):
            daynight_switch.addItem(text, value)
        daynight_switch.setToolTip(
            "Camera.ParamEx.DayNightSwitch.SwitchMode")
        self.camera_ex_widgets["DayNightSwitch"] = daynight_switch
        camera_grid.addWidget(QLabel("DN adjustment:"), ex_row, 0)
        camera_grid.addWidget(automatic, ex_row, 1)
        camera_grid.addWidget(QLabel("Style:"), ex_row, 2)
        camera_grid.addWidget(style, ex_row, 3)

        dwdr = QCheckBox()
        dwdr.setToolTip("Camera.ParamEx.BroadTrends.AutoGain")
        self.camera_ex_widgets["DWDR"] = dwdr
        dwdr_gain = QSpinBox()
        dwdr_gain.setRange(0, 100)
        dwdr_gain.setToolTip("Camera.ParamEx.BroadTrends.Gain")
        self.camera_ex_widgets["DWDRGain"] = dwdr_gain
        dwdr_row = ex_row + 1
        dwdr_box = QWidget()
        dwdr_layout = QHBoxLayout(dwdr_box)
        dwdr_layout.setContentsMargins(0, 0, 0, 0)
        dwdr_layout.setSpacing(6)
        dwdr_layout.addWidget(dwdr)
        dwdr_layout.addWidget(QLabel("Strength:"))
        dwdr_layout.addWidget(dwdr_gain)
        dwdr_layout.addStretch(1)
        camera_grid.addWidget(QLabel("DWDR:"), dwdr_row, 0)
        camera_grid.addWidget(dwdr_box, dwdr_row, 1, 1, 3)
        switch_row = dwdr_row + 1
        camera_grid.addWidget(QLabel("Day/Night switch:"), switch_row, 0)
        camera_grid.addWidget(daynight_switch, switch_row, 1, 1, 3)
        camera_grid.setRowStretch(switch_row + 1, 1)

        image_layout = QHBoxLayout()
        for key, label in (("PictureFlip", "Flip"),
                           ("PictureMirror", "Mirror"),
                           ("IrcutSwap", "IR-CUT swap"),
                           ("RejectFlicker", "Reject flicker")):
            box = QCheckBox(label)
            self.camera_widgets[key] = box
            image_layout.addWidget(box)
        image_layout.addStretch(1)
        self.white_light_widgets = {}
        white_group = QGroupBox("White light")
        white_group.setStyleSheet(GROUP_BOX_STYLE)
        white_grid = QGridLayout(white_group)
        white_grid.setHorizontalSpacing(8)
        white_grid.setVerticalSpacing(3)
        white_fields = (
            ("Work mode", "WorkMode", "combo",
             (("Steady Mode", "KeepOpen"), ("Auto Mode", "Auto"),
              ("Timer Mode", "Timing"), ("Smart Mode", "Intelligent"),
              ("Atmosphere Light", "Atmosphere"), ("Music Mode", "Glint"),
              ("Off", "Close"))),
            ("Brightness", "Brightness", "spin", (0, 100)),
            ("Trigger level", "MoveTrigLevel", "spin", (0, 5)),
            ("Trigger duration", "MoveTrigDuration", "spin", (0, 120)),
            ("Period enable", "PeriodEnable", "check", None),
            ("Start hour", "StartHour", "spin", (0, 23)),
            ("Start minute", "StartMinute", "spin", (0, 59)),
            ("End hour", "EndHour", "spin", (0, 23)),
            ("End minute", "EndMinute", "spin", (0, 59)),
        )
        for index, (label, key, kind, extra) in enumerate(white_fields):
            column = (index % 2) * 2
            row = index // 2
            if kind == "combo":
                widget = QComboBox()
                for text, value in extra:
                    widget.addItem(text, value)
            elif kind == "spin":
                widget = QSpinBox()
                widget.setRange(extra[0], extra[1])
            else:
                widget = QCheckBox()
            self.white_light_widgets[key] = widget
            white_grid.addWidget(QLabel(label + ":"), row, column)
            white_grid.addWidget(widget, row, column + 1)
        white_grid.setColumnStretch(1, 1)
        white_grid.setColumnStretch(3, 1)

        camera_panel = QWidget()
        camera_layout = QVBoxLayout(camera_panel)
        camera_layout.setContentsMargins(4, 4, 4, 4)
        camera_layout.addLayout(camera_grid)
        camera_layout.addLayout(image_layout)
        camera_layout.addWidget(white_group)
        camera_layout.addStretch(1)
        self.tabs.addTab(camera_panel, "Camera")

        self.storage_table = QTableWidget(0, len(STORAGE_COLUMNS))
        self.storage_table.setHorizontalHeaderLabels(STORAGE_COLUMNS)
        install_copy_menu(self.storage_table)
        self.storage_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.storage_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.storage_table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.storage_table.setAlternatingRowColors(True)
        storage_header = self.storage_table.horizontalHeader()
        storage_header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        storage_header.setStretchLastSection(False)
        self.storage_table.verticalHeader().setVisible(False)
        self.storage_table.setMaximumHeight(
            self.storage_table.horizontalHeader().height()
            + self.storage_table.verticalHeader().defaultSectionSize() * 8
            + self.storage_table.frameWidth() * 2 + 2)
        self._storage_parts = []

        storage_buttons = QGridLayout()
        storage_buttons.setHorizontalSpacing(6)
        storage_actions = (
            ("Read/Write", lambda: self._storage_set_type("ReadWrite")),
            ("Read only", lambda: self._storage_set_type("ReadOnly")),
            ("Redundant", lambda: self._storage_set_type("Redundant")),
            ("Snapshot", lambda: self._storage_set_type("SnapShot")),
            ("Format", lambda: self._storage_action(
                "Clear", confirm="Format disk", label="Formatting disk on")),
            ("Recover", lambda: self._storage_action(
                "Recover", confirm="Recover disk", label="Recovering disk on")),
        )
        for index, (label, handler) in enumerate(storage_actions):
            button = QPushButton(label)
            button.clicked.connect(handler)
            storage_buttons.addWidget(button, index // 3, index % 3)
        storage_buttons.setColumnStretch(3, 1)

        storage_layout = QVBoxLayout()
        storage_layout.setContentsMargins(4, 4, 4, 4)
        storage_layout.addWidget(self.storage_table)
        storage_layout.addLayout(storage_buttons)
        storage_layout.addStretch(1)
        storage_panel = QWidget()
        storage_panel.setLayout(storage_layout)
        self.tabs.addTab(storage_panel, "Storage")

        def uart_combo(values):
            combo = QComboBox()
            for value in values:
                combo.addItem(str(value), value)
            return combo

        self.rs232_function_combo = QComboBox()
        self.rs232_baud_combo = uart_combo(SERIAL_BAUD_RATES)
        self.rs232_databits_combo = uart_combo(SERIAL_DATA_BITS)
        self.rs232_stopbits_combo = uart_combo(SERIAL_STOP_BITS)
        self.rs232_parity_combo = uart_combo(SERIAL_PARITY)
        rs232_group = QGroupBox("RS232")
        rs232_group.setStyleSheet(GROUP_BOX_STYLE)
        rs232_grid = QGridLayout(rs232_group)
        rs232_grid.setHorizontalSpacing(8)
        rs232_grid.setVerticalSpacing(3)
        rs232_fields = (("Function", self.rs232_function_combo),
                        ("Baud rate", self.rs232_baud_combo),
                        ("Data bits", self.rs232_databits_combo),
                        ("Stop bits", self.rs232_stopbits_combo),
                        ("Parity", self.rs232_parity_combo))
        for index, (label, widget) in enumerate(rs232_fields):
            column = (index % 2) * 2
            row = index // 2
            rs232_grid.addWidget(QLabel(label + ":"), row, column)
            rs232_grid.addWidget(widget, row, column + 1)
        rs232_grid.setColumnStretch(1, 1)
        rs232_grid.setColumnStretch(3, 1)

        self.ptz_channel_combo = QComboBox()
        self.ptz_channel_combo.currentIndexChanged.connect(self._ptz_channel_changed)
        self.ptz_protocol_combo = QComboBox()
        self.ptz_address_spin = QSpinBox()
        self.ptz_address_spin.setRange(0, 255)
        self.ptz_baud_combo = uart_combo(SERIAL_BAUD_RATES)
        self.ptz_databits_combo = uart_combo(SERIAL_DATA_BITS)
        self.ptz_stopbits_combo = uart_combo(SERIAL_STOP_BITS)
        self.ptz_parity_combo = uart_combo(SERIAL_PARITY)
        self._uart_comm = None
        self._uart_ptz = None
        self._uart_rs485 = None
        self._ptz_current = None

        self.ptz_control_channel_spin = QSpinBox()
        self.ptz_control_channel_spin.setRange(0, 255)
        self.ptz_control_step_spin = QSpinBox()
        self.ptz_control_step_spin.setRange(1, 10)
        self.ptz_control_step_spin.setValue(5)
        self.ptz_control_preset_spin = QSpinBox()
        self.ptz_control_preset_spin.setRange(1, 255)
        self.ptz_control_tour_spin = QSpinBox()
        self.ptz_control_tour_spin.setRange(1, 255)

        def ptz_hold_button(text, command, width=42):
            button = QPushButton(text)
            button.setFixedSize(width, 30)
            button.pressed.connect(
                lambda cmd=command: self._start_ptz_hold(cmd))
            button.released.connect(
                lambda cmd=command: self._stop_ptz_hold(cmd))
            return button

        ptz_control_group = QGroupBox("PTZ control")
        ptz_control_group.setStyleSheet(GROUP_BOX_STYLE)
        ptz_control_grid = QGridLayout(ptz_control_group)
        ptz_control_grid.setHorizontalSpacing(6)
        ptz_control_grid.setVerticalSpacing(3)
        ptz_control_grid.addWidget(QLabel("Channel:"), 0, 0)
        ptz_control_grid.addWidget(self.ptz_control_channel_spin, 0, 1)
        ptz_control_grid.addWidget(QLabel("Step:"), 0, 2)
        ptz_control_grid.addWidget(self.ptz_control_step_spin, 0, 3)

        direction_pad = QGridLayout()
        direction_pad.setSpacing(3)
        direction_tips = {
            "DirectionLeftUp": "Up-left",
            "DirectionUp": "Up",
            "DirectionRightUp": "Up-right",
            "DirectionLeft": "Left",
            "DirectionRight": "Right",
            "DirectionLeftDown": "Down-left",
            "DirectionDown": "Down",
            "DirectionRightDown": "Down-right",
        }
        for index, (label, command) in enumerate((
                ("UL", "DirectionLeftUp"), ("↑", "DirectionUp"),
                ("UR", "DirectionRightUp"), ("←", "DirectionLeft"),
                ("Menu", "Menu"), ("→", "DirectionRight"),
                ("DL", "DirectionLeftDown"), ("↓", "DirectionDown"),
                ("DR", "DirectionRightDown"))):
            if command == "Menu":
                button = QPushButton(label)
                button.setFixedSize(42, 30)
                button.setToolTip("Open PTZ menu")
                button.clicked.connect(
                    lambda _=False: self._ptz_control("Menu", pulse=True))
            else:
                button = ptz_hold_button(label, command)
                button.setToolTip(direction_tips[command])
            direction_pad.addWidget(button, index // 3, index % 3)
        ptz_control_grid.addLayout(direction_pad, 1, 0, 3, 2)

        motion_grid = QGridLayout()
        motion_grid.setSpacing(3)
        for index, (label, command) in enumerate((
                ("Zoom +", "ZoomTile"), ("Zoom -", "ZoomWide"),
                ("Focus +", "FocusNear"), ("Focus -", "FocusFar"),
                ("Iris +", "IrisLarge"), ("Iris -", "IrisSmall"))):
            motion_grid.addWidget(
                ptz_hold_button(label, command, 74),
                index // 2, index % 2)
        ptz_control_grid.addLayout(motion_grid, 1, 2, 3, 2)

        preset_row = QHBoxLayout()
        preset_row.setSpacing(4)
        preset_row.addWidget(QLabel("Preset:"))
        preset_row.addWidget(self.ptz_control_preset_spin)
        for label, command in (("Set", "SetPreset"),
                               ("Goto", "GotoPreset"),
                               ("Clear", "ClearPreset")):
            button = QPushButton(label)
            button.clicked.connect(
                lambda _=False, cmd=command:
                self._ptz_control(
                    cmd, preset=self.ptz_control_preset_spin.value(),
                    step=0))
            preset_row.addWidget(button)
        preset_row.addStretch(1)
        ptz_control_grid.addLayout(preset_row, 4, 0, 1, 4)

        tour_row = QHBoxLayout()
        tour_row.setSpacing(4)
        tour_row.addWidget(QLabel("Tour:"))
        tour_row.addWidget(self.ptz_control_tour_spin)
        for label, command in (("Start", "StartTour"),
                               ("Stop", "StopTour")):
            button = QPushButton(label)
            button.clicked.connect(
                lambda _=False, cmd=command:
                self._ptz_control(
                    cmd, preset=0, step=0,
                    tour=self.ptz_control_tour_spin.value()))
            tour_row.addWidget(button)
        tour_row.addStretch(1)
        ptz_control_grid.addLayout(tour_row, 5, 0, 1, 4)

        keyboard_group = QGroupBox("NETIP keyboard")
        keyboard_group.setStyleSheet(GROUP_BOX_STYLE)
        keyboard_grid = QGridLayout(keyboard_group)
        keyboard_grid.setSpacing(3)
        for index, (label, key) in enumerate((
                ("Menu", "Menu"), ("Info", "Info"), ("Esc", "Esc"),
                ("Func", "Func"), ("Shift", "Shift"), ("Up", "Up"),
                ("Left", "Left"), ("Down", "Down"), ("Right", "Right"))):
            button = QPushButton(label)
            button.setFixedSize(70, 30)
            button.clicked.connect(
                lambda _=False, value=key: self._netip_key(value))
            keyboard_grid.addWidget(button, index // 3, index % 3)

        ptz_group = QGroupBox("PTZ")
        ptz_group.setStyleSheet(GROUP_BOX_STYLE)
        ptz_grid = QGridLayout(ptz_group)
        ptz_grid.setHorizontalSpacing(8)
        ptz_grid.setVerticalSpacing(3)
        ptz_grid.addWidget(QLabel("Channel:"), 0, 0)
        ptz_grid.addWidget(self.ptz_channel_combo, 0, 1)
        ptz_fields = (("Protocol", self.ptz_protocol_combo),
                      ("Address", self.ptz_address_spin),
                      ("Baud rate", self.ptz_baud_combo),
                      ("Data bits", self.ptz_databits_combo),
                      ("Stop bits", self.ptz_stopbits_combo),
                      ("Parity", self.ptz_parity_combo))
        for index, (label, widget) in enumerate(ptz_fields):
            column = (index % 2) * 2
            row = 1 + index // 2
            ptz_grid.addWidget(QLabel(label + ":"), row, column)
            ptz_grid.addWidget(widget, row, column + 1)
        ptz_grid.setColumnStretch(1, 1)
        ptz_grid.setColumnStretch(3, 1)

        self.rs485_protocol_combo = QComboBox()
        self.rs485_address_spin = QSpinBox()
        self.rs485_address_spin.setRange(0, 255)
        self.rs485_baud_combo = uart_combo(SERIAL_BAUD_RATES)
        self.rs485_databits_combo = uart_combo(SERIAL_DATA_BITS)
        self.rs485_stopbits_combo = uart_combo(SERIAL_STOP_BITS)
        self.rs485_parity_combo = uart_combo(SERIAL_PARITY)
        rs485_group = QGroupBox("RS485")
        rs485_group.setStyleSheet(GROUP_BOX_STYLE)
        rs485_grid = QGridLayout(rs485_group)
        rs485_grid.setHorizontalSpacing(8)
        rs485_grid.setVerticalSpacing(3)
        rs485_fields = (("Protocol", self.rs485_protocol_combo),
                        ("Address", self.rs485_address_spin),
                        ("Baud rate", self.rs485_baud_combo),
                        ("Data bits", self.rs485_databits_combo),
                        ("Stop bits", self.rs485_stopbits_combo),
                        ("Parity", self.rs485_parity_combo))
        for index, (label, widget) in enumerate(rs485_fields):
            column = (index % 2) * 2
            row = index // 2
            rs485_grid.addWidget(QLabel(label + ":"), row, column)
            rs485_grid.addWidget(widget, row, column + 1)
        rs485_grid.setColumnStretch(1, 1)
        rs485_grid.setColumnStretch(3, 1)

        serial_layout = QVBoxLayout()
        serial_layout.setContentsMargins(4, 4, 4, 4)
        serial_layout.addWidget(ptz_control_group)
        serial_layout.addWidget(keyboard_group)
        serial_layout.addWidget(rs232_group)
        serial_layout.addWidget(ptz_group)
        serial_layout.addWidget(rs485_group)
        serial_layout.addStretch(1)
        serial_panel = QWidget()
        serial_panel.setLayout(serial_layout)
        self.tabs.addTab(serial_panel, "RS232/485/PTZ")

        self.users_table = QTableWidget(0, 3)
        self.users_table.setHorizontalHeaderLabels(("#", "Name", "Group"))
        install_copy_menu(self.users_table)
        self.users_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.users_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.users_table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.users_table.setAlternatingRowColors(True)
        users_header = self.users_table.horizontalHeader()
        users_header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        users_header.setStretchLastSection(True)
        self.users_table.verticalHeader().setVisible(False)
        self.users_table.setMaximumHeight(
            self.users_table.horizontalHeader().height()
            + self.users_table.verticalHeader().defaultSectionSize() * 8
            + self.users_table.frameWidth() * 2 + 2)

        self.groups_table = QTableWidget(0, 2)
        self.groups_table.setHorizontalHeaderLabels(("#", "Group"))
        install_copy_menu(self.groups_table)
        self.groups_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.groups_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.groups_table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.groups_table.setAlternatingRowColors(True)
        groups_header = self.groups_table.horizontalHeader()
        groups_header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        groups_header.setStretchLastSection(True)
        self.groups_table.verticalHeader().setVisible(False)
        self.groups_table.setMaximumHeight(
            self.groups_table.horizontalHeader().height()
            + self.groups_table.verticalHeader().defaultSectionSize() * 4
            + self.groups_table.frameWidth() * 2 + 2)

        self._users = []
        self._groups = []
        self._authorities = []
        users_buttons = QGridLayout()
        users_buttons.setHorizontalSpacing(6)
        users_buttons.setVerticalSpacing(3)
        users_actions = (
            ("Refresh", self._users_refresh),
            ("Add user", self._user_add),
            ("Modify user", self._user_modify),
            ("Delete user", self._user_delete),
            ("Modify PW", self._user_password),
        )
        for index, (label, handler) in enumerate(users_actions):
            button = QPushButton(label)
            button.setSizePolicy(
                QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            button.clicked.connect(handler)
            users_buttons.addWidget(button, index // 3, index % 3)
        for column in range(3):
            users_buttons.setColumnStretch(column, 1)
        groups_buttons = QGridLayout()
        groups_buttons.setHorizontalSpacing(6)
        groups_buttons.setVerticalSpacing(3)
        groups_actions = (
            ("Add group", self._group_add),
            ("Modify group", self._group_modify),
            ("Delete group", self._group_delete),
        )
        for index, (label, handler) in enumerate(groups_actions):
            button = QPushButton(label)
            button.setSizePolicy(
                QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            button.clicked.connect(handler)
            groups_buttons.addWidget(button, 0, index)
        for column in range(3):
            groups_buttons.setColumnStretch(column, 1)

        users_layout = QVBoxLayout()
        users_layout.setContentsMargins(4, 4, 4, 4)
        users_layout.addWidget(QLabel("Users:"))
        users_layout.addWidget(self.users_table)
        users_layout.addLayout(users_buttons)
        users_layout.addWidget(QLabel("Groups:"))
        users_layout.addWidget(self.groups_table)
        users_layout.addLayout(groups_buttons)
        users_layout.addStretch(1)
        users_panel = QWidget()
        users_panel.setLayout(users_layout)
        self.tabs.addTab(users_panel, "Users")
        self.tabs.addTab(settings_scroll, "Settings")

        self.save_button = QPushButton("Save")
        self.save_button.clicked.connect(self._save_current_tab)
        self.console_button = QPushButton("Console")
        self.console_button.clicked.connect(self._open_console)
        bottom_bar = QHBoxLayout()
        bottom_bar.addWidget(self.save_button)
        bottom_bar.addWidget(self.console_button)
        bottom_bar.addStretch(1)

        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.addWidget(self.tabs, 1)
        right_layout.addLayout(bottom_bar)

        right_panel.setFixedWidth(500)
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.addWidget(self.db_panel)
        splitter.addWidget(table_panel)
        splitter.addWidget(right_panel)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setStretchFactor(2, 0)
        splitter.setSizes([0, 900, 500])
        splitter.setHandleWidth(1)
        self.main_splitter = splitter
        self.db_panel.setVisible(False)

        layout = QVBoxLayout()
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(4)
        layout.addLayout(controls)
        layout.addWidget(splitter, 1)
        container = QWidget()
        container.setLayout(layout)
        self.setCentralWidget(container)

        self.db_handle = QToolButton(container)
        self.db_handle.setAutoRaise(True)
        self.db_handle.setFixedSize(12, 38)
        self.db_handle.setIconSize(QSize(9, 9))
        self.db_handle.setArrowType(Qt.ArrowType.RightArrow)
        self.db_handle.setToolTip(tr("Toggle database devices panel"))
        self.db_handle.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.db_handle.setCursor(Qt.CursorShape.PointingHandCursor)
        self.db_handle.clicked.connect(self._toggle_database_panel)
        self.db_handle.raise_()
        QTimer.singleShot(0, self._position_db_handle)

        self.status_bar = QStatusBar(self)
        self.setStatusBar(self.status_bar)
        self.status_bar.setSizeGripEnabled(False)
        self.video_status_label = QLabel("")
        self.video_status_label.setProperty("i18nDynamic", True)
        self.video_status_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse |
            Qt.TextInteractionFlag.TextSelectableByKeyboard)
        self.connection_label = QLabel(tr("Disconnected"))
        self.connection_label.setProperty(
            "_i18n_label_source", "Disconnected")
        self.connection_label.setProperty(
            "_i18n_label_last", tr("Disconnected"))
        self.connection_label.setStyleSheet(CONNECTION_RED_STYLE)
        self.fetch_label = QLabel("")
        self.fetch_label.setProperty("i18nDynamic", True)
        self.netip_cancel_button = QPushButton("Cancel")
        self.netip_cancel_button.setToolTip(
            "Cancel the current and queued NetIP operations.")
        self.netip_cancel_button.setFixedHeight(
            max(18, self.fetch_label.sizeHint().height()))
        self.netip_cancel_button.setSizePolicy(
            QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.netip_cancel_button.setVisible(False)
        self.netip_cancel_button.clicked.connect(self._cancel_system_actions)
        for label in (self.fetch_label, self.status_label, self.video_status_label):
            label.setSizePolicy(
                QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.connection_label.setFixedWidth(
            self.fontMetrics().horizontalAdvance("Connected: 255.255.255.255") + 12)

        def status_separator():
            line = QFrame()
            line.setFrameShape(QFrame.Shape.VLine)
            line.setFrameShadow(QFrame.Shadow.Sunken)
            return line

        self.middle_stack = QStackedWidget()
        self.middle_stack.addWidget(self.status_label)
        self.middle_stack.addWidget(self.video_status_label)
        self.middle_stack.setSizePolicy(
            QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)

        status_widget = QWidget()
        status_layout = QHBoxLayout(status_widget)
        status_layout.setContentsMargins(4, 0, 4, 0)
        status_layout.setSpacing(6)
        status_layout.addWidget(self.fetch_label, 4)
        status_layout.addWidget(self.netip_cancel_button)
        status_layout.addWidget(status_separator())
        status_layout.addWidget(self.middle_stack, 6)
        event_slot = QWidget()
        event_slot.setFixedWidth(120)
        event_slot_layout = QHBoxLayout(event_slot)
        event_slot_layout.setContentsMargins(0, 0, 0, 0)
        event_slot_layout.setSpacing(0)
        event_slot_layout.addStretch(1)
        self.event_status_label = QLabel("")
        self.event_status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.event_status_label.setMaximumWidth(120)
        self.event_status_label.setSizePolicy(
            QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Preferred)
        self.event_status_label.setVisible(False)
        event_slot_layout.addWidget(self.event_status_label)
        status_layout.addWidget(event_slot)
        status_layout.addWidget(status_separator())
        status_layout.addWidget(self.connection_label)
        self.status_bar.addPermanentWidget(status_widget, 1)
        self.video_panel.status_changed.connect(self._on_video_status)
        self.video_panel.notice.connect(self._message)
        self.video_panel.lost.connect(self._on_video_lost)
        self.video_panel.event_status.connect(self._on_video_event)
        self.tabs.currentChanged.connect(self._on_tab_changed)
        self.tabs.currentChanged.connect(self._on_settings_tab)
        self._disable_device_tabs()
        load_private_extension(self)
        retranslate_widgets(self)
        self._update_language_combo_labels()
        self._fit_system_buttons()
        self._restore_database_panel_state()
        # Keep the original comfortable window height on large screens, but
        # allow the tab contents to scroll when the screen is smaller.
        self._natural_min_height = self.minimumSizeHint().height()
        self._make_device_tabs_scrollable()
        self._fit_window_to_screen()

    def _scrollable_tab(self, panel):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        scroll.verticalScrollBar().setStyleSheet(THIN_SCROLLBAR_STYLE)
        scroll.setWidget(panel)
        return scroll

    def _make_device_tabs_scrollable(self):
        if getattr(self, "_device_tabs_scrollable", False):
            return
        self._device_tabs_scrollable = True
        entries = []
        for index in range(self.tabs.count()):
            panel = self.tabs.widget(index)
            if panel is getattr(self, "_settings_scroll", None):
                continue
            if panel.property("xm_tab_no_scroll"):
                continue
            entries.append((index, panel, self.tabs.tabText(index)))
        if not entries:
            return
        current = self.tabs.currentIndex()
        self.tabs.blockSignals(True)
        try:
            for index, _panel, _title in reversed(entries):
                self.tabs.removeTab(index)
            for offset, (_index, panel, title) in enumerate(entries):
                self.tabs.insertTab(offset, self._scrollable_tab(panel), title)
            if current >= 0:
                self.tabs.setCurrentIndex(
                    min(current, self.tabs.count() - 1))
        finally:
            self.tabs.blockSignals(False)

    def _available_screen_height(self):
        screen = self.screen() or QApplication.primaryScreen()
        if screen is None:
            return 0
        return screen.availableGeometry().height()

    def _fit_window_to_screen(self):
        # Use the wrapped-tab minimum width, but leave the height unconstrained
        # until the layout is shown so the window can be manually downsized.
        hint = self.minimumSizeHint()
        self.setMinimumSize(hint.width(), 200)
        natural = getattr(
            self, "_natural_min_height",
            self.minimumSizeHint().height())
        available = self._available_screen_height()
        if available:
            natural = min(natural, max(480, available - 40))
        width = max(self.width(), self.minimumWidth())
        self.resize(width, max(200, natural))

    def showEvent(self, event):
        super().showEvent(event)
        QTimer.singleShot(0, self._position_db_handle)
        QTimer.singleShot(0, self._sync_minimum_size)

    def _position_db_handle(self):
        if not hasattr(self, "db_handle"):
            return
        splitter = getattr(self, "main_splitter", None)
        container = self.centralWidget()
        if splitter is None or container is None:
            return
        rect = splitter.geometry()
        y = rect.top() + max(0, (rect.height() - self.db_handle.height()) // 2)
        self.db_handle.move(0, y)
        self.db_handle.raise_()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._position_db_handle()
        if hasattr(self, "filter_table"):
            QTimer.singleShot(0, self._sync_filter_columns)

    @staticmethod
    def _message_is_error(text):
        lower = str(text or "").casefold()
        if not lower:
            return False
        lower = re.sub(r"\b0\s+(?:failed|errors?)\b", "", lower)
        hints = (
            "error", "failed", "failure", "cannot ", "can't ", "invalid ",
            "unreachable", "refused", "timed out", "timeout", "no response",
            "not available", "denied", "not connected", "lost",
        )
        return any(hint in lower for hint in hints)

    def _set_fetch_text(self, text):
        self.fetch_label.setText(tr(text))
        self.fetch_label.setStyleSheet(
            STATUS_ERROR_STYLE if self._message_is_error(text) else "")

    def _message(self, text):
        self._set_fetch_text(text)

    def _on_video_status(self, text):
        self.video_status_label.setText(text)
        if text:
            self.middle_stack.setCurrentWidget(self.video_status_label)

    def _on_video_event(self, text, color):
        label = getattr(self, "event_status_label", None)
        if label is None:
            return
        text = str(text or "")
        if not text:
            label.clear()
            label.setStyleSheet("")
            label.setVisible(False)
            return
        label.setText(text)
        label.setStyleSheet(
            "background-color: %s; color: white; border-radius: 3px;"
            " padding: 1px 6px; font-weight: bold;"
            % (color or "#455A64"))
        label.setVisible(True)

    def _refresh_status_text(self):
        count = self.model.rowCount()
        base = (self._status_text if self._thread is not None
                and self._thread.isRunning() else self._idle_text)
        return "%s — %d %s" % (tr(base), count, tr("device(s)"))

    def _set_status(self, text):
        self._status_text = text
        self.status_label.setText(self._refresh_status_text())

    @staticmethod
    def _settings_flag(value):
        if isinstance(value, bool):
            return value
        return str(value or "").strip().lower() in (
            "1", "true", "yes", "on")

    def _refresh_main_layout(self):
        self.main_splitter.updateGeometry()
        container = self.centralWidget()
        layout = container.layout() if container is not None else None
        if layout is not None:
            layout.invalidate()
            layout.activate()

    def _restore_database_panel_state(self):
        settings = QSettings("xmdm3", "xmdms")
        visible = self._settings_flag(
            settings.value(DB_PANEL_VISIBLE_KEY, False))
        try:
            width = int(settings.value(DB_PANEL_WIDTH_KEY, 0) or 0)
        except (TypeError, ValueError):
            width = 0
        if width < 270:
            width = 300
        self._db_panel_width = min(600, width)
        self._db_panel_open = visible
        self._db_panel_shift = self._db_panel_width if visible else 0
        self.db_handle.setArrowType(
            Qt.ArrowType.RightArrow if visible else Qt.ArrowType.LeftArrow)
        if visible:
            sizes = self.main_splitter.sizes()
            total = sum(sizes) if sum(sizes) > 0 else 1600
            middle = sizes[1] if len(sizes) >= 3 else max(320, total - 470)
            base_width = max(
                self.width(), self.minimumSizeHint().width())
            self.db_panel.setVisible(True)
            self._refresh_main_layout()
            self._sync_minimum_size()
            self.main_splitter.setSizes([
                self._db_panel_width, max(320, middle), 470])
            if not self.isMaximized() and not self.isFullScreen():
                self.resize(
                    max(self.minimumWidth(),
                        base_width + self._db_panel_width),
                    self.height())
            QTimer.singleShot(0, self.db_panel.ensure_loaded)
        else:
            self.db_panel.setVisible(False)

    def _save_database_panel_state(self):
        if not hasattr(self, "db_panel"):
            return
        settings = QSettings("xmdm3", "xmdms")
        settings.setValue(DB_PANEL_VISIBLE_KEY, self._db_panel_open)
        sizes = self.main_splitter.sizes()
        if self._db_panel_open and sizes and sizes[0] >= 240:
            settings.setValue(DB_PANEL_WIDTH_KEY, int(sizes[0]))
        else:
            settings.setValue(
                DB_PANEL_WIDTH_KEY, int(self._db_panel_width))
        settings.sync()

    def _toggle_database_panel(self):
        self._set_database_panel_visible(not self._db_panel_open)

    def _set_database_panel_visible(self, visible):
        visible = bool(visible)
        if visible == self._db_panel_open:
            if visible:
                self.db_panel.ensure_loaded()
            return
        self._db_panel_open = visible
        settings = QSettings("xmdm3", "xmdms")
        if visible:
            sizes = self.main_splitter.sizes()
            total = sum(sizes) if sum(sizes) > 0 else 1600
            middle = sizes[1] if len(sizes) >= 3 else max(320, total - 470)
            try:
                saved_width = int(
                    settings.value(DB_PANEL_WIDTH_KEY, 0) or 0)
            except (TypeError, ValueError):
                saved_width = 0
            if not 270 <= saved_width <= 600:
                saved_width = 300
            self._db_panel_width = saved_width
            self._db_panel_shift = 0
            if not self.isMaximized() and not self.isFullScreen():
                before = self.geometry()
                self._db_panel_shift = saved_width
                self.setGeometry(
                    before.x() - saved_width, before.y(),
                    before.width() + saved_width, before.height())
            self.db_panel.setVisible(True)
            self._refresh_main_layout()
            self._sync_minimum_size()
            self.main_splitter.setSizes([
                saved_width, max(320, middle), 470])
            self.db_panel.ensure_loaded()
        else:
            sizes = self.main_splitter.sizes()
            left = sizes[0] if sizes and sizes[0] >= 240 else self._db_panel_width
            self._db_panel_width = left
            self.db_panel.setVisible(False)
            self._refresh_main_layout()
            self._sync_minimum_size()
            if not self.isMaximized() and not self.isFullScreen():
                before = self.geometry()
                new_x = before.x()
                if self._db_panel_shift > 0:
                    new_x += left
                self.setGeometry(
                    new_x, before.y(),
                    max(self.minimumWidth(), before.width() - left),
                    before.height())
            self._db_panel_shift = 0
        self.db_handle.setArrowType(
            Qt.ArrowType.RightArrow if visible else Qt.ArrowType.LeftArrow)
        self._position_db_handle()
        settings.setValue(DB_PANEL_VISIBLE_KEY, visible)
        settings.sync()

    def _sync_minimum_size(self):
        hint = self.minimumSizeHint()
        self.setMinimumSize(hint.width(), hint.height())

    def _play_database_channel(self, device, channel, stream="Main"):
        if not isinstance(device, dict):
            return
        try:
            channel = int(channel)
        except (TypeError, ValueError):
            return
        stream = "Sub" if str(stream).lower() == "sub" else "Main"
        if channel < 1 or not VideoPanel.available():
            self._message("No video decoder is available.")
            return
        if self.video_panel.is_active():
            self._stop_video()
        self.model.upsert(device)
        identity = DeviceTableModel.identity(device)
        row = next(
            (index for index in range(self.model.rowCount())
             if DeviceTableModel.identity(self.model.device_at(index))
             == identity), -1)
        if row >= 0:
            self.table.selectRow(row)
            device = self.model.device_at(row) or device
        self._set_channel_count(max(channel, self._channel_count))
        index = self.channel_combo.findData(channel)
        if index >= 0:
            self.channel_combo.blockSignals(True)
            self.channel_combo.setCurrentIndex(index)
            self.channel_combo.blockSignals(False)
        if stream == "Sub":
            self.stream_sub_radio.setChecked(True)
        else:
            self.stream_main_radio.setChecked(True)
        username, password = self._device_credentials(device)
        self._stop_session()
        started = self.video_panel.start(
            device, username, password, stream=stream,
            channel=channel - 1)
        if not started:
            self._sync_session_monitor()
            return
        self._video_device = device
        self._video_credentials = (username, password)
        self.table_stack.setCurrentWidget(self.video_panel)
        self._sync_session_monitor()
        self.video_button.setText("STOP VIDEO")
        self.middle_stack.setCurrentWidget(self.video_status_label)
        label = device.get("cloud_id") or device.get("ip") or "device"
        self._message("NETIP video: %s %s channel %d" % (
            label, stream, channel))

    def _disconnect_database_device(self, device):
        if not isinstance(device, dict):
            return
        identity = DeviceTableModel.identity(device)
        if self._connected_identity == identity:
            self._disconnect_device()
        else:
            self._message("Device is not connected.")

    def _connect_database_device(self, device):
        if not isinstance(device, dict):
            return
        host = str(
            device.get("ip") or device.get("cloud_id") or "").strip()
        if not host:
            self._message("Database device has no host.")
            return
        identity = DeviceTableModel.identity(device)
        if self._connected_identity == identity:
            self._disconnect_device()
            return
        self.db_panel.begin_connect(identity)
        self.model.upsert(device)
        row = next(
            (index for index in range(self.model.rowCount())
             if DeviceTableModel.identity(self.model.device_at(index))
             == identity), -1)
        if row < 0:
            return
        self.table.selectRow(row)
        if self._connected_identity == identity:
            payload = (self._fetched_payload
                       if self._fetched_identity == identity else None)
            if payload is not None:
                self._on_system_fetched(payload, quiet=True)
                if "channel_titles" in payload:
                    return
            self._request_fetch({"system", "channel_titles"})
            return
        self._connect_device(self.model.index(row, 0))

    def _toggle_search(self, checked):
        source = "Stop" if checked else "Search"
        self.search_button.setProperty("_i18n_button_source", source)
        self.search_button.setProperty("_i18n_button_last", tr(source))
        self.search_button.setText(tr(source))
        self.interface_combo.setEnabled(not checked)
        if checked:
            self._start_search()
        else:
            self._stop_search()

    def _start_search(self):
        interface = self.interface_combo.currentData()
        if not isinstance(interface, dict):
            return
        thread = DiscoveryThread(
            interface["ip"], interface["broadcast"],
            duration=self.settings_timeout_spin.value(),
            min_probes=self.settings_attempts_spin.value(), parent=self)
        thread.device_found.connect(self._on_device_found)
        thread.status_changed.connect(self._set_status)
        thread.failed.connect(self._on_search_failed)
        thread.finished.connect(self._on_search_finished)
        self._thread = thread
        self._search_seen = set()
        self._search_devices = {}
        self._search_error = False
        self._set_status("Searching")
        thread.start()

    def _on_search_failed(self, text):
        self._search_error = True
        self._on_failed(text)

    def _on_search_finished(self):
        thread = self.sender()
        if thread is not self._thread:
            return
        self._thread = None
        thread.deleteLater()
        if self.search_button.isChecked():
            self.search_button.setChecked(False)
        removed = 0 if self._search_error else self._prune_missing_devices()
        self._idle_text = ("Search finished — removed %d device(s)" % removed
                           if removed else "Search finished")
        self.status_label.setText(self._refresh_status_text())

    def _device_replaced_at_ip(self, device):
        """True when another (different MAC) device answered on this IP."""
        ip = str(device.get("ip") or "").strip()
        if not ip:
            return False
        mac = str(device.get("mac") or "").strip().lower()
        for seen in self._search_devices.values():
            if str(seen.get("ip") or "").strip() != ip:
                continue
            seen_mac = str(seen.get("mac") or "").strip().lower()
            if mac and seen_mac and seen_mac != mac:
                return True
        return False

    def _prune_missing_devices(self):
        """Drop broadcast devices that did not answer the last search."""
        removed = 0
        for row in range(self.model.rowCount() - 1, -1, -1):
            device = self.model.device_at(row)
            if not isinstance(device, dict) or device.get("manual"):
                continue
            identity = DeviceTableModel.identity(device)
            if identity in self._search_seen:
                continue
            if identity == self._connected_identity:
                if not self._device_replaced_at_ip(device):
                    continue
                self._drop_connection()
            self.model.remove_device(row)
            removed += 1
        return removed

    def _stop_search(self):
        thread = self._thread
        self._thread = None
        if thread is not None:
            thread.stop()
            thread.wait(3000)
            thread.deleteLater()
        self._idle_text = "Stopped"
        if self.search_button.isChecked():
            self.search_button.setChecked(False)
        self.status_label.setText(self._refresh_status_text())

    def _pause_search(self):
        thread = self._thread
        self._thread = None
        if thread is not None:
            thread.stop()
            thread.wait(3000)
            thread.deleteLater()
            self._paused = True
        self.status_label.setText(self._refresh_status_text())

    def _resume_search(self):
        if self._paused:
            self._paused = False
            if self.search_button.isChecked():
                self._start_search()

    def _on_device_found(self, device):
        if isinstance(device, dict):
            identity = DeviceTableModel.identity(device)
            self._search_seen.add(identity)
            self._search_devices[identity] = device
        self.model.upsert(device)
        self.status_label.setText(self._refresh_status_text())

    def _wifi_scan(self):
        device = self._system_target()
        if not isinstance(device, dict):
            self._message("No device selected — pick a table row first.")
            return
        self._start_system_action(
            "wifi_scan", device=device, label="Scanning Wi-Fi on",
            on_fetched=self._on_wifi_scan)

    def _on_wifi_scan(self, payload):
        reply = payload.get("wifi_scan") if isinstance(payload, dict) else None
        info = reply.get("WifiAP") if isinstance(reply, dict) else None
        if isinstance(info, dict):
            entries = info.get("WifiAP")
        elif isinstance(info, list):
            entries = info
        else:
            entries = None
        if not isinstance(entries, list):
            self._message("Wi-Fi scan returned no networks.")
            return
        combo = self.network_wifi_ssid_edit
        current = combo.currentText()
        combo.blockSignals(True)
        combo.clear()
        count = 0
        for entry in entries:
            if not isinstance(entry, dict):
                continue
            ssid = str(entry.get("SSID") or "").strip()
            if not ssid:
                continue
            combo.addItem(ssid)
            index = combo.count() - 1
            combo.setItemData(index, entry, Qt.ItemDataRole.UserRole)
            combo.setItemData(
                index,
                "Signal: %s | Sec: %s | Enc: %s" % (
                    entry.get("RSSI") or "?",
                    entry.get("Auth") or "?",
                    entry.get("EncrypType") or "?"),
                Qt.ItemDataRole.ToolTipRole)
            count += 1
        if current and combo.findText(current) < 0:
            combo.addItem(current)
        combo.setCurrentText(current)
        combo.blockSignals(False)
        self._message("Wi-Fi scan: %d network(s)" % count)

    @staticmethod
    def _select_combo_text(combo, value):
        text = str(value or "").strip()
        if not text:
            return
        for index in range(combo.count()):
            if combo.itemText(index).casefold() == text.casefold():
                combo.setCurrentIndex(index)
                return
        combo.addItem(text)
        combo.setCurrentIndex(combo.count() - 1)

    def _wifi_ssid_activated(self, index):
        entry = self.network_wifi_ssid_edit.itemData(
            index, Qt.ItemDataRole.UserRole)
        if not isinstance(entry, dict):
            return
        self._select_combo_text(
            self.network_wifi_auth_combo, entry.get("Auth"))
        self._select_combo_text(
            self.network_wifi_encrypt_combo, entry.get("EncrypType"))
        self._select_combo_text(
            self.network_wifi_nettype_combo, entry.get("NetType"))
        ssid = self.network_wifi_ssid_edit.itemText(index)
        self._message("Wi-Fi %s: %s / %s" % (
            ssid, entry.get("Auth") or "?", entry.get("EncrypType") or "?"))

    @staticmethod
    def _gateway_for_subnet(ip, mask, gateway):
        """Move the gateway network bits to match a new IP/subnet."""
        try:
            ip_value = int(ipaddress.IPv4Address(str(ip or "").strip()))
            mask_value = int(ipaddress.IPv4Address(str(mask or "").strip()))
            gateway_value = int(
                ipaddress.IPv4Address(str(gateway or "").strip()))
        except (ipaddress.AddressValueError, ValueError):
            return ""
        host_mask = ~mask_value & 0xFFFFFFFF
        value = (gateway_value & host_mask) | (ip_value & mask_value)
        return str(ipaddress.IPv4Address(value))

    @classmethod
    def _gateway_in_subnet(cls, ip, mask, gateway):
        try:
            ip_value = int(ipaddress.IPv4Address(str(ip or "").strip()))
            mask_value = int(ipaddress.IPv4Address(str(mask or "").strip()))
            gateway_value = int(
                ipaddress.IPv4Address(str(gateway or "").strip()))
        except (ipaddress.AddressValueError, ValueError):
            return False
        return (ip_value & mask_value) == (gateway_value & mask_value)

    def _reset_gateway_helper(self):
        self._gateway_manual = not self._gateway_in_subnet(
            self.network_address_edit.value(),
            self.network_submask_edit.value(),
            self.network_gateway_edit.value())

    def _network_ip_changed(self):
        if self._gateway_manual:
            return
        gateway = self._gateway_for_subnet(
            self.network_address_edit.value(),
            self.network_submask_edit.value(),
            self.network_gateway_edit.value())
        if gateway and gateway != self.network_gateway_edit.value():
            self.network_gateway_edit.setValue(gateway)

    def _network_mask_changed(self):
        if self._gateway_manual:
            return
        self._network_ip_changed()

    def _network_gateway_changed(self):
        self._gateway_manual = True

    def _set_default_ip(self):
        self.network_address_edit.setValue("192.168.1.10")
        self.network_submask_edit.setValue("255.255.255.0")
        self.network_gateway_edit.setValue("192.168.1.1")
        self._reset_gateway_helper()

    def _set_default_dns(self):
        self.network_dns1_edit.setValue("77.88.8.8")
        self.network_dns2_edit.setValue("1.1.1.1")

    def _fill_network_fields(self, device):
        if not isinstance(device, dict):
            return
        raw = device.get("raw") or {}
        self.network_name_edit.setText(str(raw.get("HostName") or device.get("host_name") or ""))
        self.network_address_edit.setValue(device.get("ip") or "")
        self.network_submask_edit.setValue(device.get("subnet") or "")
        self.network_gateway_edit.setValue(device.get("gateway") or "")
        self._reset_gateway_helper()
        self.network_dns1_edit.setValue(format_ipv4(raw.get("DNS1") or raw.get("Dns1")))
        self.network_dns2_edit.setValue(format_ipv4(raw.get("DNS2") or raw.get("Dns2")))
        self.network_adaptive_check.setChecked(bool(raw.get("IPAdaptive")))
        self.network_dhcp_check.setChecked(bool(raw.get("Enable")))
        self.network_http_edit.setText(str(device.get("http_port") or 80))
        self.network_tcp_edit.setText(str(device.get("tcp_port") or 34567))

    def _fill_network_from_fetch(self, common, dhcp, adaptive, dns,
                                 smartnet=None, general=None, wifi=None, rtsp=None,
                                 upgrade=None, upnp=None, onvif_pwd=None, pms=None,
                                 ntp=None, pubcfg=None, caps=None, force_dhcp=None,
                                 disable_xm_server=None, nat=None, ability=None,
                                 oemcfg=None):
        if isinstance(common, dict) and common:
            self.network_name_edit.setText(str(common.get("HostName") or ""))
            self.network_address_edit.setValue(format_ipv4(common.get("HostIP")))
            self.network_submask_edit.setValue(format_ipv4(common.get("Submask")))
            self.network_gateway_edit.setValue(
                format_ipv4(common.get("GateWay") or common.get("Gateway")))
            try:
                self.network_http_edit.setText(str(common.get("HttpPort") or 80))
            except (TypeError, ValueError):
                pass
            try:
                self.network_tcp_edit.setText(str(common.get("TCPPort") or 34567))
            except (TypeError, ValueError):
                pass
            transfer = str(common.get("TransferPlan") or "")
            if transfer:
                if self.network_transfer_combo.findText(transfer) < 0:
                    self.network_transfer_combo.addItem(transfer)
                self.network_transfer_combo.setCurrentText(transfer)
            self.network_hsdownload_check.setChecked(bool(common.get("UseHSDownLoad")))
            self._reset_gateway_helper()
        if isinstance(dns, dict) and dns:
            self.network_dns1_edit.setValue(format_ipv4(
                dns.get("Address") or dns.get("DNS1") or dns.get("Dns1")))
            self.network_dns2_edit.setValue(format_ipv4(
                dns.get("SpareAddress") or dns.get("DNS2") or dns.get("Dns2")))
        if isinstance(dhcp, list):
            self._network_dhcp_config = dhcp
            entry = next(
                (item for item in dhcp if isinstance(item, dict) and item.get("Enable")),
                next((item for item in dhcp if isinstance(item, dict)), {}))
            self.network_dhcp_check.setChecked(bool(entry.get("Enable")))
        elif isinstance(dhcp, dict):
            self._network_dhcp_config = [dhcp]
            self.network_dhcp_check.setChecked(bool(dhcp.get("Enable")))
        if isinstance(adaptive, dict):
            self.network_adaptive_check.setChecked(bool(adaptive.get("IPAdaptive")))
        project = general.get("ProjectMode") if isinstance(general, dict) else None
        if isinstance(project, dict):
            project = project.get("Enable")
        if project is not None:
            self.network_smartnet_check.setChecked(not bool(project))
        if isinstance(smartnet, dict):
            self.network_smartnet_auto_check.setChecked(bool(smartnet.get("Enable")))
            self.network_smartnet_change_ip_check.setChecked(bool(smartnet.get("bChangeIP")))
        if isinstance(rtsp, dict) and rtsp:
            self._network_rtsp_config = rtsp
            server = rtsp.get("Server") if isinstance(rtsp.get("Server"), dict) else {}
            try:
                self.network_rtsp_edit.setText(str(server.get("Port") or 554))
            except (TypeError, ValueError):
                pass
        if isinstance(upgrade, dict) and upgrade:
            self._network_upgrade_config = upgrade
            self.upgrade_group.setChecked(bool(upgrade.get("Enable")))
            self.network_upgrade_server_edit.setText(str(upgrade.get("ServerAddr") or ""))
            try:
                self.network_upgrade_port_edit.setText(str(upgrade.get("ServerPort") or 8083))
            except (TypeError, ValueError):
                pass
            self.network_upgrade_autocheck_check.setChecked(bool(upgrade.get("AutoCheck")))
            self.network_upgrade_autoimp_check.setChecked(bool(upgrade.get("AutoUpgradeImp")))
            self.network_upgrade_ignore_all_check.setChecked(bool(upgrade.get("IgnoreAllVersion")))
            self.network_upgrade_ignore_time_check.setChecked(bool(upgrade.get("IgnoreCurTime")))
            self.network_upgrade_ignore_version_check.setChecked(bool(upgrade.get("IgnoreCurVersion")))
            self.network_upgrade_just_imp_check.setChecked(bool(upgrade.get("JustImpVersion")))
        if isinstance(upnp, dict) and upnp:
            self._network_upnp_config = upnp
            self.network_upnp_check.setChecked(bool(upnp.get("Enable")))
        if isinstance(onvif_pwd, dict) and onvif_pwd:
            self._network_onvif_pwd_config = onvif_pwd
            self.network_onvif_pwd_check.setChecked(bool(onvif_pwd.get("Enable")))
        if isinstance(pms, dict) and pms:
            self._network_pms_config = pms
            self.network_pms_check.setChecked(bool(pms.get("Enable")))
        if isinstance(ntp, dict) and ntp:
            self._network_ntp_config = ntp
            self.ntp_group.setChecked(bool(ntp.get("Enable")))
            server = ntp.get("Server") if isinstance(ntp.get("Server"), dict) else {}
            manual = ntp.get("TimeZone") == 13
            self.network_ntp_manual_radio.setChecked(manual)
            self.network_ntp_auto_radio.setChecked(not manual)
            self.network_ntp_server_edit.setEnabled(manual)
            self.network_ntp_server_edit.setText(str(server.get("Name") or ""))
            try:
                self.network_ntp_period_edit.setText(str(ntp.get("UpdatePeriod") or 60))
            except (TypeError, ValueError):
                pass
        if isinstance(pubcfg, dict) and pubcfg:
            self.network_pubcfg_edit.setText(str(pubcfg.get("NetPub-Cfg") or ""))
        if isinstance(caps, dict) and caps:
            self.network_caps_edit.setText(str(caps.get("NetCaps") or ""))
        if isinstance(force_dhcp, dict) and force_dhcp:
            self.network_force_dhcp_check.setChecked(bool(force_dhcp.get("Enable")))
        for check in self._disable_conn_checks.values():
            check.setEnabled(False)
            check.setChecked(False)
        self._network_disable_conn_config = {}
        if isinstance(disable_xm_server, dict) and "Ret" not in disable_xm_server:
            self._network_disable_conn_config = disable_xm_server
            for key, value in disable_xm_server.items():
                if key in ("Name", "Ret", "SessionID"):
                    continue
                check = self._disable_conn_checks.get(key)
                if check is None:
                    check = QCheckBox(key)
                    self.network_disable_conn_layout.insertWidget(
                        self.network_disable_conn_layout.count() - 1, check)
                    self._disable_conn_checks[key] = check
                if isinstance(value, str):
                    check.setChecked(value.strip().lower() in ("true", "1", "yes"))
                else:
                    check.setChecked(bool(value))
                check.setEnabled(True)
        if isinstance(ability, dict) and ability:
            self._network_ability_config = ability
            self.network_vnic_check.setChecked(bool(ability.get("VNICFunctionEnable")))
        if isinstance(oemcfg, dict) and oemcfg:
            self._network_oemcfg_config = oemcfg
            try:
                self.network_onvif_edit.setText(str(oemcfg.get("Port") or 8899))
            except (TypeError, ValueError):
                pass
        if isinstance(nat, dict) and nat:
            self._network_nat_config = nat
            self.nat_group.setChecked(bool(nat.get("NatEnable")))
            self.network_nat_addr_edit.setText(str(nat.get("Addr") or ""))
            self.network_nat_dns1_edit.setValue(format_ipv4(nat.get("DnsServer1")))
            self.network_nat_dns2_edit.setValue(format_ipv4(nat.get("DnsServer2")))
            self.network_nat_port_edit.setText(str(nat.get("Port") or 8000))
            self.network_nat_mtu_edit.setText(str(nat.get("XMeyeMTU") or 1280))
        if isinstance(wifi, dict) and wifi:
            self._network_wifi_config = wifi
            self.wifi_group.setChecked(bool(wifi.get("Enable")))
            self.network_wifi_ssid_edit.setCurrentText(str(wifi.get("SSID") or ""))
            self.network_wifi_password_edit.setText(str(wifi.get("Keys") or ""))
            auth = str(wifi.get("Auth") or "OPEN")
            if self.network_wifi_auth_combo.findText(auth) < 0:
                self.network_wifi_auth_combo.addItem(auth)
            self.network_wifi_auth_combo.setCurrentText(auth)
            encrypt = str(wifi.get("EncrypType") or "NONE")
            if self.network_wifi_encrypt_combo.findText(encrypt) < 0:
                self.network_wifi_encrypt_combo.addItem(encrypt)
            self.network_wifi_encrypt_combo.setCurrentText(encrypt)
            self.network_wifi_nettype_combo.setCurrentText(
                str(wifi.get("NetType") or "Infra"))
        for widget in (self.network_dns1_edit, self.network_dns2_edit,
                       self.network_default_dns_button, self.network_adaptive_check,
                       self.network_dhcp_check, self.network_smartnet_check,
                       self.network_smartnet_auto_check,
                       self.network_smartnet_change_ip_check):
            widget.setEnabled(True)

    def _selected_device(self):
        rows = self.table.selectionModel().selectedRows()
        if not rows:
            return None
        return self.model.device_at(rows[0].row())

    def _select_device_identity(self, identity):
        for row in range(self.model.rowCount()):
            device = self.model.device_at(row)
            if device is not None and DeviceTableModel.identity(device) == identity:
                model = self.table.selectionModel()
                model.blockSignals(True)
                self.table.blockSignals(True)
                self.table.selectRow(row)
                self.table.blockSignals(False)
                model.blockSignals(False)
                return True
        return False

    def _on_table_selection(self, *_):
        device = self._selected_device()
        if device is None:
            return
        identity = DeviceTableModel.identity(device)
        if (self._connected_identity is not None
                and identity != self._connected_identity):
            if self._select_device_identity(self._connected_identity):
                return
        self.initial_ip_edit.setValue(next_ip_address(device.get("ip")))
        channels = (device.get("raw") or {}).get("ChannelNum")
        self._set_channel_count(channels)
        self.db_panel.set_channel_count(
            DeviceTableModel.identity(device), channels)
        connected = (self._connected_identity is not None
                     and identity == self._connected_identity)
        if (connected and self._fetched_payload is not None
                and self._fetched_identity == identity):
            self._enable_device_tabs()
            self._on_system_fetched(self._fetched_payload, quiet=True)
        else:
            self._clear_device_tabs()
            self._disable_device_tabs()
            self._fill_broadcast_fields(device)
        self.save_button.setEnabled(True)

    def _table_stack_changed(self, _index):
        if hasattr(self, "filter_bar"):
            self.filter_bar.setVisible(
                self.table_stack.currentWidget() is self.table)

    def _sync_filter_columns(self, *_):
        # Header sizes can be transient while a layout pass is running, so
        # read them once the event loop settles instead of in the signal.
        if not hasattr(self, "filter_table"):
            return
        if getattr(self, "_filter_sync_scheduled", False):
            return
        self._filter_sync_scheduled = True
        QTimer.singleShot(0, self._apply_filter_column_widths)

    def _apply_filter_column_widths(self):
        self._filter_sync_scheduled = False
        if not hasattr(self, "filter_table"):
            return
        for column in range(len(DeviceTableModel.COLUMNS)):
            self.filter_table.setColumnWidth(
                column, self.table.columnWidth(column))

    def _filters_active(self):
        return any(
            edit.text().strip() for edit in self.filter_edits.values())

    def _filtered_rows(self):
        return [
            row for row in range(self.model.rowCount())
            if not self.table.isRowHidden(row)]

    def _apply_table_filter(self, *_):
        if not hasattr(self, "filter_edits"):
            return
        filters = []
        for column, (_title, key) in enumerate(DeviceTableModel.COLUMNS):
            if not key or key == "check":
                continue
            edit = self.filter_edits.get(key)
            if edit is None:
                continue
            text = edit.text().strip().lower()
            if text:
                filters.append((column, text))
        table = self.table
        model = self.model
        for row in range(model.rowCount()):
            visible = True
            for column, text in filters:
                value = model.index(row, column).data(
                    Qt.ItemDataRole.DisplayRole)
                if text not in str(value or "").lower():
                    visible = False
                    break
            table.setRowHidden(row, not visible)
        current = table.currentIndex()
        if current.isValid() and table.isRowHidden(current.row()):
            table.clearSelection()
            table.setCurrentIndex(QModelIndex())
        self._update_header_check_state()

    def _update_header_check_state(self, *_):
        if not hasattr(self, "filter_edits"):
            return
        rows = (self._filtered_rows() if self._filters_active()
                else range(self.model.rowCount()))
        total = len(rows)
        checked = sum(
            1 for row in rows if self.model.row_checked(row))
        if total == 0 or checked == 0:
            state = Qt.CheckState.Unchecked
        elif checked == total:
            state = Qt.CheckState.Checked
        else:
            state = Qt.CheckState.PartiallyChecked
        self.header.set_check_state(state)

    def _set_all_checked_filtered(self, checked):
        if self._filters_active():
            rows = self._filtered_rows()
        else:
            rows = range(self.model.rowCount())
        self.model.set_rows_checked(rows, checked)
        self._update_header_check_state()

    def _on_table_data_changed(self, _top_left, _bottom_right, roles=()):
        if roles and all(
                role in (DeviceTableModel.PROGRESS_ROLE,
                         Qt.ItemDataRole.BackgroundRole,
                         Qt.ItemDataRole.CheckStateRole)
                for role in roles):
            return
        self._apply_table_filter()

    def _on_model_layout_changed(self):
        QTimer.singleShot(0, self._sync_selection_state)
        QTimer.singleShot(0, self._apply_table_filter)

    def _sync_selection_state(self):
        device = self._selected_device()
        if device is None:
            self._disable_device_tabs()
            return
        identity = DeviceTableModel.identity(device)
        connected = (self._connected_identity is not None
                     and identity == self._connected_identity)
        if (self._connected_identity is not None and not connected):
            if self._select_device_identity(self._connected_identity):
                return
        if connected:
            self._enable_device_tabs()
        else:
            self._clear_device_tabs()
            self._disable_device_tabs()
            self._fill_broadcast_fields(device)
        self.save_button.setEnabled(True)

    def _device_tab_widgets(self):
        widgets = []
        for index in range(self.tabs.count()):
            panel = self.tabs.widget(index)
            if panel in (getattr(self, "_settings_scroll", None),
                         getattr(self, "_settings_panel", None)):
                continue
            info = self._private_tab_info(index)
            if info is not None and not info.get("device", True):
                continue
            for cls in (QLineEdit, QComboBox, QCheckBox, QSpinBox, QDateEdit,
                        QTimeEdit, QPushButton, QTableWidget):
                widgets.extend(panel.findChildren(cls))
        widgets.extend((self.nat_group, self.ntp_group, self.upgrade_group,
                        self.wifi_group))
        return widgets

    def _update_upgrade_controls(self, *_):
        """Keep the local firmware picker and Upgrade action usable.

        A connected device can be upgraded directly.  When disconnected,
        checked devices can be upgraded as a batch, so the button also needs
        to follow the table's check state.  Never leave it enabled while an
        upload is already running.
        """
        if not hasattr(self, "network_upgrade_file_edit"):
            return
        self.network_upgrade_file_edit.setEnabled(True)
        for child in self.network_upgrade_file_edit.findChildren(QWidget):
            child.setEnabled(True)
        busy = self._upgrade_active or bool(self._upgrade_threads)
        available = (self._connected_identity is not None
                     or bool(self.model.checked_devices()))
        self.network_upgrade_button.setEnabled(
            available and not busy)

    def _enable_device_tabs(self):
        for widget in self._device_tab_widgets():
            widget.setEnabled(True)
        for key, check in self._disable_conn_checks.items():
            check.setEnabled(key in self._network_disable_conn_config)
        self._update_upgrade_controls()
        self._update_channels_button()
        self._update_encode_table_button()
        self._update_camera_table_button()
        QTimer.singleShot(0, self._clear_system_time_selection)

    def _disable_device_tabs(self):
        for widget in self._device_tab_widgets():
            if widget is self.upgrade_group:
                continue
            widget.setEnabled(False)
        for child in self.upgrade_group.findChildren(QWidget):
            if child is self.network_upgrade_file_edit:
                continue
            if self.network_upgrade_file_edit.isAncestorOf(child):
                continue
            child.setEnabled(False)
        self._update_upgrade_controls()
        self.network_default_ip_button.setEnabled(True)
        self.network_default_dns_button.setEnabled(True)
        self.system_recovery_button.setEnabled(True)
        self.system_dump_button.setEnabled(True)
        self.system_open_dir_button.setEnabled(True)
        self.encode_summary_group.setVisible(False)
        self.encode_status_group.setVisible(False)
        self._update_cloud_qr("")

    def _system_time_fields_value(self):
        date = self.system_date_edit.date()
        time = self.system_time_edit.time()
        return "%04d-%02d-%02d %02d:%02d:%02d" % (
            date.year(), date.month(), date.day(),
            time.hour(), time.minute(), time.second())

    def _set_system_time_fields(self, value):
        text = str(value or "").strip()
        when = None
        for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"):
            try:
                when = datetime.strptime(text, fmt)
                break
            except ValueError:
                pass
        if when is None:
            when = datetime.now()
        self.system_date_edit.setDate(
            QDate(when.year, when.month, when.day))
        self.system_time_edit.setTime(
            QTime(when.hour, when.minute, when.second))
        self._system_time_initial = self._system_time_fields_value()
        QTimer.singleShot(0, self._clear_system_time_selection)

    def _clear_system_time_selection(self):
        for widget in (getattr(self, "system_date_edit", None),
                       getattr(self, "system_time_edit", None)):
            if widget is None:
                continue
            line = widget.findChild(QLineEdit)
            if line is not None:
                line.deselect()

    def _refresh_age_label(self):
        widget = getattr(self, "system_age_edit", None)
        if widget is None:
            return
        if self._age_runtime is not None:
            minutes, fetched = self._age_runtime
            minutes += int((time.time() - fetched) // 60)
            text = format_device_runtime(minutes)
            if text:
                widget.setText(text)
                return
        if self._age_build_time:
            widget.setText(format_device_age(self._age_build_time))

    def _clear_device_tabs(self):
        self._age_build_time = None
        self._age_runtime = None
        for index in range(self.tabs.count()):
            panel = self.tabs.widget(index)
            if panel in (getattr(self, "_settings_scroll", None),
                         getattr(self, "_settings_panel", None)):
                continue
            info = self._private_tab_info(index)
            if info is not None and (
                    not info.get("device", True)
                    or not info.get("clear_on_disconnect", False)):
                continue
            for widget in panel.findChildren(QWidget):
                widget.blockSignals(True)
            for widget in panel.findChildren(QLineEdit):
                if widget is self.network_upgrade_file_edit:
                    continue
                widget.clear()
            for widget in panel.findChildren(QComboBox):
                widget.setCurrentIndex(-1)
            for widget in panel.findChildren(QCheckBox):
                widget.setChecked(False)
            for widget in panel.findChildren(QSpinBox):
                widget.setValue(widget.minimum())
            for widget in panel.findChildren(QDateEdit):
                widget.setDate(QDate.currentDate())
            for widget in panel.findChildren(QTimeEdit):
                widget.setTime(QTime.currentTime())
            for widget in panel.findChildren(QTableWidget):
                widget.setRowCount(0)
            for widget in panel.findChildren(QWidget):
                widget.blockSignals(False)
        self.encode_summary_group.setVisible(False)
        self.encode_status_group.setVisible(False)
        self._update_cloud_qr("")

    @staticmethod
    def _device_type_name(value):
        try:
            number = int(value)
        except (TypeError, ValueError):
            return "" if value is None else str(value)
        return DigitalChannelsDialog.DEVICE_TYPES.get(number, str(number))

    def _update_cloud_qr(self, text=None):
        label = getattr(self, "system_qr_label", None)
        if label is None:
            return
        cloud = str(text if text is not None
                    else self.system_cloud_edit.text()).strip()
        if not cloud or qrcode is None:
            label.clear()
            label.setVisible(False)
            return
        try:
            code = qrcode.QRCode(
                border=2,
                error_correction=qrcode.constants.ERROR_CORRECT_M)
            code.add_data(cloud)
            code.make(fit=True)
            matrix = code.get_matrix()
        except Exception:
            label.clear()
            label.setVisible(False)
            return
        modules = len(matrix)
        scale = max(2, 190 // modules)
        size = modules * scale
        image = QImage(size, size, QImage.Format.Format_RGB32)
        image.fill(Qt.GlobalColor.white)
        painter = QPainter(image)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(Qt.GlobalColor.black)
        for y, row in enumerate(matrix):
            for x, dark in enumerate(row):
                if dark:
                    painter.drawRect(x * scale, y * scale, scale, scale)
        painter.end()
        label.setPixmap(QPixmap.fromImage(image))
        label.setToolTip("Cloud ID: %s" % cloud)
        label.setVisible(True)

    def _fill_broadcast_fields(self, device):
        if not isinstance(device, dict):
            return
        raw = device.get("raw") or {}
        enabled = []
        name = str(raw.get("HostName") or device.get("host_name") or "")
        if name:
            self.network_name_edit.setText(name)
            enabled.append(self.network_name_edit)
        ip = device.get("ip")
        if ip:
            self.network_address_edit.setValue(ip)
            enabled.append(self.network_address_edit)
        subnet = device.get("subnet")
        if subnet:
            self.network_submask_edit.setValue(subnet)
            enabled.append(self.network_submask_edit)
        gateway = device.get("gateway")
        if gateway:
            self.network_gateway_edit.setValue(gateway)
            enabled.append(self.network_gateway_edit)
        self._reset_gateway_helper()
        http_port = device.get("http_port") or raw.get("HttpPort")
        if http_port:
            self.network_http_edit.setText(str(http_port))
            enabled.append(self.network_http_edit)
        tcp_port = device.get("tcp_port") or raw.get("TCPPort")
        if tcp_port:
            self.network_tcp_edit.setText(str(tcp_port))
            enabled.append(self.network_tcp_edit)
        transfer = str(raw.get("TransferPlan") or "")
        if transfer:
            if self.network_transfer_combo.findText(transfer) < 0:
                self.network_transfer_combo.addItem(transfer)
            self.network_transfer_combo.setCurrentText(transfer)
            enabled.append(self.network_transfer_combo)
        if "UseHSDownLoad" in raw:
            self.network_hsdownload_check.setChecked(bool(raw.get("UseHSDownLoad")))
            enabled.append(self.network_hsdownload_check)
        if name:
            self.system_hardware_edit.setText(name)
            enabled.append(self.system_hardware_edit)
        version = str(device.get("version") or "")
        if version:
            self.system_software_edit.setText(version)
            enabled.append(self.system_software_edit)
        cloud = str(device.get("cloud_id") or device.get("sn") or "")
        if cloud:
            self.system_cloud_edit.setText(cloud)
            enabled.append(self.system_cloud_edit)
        build = normalize_build_time(device.get("build_date"))
        if build:
            self.system_build_edit.setText(build)
            enabled.append(self.system_build_edit)
            self._age_build_time = build
            self._age_runtime = None
            self.system_age_edit.setText(format_device_age(build))
            enabled.append(self.system_age_edit)
        channels = raw.get("ChannelNum")
        if channels is not None:
            self.system_channels_edit.setText(str(channels))
            enabled.append(self.system_channels_edit)
        device_type = device.get("device_type")
        if device_type is None:
            device_type = raw.get("DeviceType")
        if device_type is not None:
            self.system_type_edit.setText(self._device_type_name(device_type))
            enabled.append(self.system_type_edit)
        for widget in enabled:
            widget.setEnabled(True)
            for child in widget.findChildren(QWidget):
                child.setEnabled(True)

    def _system_target(self):
        return self._target_device()

    def _device_credentials(self, device):
        username = device.get("username") or self.user_edit.text().strip() or "admin"
        password = device.get("password")
        if password is None:
            password = self.password_edit.text()
        return username, password

    def _device_by_identity(self, identity):
        if identity is None:
            return None
        for device in self.model.devices():
            if DeviceTableModel.identity(device) == identity:
                return device
        return None

    def _set_connection_text(self, source):
        self.connection_label.setProperty("_i18n_label_source", source)
        self.connection_label.setProperty("_i18n_label_last", tr(source))
        self.connection_label.setText(tr(source))
        connected = str(source or "").startswith("Connected")
        self.connection_label.setStyleSheet(
            CONNECTION_GREEN_STYLE if connected else CONNECTION_RED_STYLE)

    def _reset_fetched_configs(self):
        self._system_payload = None
        self._camera_configs = []
        self._camera_ex_configs = []
        self._white_light_configs = []
        self._camera_current = None
        self._camera_dirty.clear()
        self._camera_initial = {}
        self._camera_initial_chn = None
        self._encode_configs = []
        self._encode_smart = []
        self._encode_ability = []
        self._encode_av_enc = None
        self._encode_av_entries = []
        self._encode_mode = None
        self._encode_current = None
        self._encode_channel_names = []
        self._encode_channel_statuses = []
        self.encode_summary_group.setVisible(False)
        self.encode_status_group.setVisible(False)
        for combo in (getattr(self, "camera_channel_combo", None),
                      getattr(self, "encode_channel_combo", None)):
            if combo is None:
                continue
            combo.blockSignals(True)
            combo.clear()
            combo.blockSignals(False)

    def _drop_connection(self, message=""):
        identity = self._connected_identity
        if identity is None:
            return
        self._netip_queue.clear()
        self._cancel_netip_thread()
        self._stop_ptz_hold()
        self._stop_session()
        self._disconnect_after_upgrade = None
        self._upgrade_disconnect.clear()
        self.db_panel.collapse_device(identity)
        self.db_panel.set_connected(None)
        self.model.set_connected(identity, False)
        self._connected_identity = None
        self._connect_pending = None
        self._fetched_payload = None
        self._fetched_identity = None
        self._fetched_keys = set()
        self._pending_fetch_keys = set()
        self._reset_fetched_configs()
        self._set_connection_text("Disconnected")
        self._sync_selection_state()
        if message:
            self._message(message)

    def _disconnect_device(self):
        self._drop_connection("Disconnected")

    def _video_active(self):
        panel = getattr(self, "video_panel", None)
        return bool(panel is not None and panel.is_active())

    def _sync_session_monitor(self):
        """Keep the liveness session only when no real operation needs the device.

        Many devices cap concurrent NETIP sessions.  Config fetching, applying
        settings and video streaming each open their own session, so leaving a
        keepalive session open as well can make the device kick one of them.
        """
        if self._connected_identity is None:
            self._stop_session()
            return
        if (self._netip_thread is not None or self._video_active()
                or self._ptz_thread is not None):
            self._stop_session()
            return
        thread = self._session_thread
        if thread is not None and thread.isRunning():
            return
        device = self._device_by_identity(self._connected_identity)
        if isinstance(device, dict):
            self._start_session(device)

    def _start_session(self, device):
        """Keep a real NETIP socket open so a dropped connection is noticed."""
        self._stop_session()
        if not isinstance(device, dict):
            return
        username, password = self._device_credentials(device)
        thread = NetipSessionThread(
            device.get("ip") or "", username, password,
            cloud_id=device.get("cloud_id") or "",
            rps=bool(device.get("rps", True)),
            port=int(device.get("tcp_port") or 34567),
            no_md5=bool(device.get("no_md5")),
            parent=self)
        thread.lost.connect(self._on_session_lost)
        thread.finished.connect(thread.deleteLater)
        self._session_thread = thread
        thread.start()

    def _stop_session(self):
        thread = self._session_thread
        self._session_thread = None
        if thread is not None:
            thread.stop()
            if not thread.wait(2000):
                thread.finished.connect(thread.deleteLater)

    def _on_session_lost(self, text):
        self._session_thread = None
        if self._connected_identity is None:
            return
        if self._video_active() or self._netip_thread is not None:
            # Another session is still doing useful work.  Let it report its
            # own failure instead of declaring the whole device lost here.
            return
        device = self._device_by_identity(self._connected_identity)
        label = (device.get("ip") if isinstance(device, dict) else "") \
            or self._connected_identity
        self._drop_connection("Connection lost: %s" % label)

    def _on_video_lost(self, text):
        if self.video_panel.is_active():
            self._stop_video(restart_monitor=False)
        if self._connected_identity is not None and self._netip_thread is None:
            self._drop_connection("Connection lost")
        else:
            self._sync_session_monitor()

    def _connect_device(self, index):
        device = self.model.device_at(index.row())
        if device is None:
            return
        identity = DeviceTableModel.identity(device)
        if self._connected_identity == identity:
            self._disconnect_device()
            return
        previous = self._connected_identity
        if previous is not None and previous != identity:
            self.model.set_connected(previous, False)
        self._connected_identity = identity
        self.db_panel.set_connected(identity)
        self.model.set_connected(identity, True)
        self._fetched_keys = set()
        self._fetched_payload = None
        self._fetched_identity = None
        self._pending_fetch_keys = set()
        self._netip_queue.clear()
        self._reset_fetched_configs()
        self.table.selectRow(index.row())
        self.initial_ip_edit.setValue(device.get("ip") or "")
        self._fill_network_fields(device)
        self._connect_pending = identity
        label = "Switching to" if previous is not None and previous != identity else "Connecting to"
        keys = sorted(set(self._tab_fetch_keys(self.tabs.currentIndex()))
                      | {"system", "common", "channel_titles"})
        self._start_system_action(
            "fetch", device=device, label=label, changes={"keys": keys})
        self._sync_session_monitor()

    def _private_tab_info(self, index):
        if not hasattr(self, "_private_tabs"):
            return None
        panel = self.tabs.widget(index)
        if panel is None:
            return None
        info = self._private_tabs.get(panel)
        if info is None and isinstance(panel, QScrollArea):
            info = self._private_tabs.get(panel.widget())
        return info

    def _builtin_tab_index(self, index):
        builtin = 0
        for position in range(self.tabs.count()):
            if self._private_tab_info(position) is not None:
                continue
            if position == index:
                return builtin
            builtin += 1
        return None

    def _run_private_callback(self, callback):
        try:
            callback()
        except Exception as error:
            traceback.print_exc()
            self._message("Private extension error: %s" % error)

    def _tab_fetch_keys(self, index):
        # Private tabs supply their own keys. Built-in tabs keep the
        # construction order from TAB_FETCH_KEYS even when private tabs are
        # inserted between them and Settings.
        info = self._private_tab_info(index)
        if info is not None:
            return list(info.get("fetch_keys") or ())
        builtin = self._builtin_tab_index(index)
        if builtin is not None and 0 <= builtin < len(TAB_FETCH_KEYS):
            return list(TAB_FETCH_KEYS[builtin][1])
        return []

    def _request_fetch(self, keys):
        if self._connected_identity is None:
            return
        keys = [key for key in keys if key not in self._fetched_keys]
        if not keys:
            return
        if self._netip_thread is not None:
            self._pending_fetch_keys.update(keys)
            return
        device = self._system_target()
        if not isinstance(device, dict):
            return
        self._pending_fetch_keys = set()
        self._start_system_action(
            "fetch", device=device, label="Fetching",
            changes={"keys": keys})

    def _on_tab_changed(self, index):
        info = self._private_tab_info(index)
        keys = self._tab_fetch_keys(index)
        if info is None or keys:
            if self._connected_identity is not None:
                missing = [key for key in keys if key not in self._fetched_keys]
                if missing:
                    self._request_fetch(missing)
                elif self._fetched_payload:
                    self._on_system_fetched({}, quiet=True)
        callback = info.get("on_activated") if info else None
        if callable(callback):
            self._run_private_callback(callback)

    def _on_system_connected(self, name, thread=None):
        if thread is not None and thread is not self._netip_thread:
            return
        self._set_connection_text("Connected: %s" % name)
        if self._connect_pending is not None:
            self.model.set_connected(self._connect_pending, True)
            self._connect_pending = None
        self._update_upgrade_controls()

    def _on_system_progress(self, text):
        sender = self.sender()
        if isinstance(sender, NetipThread) and sender is not self._netip_thread:
            return
        self._set_fetch_text(text)

    @staticmethod
    def _save_setting(key, value):
        settings = QSettings("xmdm3", "xmdms")
        settings.setValue(key, value)
        settings.sync()

    def _theme_changed(self, *_):
        code = str(self.settings_theme_combo.currentData() or "auto")
        self._save_setting("theme", code)
        apply_theme(QApplication.instance(), code)

    def _passwords_changed(self, *_):
        visible = bool(self.settings_passwords_combo.currentData())
        self._save_setting("show_passwords", visible)
        apply_password_visibility(visible)

    def _on_settings_tab(self, index):
        if (index == self.tabs.indexOf(self._settings_scroll)
                and not self._updates_checked):
            self._updates_checked = True
            self._check_updates()

    def _open_update_link(self):
        if self._update_url:
            QDesktopServices.openUrl(QUrl(self._update_url))

    def _set_update_link(self, url, label):
        self._update_url = str(url or "").strip()
        if self._update_url:
            self.about_update_button.setText(tr(label))
            self.about_update_button.setVisible(True)
        else:
            self.about_update_button.setVisible(False)

    def _check_updates(self):
        if self._release_thread is not None:
            return
        self._set_about_state("checking")
        self.about_check_button.setEnabled(False)
        thread = ReleaseCheckThread(self)
        thread.result.connect(self._on_update_result)
        thread.error.connect(self._on_update_error)
        thread.finished.connect(self._release_finished)
        thread.finished.connect(thread.deleteLater)
        self._release_thread = thread
        thread.start()

    def _release_finished(self):
        self._release_thread = None
        self.about_check_button.setEnabled(True)

    def _set_about_state(self, kind, payload=None):
        self._about_state = (kind, payload)
        self._render_about_state()

    def _render_about_state(self):
        kind, payload = self._about_state
        if kind == "checking":
            self._set_update_link("", "")
            self.about_status_label.setText(tr("Checking for updates..."))
        elif kind == "error":
            self._set_update_link("", "")
            self.about_status_label.setText(
                tr("Update check failed: ") + tr(payload))
        elif kind == "result":
            self._render_update_result(payload)
        else:
            self._set_update_link("", "")
            self.about_status_label.setText(tr("Not checked"))

    def _on_update_error(self, text):
        self._set_about_state("error", text)

    def _on_update_result(self, data):
        self._set_about_state("result", data)

    def _render_update_result(self, data):
        kind = data.get("kind") if isinstance(data, dict) else None
        if kind == "release":
            tag = str(data.get("tag") or "")
            title = str(data.get("name") or tag)
            available = version_key(tag) > version_key(APP_VERSION)
            if available:
                status = "%s %s (%s %s)" % (
                    tr("Update available:"), tag,
                    tr("current"), APP_VERSION)
            else:
                status = "%s %s" % (tr("Up to date — latest"), tag)
            self.about_status_label.setText(status)
            self._set_update_link(
                str(data.get("url") or "") if available else "",
                "Open release")
            body = str(data.get("body") or "").strip()
            if not body:
                body = tr("No release notes.")
            markdown = "## %s\n\n%s" % (title, body)
            date = format_date(data.get("date"))
            if date:
                markdown += "\n\n_%s_" % date
            self.about_notes.setMarkdown(markdown)
            url = str(data.get("url") or "")
            self.about_notes.setToolTip(url)
        elif kind == "commit":
            sha = str(data.get("sha") or "")
            short = sha[:7]
            branch = str(data.get("branch") or "main")
            newer = False
            if BUILD_COMMIT and sha.lower().startswith(
                    BUILD_COMMIT.lower()):
                status = "%s %s" % (tr("Up to date — latest commit"), short)
            elif BUILD_COMMIT and remote_is_newer(
                    data.get("date"), BUILD_TIMESTAMP or BUILD_DATE):
                newer = True
                status = "%s %s (%s)" % (
                    tr("New commits available on"), branch, short)
            elif BUILD_COMMIT:
                status = "%s %s" % (tr("Up to date — latest commit"), short)
            else:
                status = "%s %s" % (tr("Latest commit:"), short or "?")
            self.about_status_label.setText(status)
            self._set_update_link(
                str(data.get("url") or "") if newer else "",
                "View commit")
            message = str(data.get("message") or "").strip()
            if not message:
                message = tr("No commit message.")
            details = "%s\n\n%s" % (short, message)
            date = format_date(data.get("date"))
            if date:
                details += "\n%s" % date
            self.about_notes.setPlainText(details)
            url = str(data.get("url") or "")
            self.about_notes.setToolTip(url)

    def _language_changed(self, *_):
        setting = str(self.settings_language_combo.currentData() or "auto")
        self._save_setting("language", setting)
        set_language(resolve_language(setting))
        retranslate_windows()
        self.db_panel.retranslate()
        self._sync_minimum_size()
        self.about_notes.setPlaceholderText(tr("No release notes."))
        self._render_about_state()
        self._update_language_combo_labels()
        self._fit_system_buttons()
        self.model.headerDataChanged.emit(
            Qt.Orientation.Horizontal, 0, self.model.columnCount() - 1)
        if hasattr(self, "encode_status_grid"):
            self._refresh_encode_summary()
            self._refresh_encode_status()
        self.status_label.setText(self._refresh_status_text())

    def _update_language_combo_labels(self):
        theme = {"auto": tr("Auto"), "light": tr("Light"), "dark": tr("Dark")}
        for index in range(self.settings_theme_combo.count()):
            code = self.settings_theme_combo.itemData(index)
            if code in theme:
                self.settings_theme_combo.setItemText(index, theme[code])
        passwords = {True: tr("Show"), False: tr("Hide")}
        for index in range(self.settings_passwords_combo.count()):
            code = bool(self.settings_passwords_combo.itemData(index))
            if code in passwords:
                self.settings_passwords_combo.setItemText(
                    index, passwords[code])
        labels = {"auto": tr("Auto"), "en": tr("English"),
                  "ru": tr("Russian")}
        for index in range(self.settings_language_combo.count()):
            code = self.settings_language_combo.itemData(index)
            if code in labels:
                self.settings_language_combo.setItemText(index, labels[code])

    def _fit_system_buttons(self):
        buttons = (
            self.system_import_button, self.system_export_button,
            self.system_reset_button, self.system_logs_button,
            self.system_erase_logs_button, self.system_caps_button,
            self.system_recovery_button, self.system_dump_button,
            self.system_open_dir_button)
        width = max(84, max(button.sizeHint().width()
                            for button in buttons) + 10)
        for button in buttons:
            button.setMinimumWidth(width)
            button.setMaximumWidth(width)
        grid = getattr(self, "system_buttons_grid", None)
        if grid is not None:
            for index in range(grid.count()):
                widget = grid.itemAt(index).widget()
                if isinstance(widget, QPushButton):
                    widget.setMinimumWidth(width)
                    widget.setMaximumWidth(width)
            grid.setColumnMinimumWidth(0, width)
            grid.invalidate()

    def _save_current_tab(self):
        index = self.tabs.currentIndex()
        info = self._private_tab_info(index)
        if info is not None:
            handler = info.get("on_save")
            if callable(handler):
                self._run_private_callback(handler)
            return
        index = self._builtin_tab_index(index)
        if index == 0:
            self._apply_network()
        elif index == 1:
            self._system_apply()
        elif index == 2:
            self._display_apply()
        elif index == 3:
            self._encode_apply()
        elif index == 4:
            self._camera_apply()
        elif index == 5:
            self._storage_refresh()
        elif index == 6:
            self._serial_ptz_apply()
        elif index == 7:
            self._users_refresh()
        else:
            self._message("Settings are applied to new searches automatically.")

    def _open_console(self):
        bus = query_log_bus()
        if bus is None:
            install_query_logger()
            bus = query_log_bus()
        if self._console_dialog is None:
            self._console_dialog = QueryConsoleDialog(bus, parent=self)
        self._console_dialog.show()
        self._console_dialog.raise_()
        self._console_dialog.activateWindow()

    def _set_system_busy(self, busy):
        for widget in (self.system_sync_button, self.system_channels_button,
                       self.system_ipc_upgrade_button,
                       self.system_reboot_button, self.system_import_button,
                       self.system_export_button, self.system_reset_button,
                       self.system_logs_button, self.system_erase_logs_button,
                       self.system_caps_button):
            widget.setEnabled(not busy)
        if not busy:
            self._update_channels_button()

    def _update_channels_button(self):
        button = getattr(self, "system_channels_button", None)
        if button is None:
            return
        button.setEnabled(
            self._connected_identity is not None
            and self._channel_count > 1)
        ipc_button = getattr(
            self, "system_ipc_upgrade_button", None)
        if ipc_button is None:
            return
        device = None
        if self._connected_identity is not None:
            device = self._device_by_identity(self._connected_identity)
        kind = self._device_kind(device)
        ipc_button.setEnabled(
            kind is not None and kind not in (0, 7))

    @staticmethod
    def _device_kind(device):
        if not isinstance(device, dict):
            return None
        device_type = device.get("device_type")
        if device_type is None:
            raw = device.get("raw")
            if isinstance(raw, dict):
                device_type = (raw.get("DeviceType")
                               or raw.get("LoginDeviceType"))
        try:
            return int(device_type)
        except (TypeError, ValueError):
            pass
        text = str(device_type or "").strip().lower()
        if not text:
            return None
        if "ipc" in text:
            return 7 if "wifi" in text or "wireless" in text else 0
        if any(word in text for word in ("nvr", "dvr", "hvr")):
            return 4
        return None

    def _update_netip_controls(self):
        button = getattr(self, "netip_cancel_button", None)
        if button is not None:
            button.setVisible(
                self._netip_thread is not None or bool(self._netip_queue))

    def _cancel_system_actions(self):
        self._netip_queue.clear()
        self._pending_fetch_keys.clear()
        self._cancel_netip_thread()
        self._message("NetIP operation cancelled.")
        self._sync_session_monitor()

    def _cancel_netip_thread(self):
        """Stop the current NETIP action without touching queued work."""
        thread = self._netip_thread
        self._netip_thread = None
        self._fetch_in_progress = False
        self._system_error = False
        if thread is not None:
            thread.cancel()
            self._stale_threads.append(thread)
        self._set_fetch_text("")
        self._set_system_busy(False)
        self._update_encode_table_button()
        self._update_camera_table_button()
        self._update_netip_controls()

    def _queue_system_action(self, job):
        if job["action"] == "fetch":
            for existing in self._netip_queue:
                if (existing["action"] == "fetch"
                        and existing["identity"] == job["identity"]):
                    keys = set(existing["changes"].get("keys") or [])
                    keys.update(job["changes"].get("keys") or [])
                    existing["changes"]["keys"] = sorted(keys)
                    return
        self._netip_queue.append(job)

    def _start_next_system_job(self):
        if self._netip_thread is not None:
            return False
        while self._netip_queue:
            job = self._netip_queue.popleft()
            identity = job.get("identity")
            connected = self._connected_identity
            if connected is not None and identity is not None and identity != connected:
                continue
            if job["action"] == "fetch" and connected is None:
                continue
            self._launch_system_action(job)
            return True
        self._update_netip_controls()
        return False

    def _launch_system_action(self, job):
        device = job["device"]
        thread = NetipThread(
            job["action"], device.get("ip") or "",
            job["username"], job["password"],
            cloud_id=device.get("cloud_id") or "",
            rps=bool(device.get("rps", True)),
            changes=job["changes"],
            port=device.get("tcp_port") or 34567,
            parent=self,
            no_md5=bool(device.get("no_md5")))
        thread._xm_identity = job["identity"]
        thread.fetched.connect(job["on_fetched"] or self._on_system_fetched)
        applied_handler = job["on_applied"] or self._on_system_applied
        def applied(results, handler=applied_handler, dev=device,
                    source=thread):
            if source is not self._netip_thread:
                return
            handler(results)
            self._check_reboot_required(results, dev)
            if job["action"] == "upgrade" and isinstance(results, dict):
                reply = results.get("Upgrade")
                ret = reply.get("Ret") if isinstance(reply, dict) else None
                if reply is None or ret in (100, 515):
                    self._disconnect_after_upgrade = job["identity"]
        thread.applied.connect(applied)
        thread.failed.connect(lambda text, t=thread: self._on_system_failed(text, t))
        thread.progress.connect(self._on_system_progress)
        thread.connected.connect(
            lambda name, t=thread: self._on_system_connected(name, t))
        thread.finished.connect(lambda t=thread: self._on_system_finished(t))
        self._netip_thread = thread
        self._fetch_in_progress = job["action"] == "fetch"
        self._system_error = False
        self._set_system_busy(True)
        self._update_netip_controls()
        self._message("%s %s ..." % (
            job["label"] or job["action"], device.get("ip") or ""))
        self._sync_session_monitor()
        thread.start()

    def _start_system_action(self, action, changes=None, label="", device=None,
                             on_fetched=None, on_applied=None):
        self._stop_ptz_hold()
        if device is None:
            device = self._system_target()
        if not isinstance(device, dict):
            self._message("No device selected — pick a table row first.")
            return False
        identity = DeviceTableModel.identity(device)
        username, password = self._device_credentials(device)
        job = {
            "action": action,
            "changes": dict(changes or {}),
            "label": label,
            "device": dict(device),
            "identity": identity,
            "username": username,
            "password": password,
            "on_fetched": on_fetched,
            "on_applied": on_applied,
        }
        if self._netip_thread is not None:
            current = self._netip_thread
            current_action = getattr(current, "_action", "")
            current_identity = getattr(current, "_xm_identity", None)
            if (action == "fetch" and current_action == "fetch"
                    and current_identity == identity):
                pending = set(self._pending_fetch_keys)
                pending.update(job["changes"].get("keys") or [])
                self._pending_fetch_keys = pending
                return True
            if action == "fetch" and current_action == "fetch":
                self._cancel_netip_thread()
            else:
                self._queue_system_action(job)
                self._update_netip_controls()
                self._message("%s queued — waiting for the current NetIP operation." % (
                    label or action))
                return True
        self._launch_system_action(job)
        return True

    def _system_apply(self):
        if self._system_payload is None:
            self._message("Fetch device data first.")
            return
        values = {
            "tv_standard": self.system_tv_combo.currentText().strip(),
            "language": self.system_language_combo.currentText().strip(),
            "date_format": self.system_date_combo.currentText().strip(),
            "separator": self.system_separator_combo.currentText().strip(),
            "time_format": "12" if self.system_hour_combo.currentIndex() == 1 else "24",
        }
        maintain = {}
        day = self.system_restart_day_combo.currentText()
        if day:
            maintain = {
                "AutoRebootDay": day,
                "AutoRebootHour": int(self.system_restart_hour_combo.currentData() or 0),
            }
        preview_num = self.system_maxchannels_combo.currentData()
        timezone = {}
        if self._system_timezone_config:
            config = dict(self._system_timezone_config)
            offset = self.system_timezone_combo.currentData()
            if offset is not None:
                config["timeMin"] = -int(offset)
            timezone = config
        device_desc = {}
        if self._system_device_desc_config:
            desc = dict(self._system_device_desc_config)
            try:
                beep = int(str(desc.get("EnableBeep") or "0"), 0)
            except (TypeError, ValueError):
                beep = 0
            if self.system_beeper_check.isChecked():
                beep |= 1
            else:
                beep &= ~1
            desc["EnableBeep"] = "0x%08X" % (beep & 0xFFFFFFFF)
            desc["EnableDebugMode"] = self.display_debug_check.isChecked()
            device_desc = desc
        ability = dict(self._network_ability_config)
        if ability:
            ability["FaceFunctionEnable"] = self.display_face_check.isChecked()
            self._network_ability_config = ability
        changes = {"values": values, "keys": dict(self._system_general_keys),
                   "maintain": maintain,
                   "timezone": timezone,
                   "device_desc": device_desc,
                   "preview_num": preview_num}
        current_time = self._system_time_fields_value()
        if current_time != self._system_time_initial:
            changes["set_time"] = current_time
        if ability:
            changes["ability"] = ability
        self._start_system_action("apply", changes=changes, label="Applying")

    def _display_apply(self):
        video_out = {}
        if self._display_video_out_config:
            config = dict(self._display_video_out_config)
            base = self.display_resolution_combo.currentText().split("(")[0]
            parts = base.strip().replace("*", "x").split("x")
            if len(parts) == 2:
                try:
                    width, height = int(parts[0]), int(parts[1])
                except ValueError:
                    width = height = None
                if width and height:
                    config["Mode"] = {"Width": width, "Height": height}
            video_out = config
        gui_set = {}
        if self._display_gui_set_config:
            config = dict(self._display_gui_set_config)
            for key, check in self._display_gui_checks.items():
                config[key] = check.isChecked()
            config["WindowAlpha"] = int(self.display_window_alpha_spin.value())
            gui_set = config
        ability = dict(self._network_ability_config)
        ability["FaceFunctionEnable"] = self.display_face_check.isChecked()
        self._network_ability_config = ability
        device_desc = {}
        if self._system_device_desc_config:
            desc = dict(self._system_device_desc_config)
            desc["EnableDebugMode"] = self.display_debug_check.isChecked()
            device_desc = desc
        self._start_system_action(
            "apply",
            changes={"video_out": video_out, "gui_set": gui_set,
                     "ability": ability, "device_desc": device_desc},
            label="Applying display settings on")

    @staticmethod
    def _normalize_av_enc(reply):
        if isinstance(reply, list):
            return reply, [item for item in reply if isinstance(item, dict)]
        if isinstance(reply, dict):
            encode = reply.get("Encode")
            if isinstance(encode, list):
                return reply, [item for item in encode if isinstance(item, dict)]
            main = reply.get("MainFormat")
            extra = reply.get("ExtraFormat")
            if isinstance(main, list):
                entries = []
                for index, item in enumerate(main):
                    if not isinstance(item, dict):
                        continue
                    entry = {"MainFormat": item}
                    if (isinstance(extra, list) and index < len(extra)
                            and isinstance(extra[index], dict)):
                        entry["ExtraFormat"] = extra[index]
                    entries.append(entry)
                return reply, entries
        return None, []

    def _build_encode_fields(self):
        for prefix in ("main", "sub"):
            fields = {}
            codec = QComboBox()
            codec.addItems(ENCODE_CODECS)
            fields["codec"] = codec
            resolution = QComboBox()
            resolution.addItems(ENCODE_RESOLUTIONS)
            fields["res"] = resolution
            fps = QSpinBox()
            fps.setRange(1, 30)
            fields["fps"] = fps
            rate = QComboBox()
            rate.addItems(ENCODE_RATE_CONTROL)
            fields["rc"] = rate
            quality = QSpinBox()
            quality.setRange(1, 6)
            fields["quality"] = quality
            bitrate = QSpinBox()
            bitrate.setRange(0, 65535)
            bitrate.setSuffix(" kbps")
            fields["bitrate"] = bitrate
            gop = QSpinBox()
            gop.setRange(1, 250)
            fields["gop"] = gop
            video = QCheckBox("Video")
            fields["video"] = video
            audio = QCheckBox("Audio")
            fields["audio"] = audio
            smart = QComboBox()
            fields["smart"] = smart
            self.encode_widgets[prefix] = fields

            def refresh(*_, prefix=prefix):
                self._encode_update_bitrate(prefix)

            for key in ("codec", "res", "rc"):
                fields[key].currentTextChanged.connect(refresh)
            fields["codec"].currentTextChanged.connect(
                lambda _text, prefix=prefix:
                self._encode_refresh_smart(prefix))
            fields["res"].currentTextChanged.connect(
                self._encode_resolution_changed)
            for key in ("quality", "fps", "gop"):
                fields[key].valueChanged.connect(refresh)

    def _encode_update_bitrate(self, prefix):
        if self._encode_current is None:
            return
        entry = self._encode_entry(self._encode_current)
        if not isinstance(entry, dict):
            return
        fields = self.encode_widgets[prefix]
        vbr = fields["rc"].currentText().strip().upper() == "VBR"
        fields["quality"].setEnabled(vbr)
        fields["bitrate"].setEnabled(not vbr)
        if not vbr:
            return
        value = encode_vbr_bitrate(
            fields["res"].currentText(), fields["codec"].currentText(),
            fields["quality"].value(), fields["fps"].value(),
            fields["gop"].value(), self._encode_max_fps)
        if value is None:
            return
        value = min(value, fields["bitrate"].maximum())
        if value != fields["bitrate"].value():
            fields["bitrate"].blockSignals(True)
            fields["bitrate"].setValue(value)
            fields["bitrate"].blockSignals(False)

    def _encode_entry(self, chn):
        if chn is None:
            return None
        if self._encode_mode == "nvr":
            if 0 <= chn < len(self._encode_configs):
                config = self._encode_configs[chn]
                if isinstance(config, list) and config and isinstance(config[0], dict):
                    return config[0]
        elif self._encode_mode == "av":
            if 0 <= chn < len(self._encode_av_entries):
                entry = self._encode_av_entries[chn]
                if isinstance(entry, dict):
                    return entry
        return None

    def _encode_smart_state(self, chn):
        if chn is None:
            return None
        if 0 <= chn < len(self._encode_smart):
            state = self._encode_smart[chn]
            if isinstance(state, dict):
                return state
        return None

    def _encode_refresh_smart(self, prefix):
        chn = self._encode_current
        if chn is None:
            return
        combo = self.encode_widgets[prefix]["smart"]
        self._encode_populate_smart(
            prefix, self._encode_smart_state(chn),
            0 if prefix == "main" else 1, combo.currentData())

    def _encode_populate_smart(self, prefix, smart_state, index,
                               preferred=None):
        fields = self.encode_widgets[prefix]
        mode = smart_state.get("mode") if smart_state else None
        codec = fields["codec"].currentText().upper()
        is_h265 = "265" in codec
        plus_enabled = (
            bool(smart_state.get("plus", True)) if smart_state else False)
        legacy_enabled = (
            bool(smart_state.get("legacy", True)) if smart_state else False)
        smart_combo = fields["smart"]
        smart_combo.blockSignals(True)
        smart_combo.clear()
        smart_combo.addItem("Off", "Off")
        legacy_value = "H265+" if is_h265 else "H264+"
        if mode == "v2":
            if legacy_enabled:
                smart_combo.addItem(legacy_value, "H265+")
            if plus_enabled and is_h265:
                smart_combo.addItem("H265AI", "H265AI")
        elif mode == "v1":
            if legacy_enabled:
                smart_combo.addItem(legacy_value, legacy_value)
        value = "Off"
        if smart_state:
            config = smart_state.get("config") or {}
            if mode == "v2":
                plus = config.get("Smart264PlusV2")
                entries = config.get("Smart264V2")
                plus_on = (isinstance(plus, list) and index < len(plus)
                           and isinstance(plus[index], dict)
                           and plus[index].get("SmartH264Plus") == 1)
                v2_on = (isinstance(entries, list) and index < len(entries)
                         and isinstance(entries[index], dict)
                         and entries[index].get("SmartH264"))
                value = "H265AI" if plus_on else "H265+" if v2_on else "Off"
            elif mode == "v1" and config.get("SmartH264"):
                value = legacy_value
        if preferred is not None and smart_combo.findData(preferred) >= 0:
            value = preferred
        index_value = smart_combo.findData(value)
        smart_combo.setCurrentIndex(index_value if index_value >= 0 else 0)
        smart_combo.blockSignals(False)
        for widget in fields.values():
            widget.setEnabled(True)
        smart_combo.setEnabled(mode is not None and smart_combo.count() > 1)

    def _encode_set_stream(self, prefix, fmt, smart_state, index):
        fields = self.encode_widgets[prefix]
        video = fmt.get("Video") if isinstance(fmt.get("Video"), dict) else {}
        fields["codec"].setCurrentText(str(video.get("Compression") or ""))
        fields["res"].setCurrentText(str(video.get("Resolution") or ""))
        for key, default, minimum, maximum in (
                ("fps", 1, 1, 30), ("quality", 1, 1, 6),
                ("bitrate", 0, 0, 65535), ("gop", 1, 1, 250)):
            try:
                value = int(video.get({"fps": "FPS", "quality": "Quality",
                                       "bitrate": "BitRate",
                                       "gop": "GOP"}[key]))
            except (TypeError, ValueError):
                value = default
            fields[key].setValue(value if minimum <= value <= maximum else default)
        fields["rc"].setCurrentText(str(video.get("BitRateControl") or ""))
        fields["video"].setChecked(bool(fmt.get("VideoEnable")))
        fields["audio"].setChecked(bool(fmt.get("AudioEnable")))
        self._encode_populate_smart(prefix, smart_state, index)

    def _encode_load_channel(self, chn):
        self._encode_current = chn
        entry = self._encode_entry(chn)
        smart_state = self._encode_smart_state(chn)
        if not isinstance(entry, dict):
            for fields in self.encode_widgets.values():
                for widget in fields.values():
                    widget.setEnabled(False)
            return
        main = entry.get("MainFormat") if isinstance(entry.get("MainFormat"), dict) else {}
        extra = entry.get("ExtraFormat") if isinstance(entry.get("ExtraFormat"), dict) else {}
        main_video = main.get("Video") if isinstance(main.get("Video"), dict) else {}
        extra_video = extra.get("Video") if isinstance(extra.get("Video"), dict) else {}
        main_names, sub_names = self._encode_resolution_choices(chn)
        self._encode_set_resolution_items(
            "main", main_names, str(main_video.get("Resolution") or ""))
        self._encode_set_resolution_items(
            "sub", sub_names, str(extra_video.get("Resolution") or ""))
        self._encode_set_stream("main", main, smart_state, 0)
        self._encode_set_stream("sub", extra, smart_state, 1)
        self._encode_update_bitrate("main")
        self._encode_update_bitrate("sub")

    @staticmethod
    def _mask_resolution_names(mask):
        try:
            value = int(str(mask), 0)
        except (TypeError, ValueError):
            return []
        return [name for bit, name in enumerate(ENCODE_RESOLUTION_BITS)
                if value & (1 << bit)]

    @staticmethod
    def _resolution_bit_index(name):
        name = str(name or "").strip().upper()
        name = ENCODE_RESOLUTION_ALIASES.get(name, name)
        try:
            return ENCODE_RESOLUTION_BITS.index(name)
        except ValueError:
            return -1

    @staticmethod
    def _stream_resolution_mask(entries, stream_types):
        for entry in entries:
            if not isinstance(entry, dict):
                continue
            if str(entry.get("StreamType") or "") in stream_types:
                return entry.get("ResolutionMask")
        return None

    def _av_resolution_choices(self, ability):
        info = ability.get("EncodeInfo")
        if not isinstance(info, list):
            info = ability.get("CompEncodeInfo")
        if not isinstance(info, list):
            return [], []
        main_names = self._mask_resolution_names(
            self._stream_resolution_mask(info, ("MainStream",)))
        sub_names = self._mask_resolution_names(
            self._stream_resolution_mask(
                info, ("ExtraStream", "ExtraStream2", "SubStream")))
        return main_names, sub_names

    def _encode_resolution_choices(self, chn):
        if not (0 <= chn < len(self._encode_ability)):
            return [], []
        ability = self._encode_ability[chn]
        if not isinstance(ability, dict):
            return [], []
        if self._encode_mode == "av":
            return self._av_resolution_choices(ability)
        info = ability.get("ability") if isinstance(ability.get("ability"), dict) else ability
        main_names = []
        sizes = info.get("ImageSizePerChannel")
        if isinstance(sizes, list) and sizes:
            main_names = self._mask_resolution_names(sizes[0])
        sub_names = []
        ex = info.get("ExImageSizePerChannelEx")
        entry = self._encode_entry(chn)
        main_res = ""
        if isinstance(entry, dict):
            main_format = entry.get("MainFormat") if isinstance(entry.get("MainFormat"), dict) else {}
            video = main_format.get("Video") if isinstance(main_format.get("Video"), dict) else {}
            main_res = str(video.get("Resolution") or "")
        index = self._resolution_bit_index(main_res)
        if isinstance(ex, list) and ex and isinstance(ex[0], list) and 0 <= index < len(ex[0]):
            sub_names = self._mask_resolution_names(ex[0][index])
        return main_names, sub_names

    def _encode_set_resolution_items(self, prefix, names, current=""):
        combo = self.encode_widgets[prefix]["res"]
        combo.blockSignals(True)
        combo.clear()
        if names:
            combo.addItems(names)
        else:
            combo.addItems(ENCODE_RESOLUTIONS)
        if current and combo.findText(current) < 0:
            combo.addItem(current)
        combo.setCurrentText(current)
        combo.blockSignals(False)

    def _encode_channel_changed(self, *_):
        self._encode_store_current()
        self._encode_load_channel(self.encode_channel_combo.currentData())
        self._refresh_encode_summary()

    def _encode_store_current(self):
        chn = self._encode_current
        if chn is None:
            return
        entry = self._encode_entry(chn)
        if not isinstance(entry, dict):
            return
        self._write_encode_widgets(entry, self.encode_widgets, self._encode_smart_state(chn))

    def _write_encode_widgets(self, entry, widgets, smart_state):
        for prefix, format_key in (("main", "MainFormat"), ("sub", "ExtraFormat")):
            fields = widgets[prefix]
            fmt = entry.setdefault(format_key, {})
            if not isinstance(fmt, dict):
                fmt = {}
                entry[format_key] = fmt
            video = fmt.setdefault("Video", {})
            video["Compression"] = fields["codec"].currentText().strip()
            video["Resolution"] = fields["res"].currentText().strip()
            video["FPS"] = fields["fps"].value()
            video["BitRateControl"] = fields["rc"].currentText().strip()
            video["Quality"] = fields["quality"].value()
            video["BitRate"] = fields["bitrate"].value()
            video["GOP"] = fields["gop"].value()
            fmt["VideoEnable"] = fields["video"].isChecked()
            fmt["AudioEnable"] = fields["audio"].isChecked()
            if not smart_state:
                continue
            config = smart_state.get("config")
            if not isinstance(config, dict):
                continue
            mode = smart_state.get("mode")
            index = 0 if prefix == "main" else 1
            value = fields["smart"].currentData()
            if value is None:
                value = fields["smart"].currentText()
            if mode == "v2":
                plus = config.setdefault("Smart264PlusV2", [])
                smart = config.setdefault("Smart264V2", [])
                while len(plus) <= index:
                    plus.append({})
                while len(smart) <= index:
                    smart.append({})
                if isinstance(plus[index], dict):
                    plus[index]["SmartH264Plus"] = 1 if value == "H265AI" else 0
                if isinstance(smart[index], dict):
                    smart[index]["SmartH264"] = value == "H265+"
            elif mode == "v1" and prefix == "main":
                config["SmartH264"] = value != "Off"

    def _fill_encode_tab(self, payload):
        general = payload.get("general") if isinstance(payload.get("general"), dict) else {}
        location = general.get("Location") if isinstance(general.get("Location"), dict) else {}
        video_format = str(location.get("VideoFormat") or general.get("VideoStandard") or "")
        self._encode_max_fps = 30 if video_format.strip().upper().startswith("NTSC") else 25
        ability = payload.get("encode_ability")
        self._encode_ability = ability if isinstance(ability, list) else []
        configs = payload.get("encode_channels")
        av_encode = payload.get("av_encode")
        smart = payload.get("encode_smart")
        self._encode_smart = smart if isinstance(smart, list) else []
        status = payload.get("chn_status")
        self._encode_channel_names = []
        self._encode_channel_statuses = []
        if isinstance(status, list):
            for item in status:
                self._encode_channel_names.append(
                    str(item.get("ChnName") or "").strip()
                    if isinstance(item, dict) else "")
                self._encode_channel_statuses.append(
                    str(item.get("Status") or "").strip()
                    if isinstance(item, dict) else "")
        if isinstance(configs, list) and configs:
            self._encode_mode = "nvr"
            self._encode_configs = configs
            self._encode_av_enc = None
            self._encode_av_entries = []
            entries = []
            for config in configs:
                if (isinstance(config, list) and config
                        and isinstance(config[0], dict)):
                    entries.append(config[0])
                else:
                    entries.append(None)
        elif isinstance(av_encode, (list, dict)):
            self._encode_mode = "av"
            self._encode_configs = []
            self._encode_av_enc, self._encode_av_entries = self._normalize_av_enc(av_encode)
            if self._encode_av_enc is None:
                self._encode_mode = None
                entries = []
            else:
                entries = list(self._encode_av_entries)
        else:
            self._encode_mode = None
            self._encode_configs = []
            self._encode_av_enc = None
            self._encode_av_entries = []
            entries = []
        combo = self.encode_channel_combo
        combo.blockSignals(True)
        combo.clear()
        for chn in range(len(entries)):
            combo.addItem("CAM%02d" % (chn + 1), chn)
        target = 0
        for chn, entry in enumerate(entries):
            if isinstance(entry, dict):
                target = chn
                break
        combo.setCurrentIndex(target if entries else -1)
        combo.blockSignals(False)
        self._encode_current = None
        if entries:
            self._encode_load_channel(combo.currentData())
        else:
            self._encode_load_channel(None)
        self._refresh_encode_summary()
        self._refresh_encode_status()
        self._update_encode_table_button()

    def _encode_smart_changes(self):
        changes = []
        for chn, state in enumerate(self._encode_smart):
            if not isinstance(state, dict):
                continue
            config = state.get("config")
            if not isinstance(config, dict):
                continue
            mode = state.get("mode")
            if mode in ("v1", "v2"):
                changes.append((chn, mode, config))
        return changes

    def _update_encode_table_button(self):
        button = getattr(self, "encode_table_button", None)
        if button is None:
            return
        button.setEnabled(self._connected_identity is not None
                          and self.encode_channel_combo.count() > 1)

    def _open_encode_table(self):
        if not self._encode_configs:
            self._message("No encode settings fetched yet.")
            return
        dialog = EncodeTableDialog(self, self)
        dialog.exec()

    def _encode_resolution_changed(self, *_):
        if self._encode_mode != "nvr" or self._encode_current is None:
            return
        self._encode_store_current()
        self._refresh_encode_summary()

    @staticmethod
    def _channel_status_text(value):
        text = str(value or "").strip()
        mapping = {
            "connected": "Connected",
            "offline": "Offline",
            "noconfig": "Not Configured",
            "notconfig": "Not Configured",
            "not configured": "Not Configured",
            "disconnected": "Disconnected",
        }
        return tr(mapping.get(text.casefold(), text)) if text else tr("Unknown")

    def _refresh_encode_status(self):
        grid = self.encode_status_grid
        while grid.count():
            item = grid.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.setParent(None)
                widget.deleteLater()
        statuses = self._encode_channel_statuses
        count = self.encode_channel_combo.count()
        if count <= 0:
            count = len(statuses)
        if not statuses or count <= 0:
            self.encode_status_group.setVisible(False)
            return
        for chn in range(count):
            value = statuses[chn] if chn < len(statuses) else ""
            status = self._channel_status_text(value)
            name = (self._encode_channel_names[chn]
                    if chn < len(self._encode_channel_names) else "")
            label = QLabel("CAM%02d  %s" % (chn + 1, status))
            label.setTextInteractionFlags(
                Qt.TextInteractionFlag.TextSelectableByMouse)
            details = "Channel %d" % (chn + 1)
            if name:
                details += ": %s" % name
            label.setToolTip("%s\nStatus: %s" % (details, status))
            grid.addWidget(label, chn // 2, chn % 2)
        self.encode_status_group.setVisible(True)

    def _refresh_encode_summary(self):
        grid = self.encode_summary_grid
        while grid.count():
            item = grid.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.setParent(None)
                widget.deleteLater()
        if self._encode_mode != "nvr" or not self._encode_configs:
            self.encode_summary_group.setVisible(False)
            return
        for chn in range(len(self._encode_configs)):
            entry = self._encode_entry(chn)
            if isinstance(entry, dict):
                main = entry.get("MainFormat") if isinstance(
                    entry.get("MainFormat"), dict) else {}
                extra = entry.get("ExtraFormat") if isinstance(
                    entry.get("ExtraFormat"), dict) else {}
                main_video = main.get("Video") if isinstance(
                    main.get("Video"), dict) else {}
                extra_video = extra.get("Video") if isinstance(
                    extra.get("Video"), dict) else {}
                main_res = str(main_video.get("Resolution") or "—")
                sub_res = str(extra_video.get("Resolution") or "—")
            else:
                main_res = sub_res = "—"
            name = (self._encode_channel_names[chn]
                    if chn < len(self._encode_channel_names) else "")
            label = QLabel("CAM%02d  %s / %s" % (chn + 1, main_res, sub_res))
            label.setTextInteractionFlags(
                Qt.TextInteractionFlag.TextSelectableByMouse)
            details = "Channel %d" % (chn + 1)
            if name:
                details += ": %s" % name
            label.setToolTip("%s\nMain: %s\nSub: %s" % (
                details, main_res, sub_res))
            grid.addWidget(label, chn // 2, chn % 2)
        self.encode_summary_group.setVisible(True)

    def _encode_apply(self):
        self._encode_store_current()
        if self._encode_mode == "nvr":
            chn = self._encode_current
            config = None
            if (chn is not None and 0 <= chn < len(self._encode_configs)):
                config = self._encode_configs[chn]
            channels = []
            if (isinstance(config, list) and config
                    and isinstance(config[0], dict)):
                channels.append((chn, config))
            smart = [
                change for change in self._encode_smart_changes()
                if change[0] == chn]
            if not channels and not smart:
                self._message("No encode settings to apply.")
                return
            changes = {}
            if channels:
                changes["encode_channels"] = channels
            if smart:
                changes["encode_smart"] = smart
            self._start_system_action(
                "apply", changes=changes,
                label="Applying encode settings on")
        elif self._encode_mode == "av" and self._encode_av_enc is not None:
            self._start_system_action(
                "apply",
                changes={"av_encode": self._encode_av_enc,
                         "encode_smart": self._encode_smart_changes()},
                label="Applying encode settings on")
        else:
            self._message("No encode settings fetched yet.")

    def _camera_param(self, chn):
        if chn is not None and 0 <= chn < len(self._camera_configs):
            config = self._camera_configs[chn]
            if isinstance(config, dict) and "Ret" not in config:
                return config
        return None

    def _camera_ex_param(self, chn):
        if chn is not None and 0 <= chn < len(self._camera_ex_configs):
            config = self._camera_ex_configs[chn]
            if isinstance(config, dict) and "Ret" not in config:
                return config
        return None

    def _white_light_param(self, chn):
        if chn is not None and 0 <= chn < len(self._white_light_configs):
            config = self._white_light_configs[chn]
            if isinstance(config, dict) and "Ret" not in config:
                return config
        return None

    @staticmethod
    def _widget_value(widget):
        if isinstance(widget, QCheckBox):
            return bool(widget.isChecked())
        if isinstance(widget, QComboBox):
            return widget.currentData()
        return widget.value()

    def _field_widget_values(self, widgets):
        return {
            key: self._widget_value(widget)
            for key, widget in widgets.items() if widget.isEnabled()}

    @staticmethod
    def _to_int_value(value):
        if isinstance(value, bool):
            return int(value)
        if isinstance(value, int):
            return value
        try:
            return int(str(value), 0)
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _field_read(param, field, paths):
        parent, key = paths.get(field, (None, field))
        if parent is not None:
            source = param.get(parent)
            if not isinstance(source, dict):
                return None
        else:
            source = param
        return source.get(key)

    @staticmethod
    def _field_write(param, field, value, paths):
        parent, key = paths.get(field, (None, field))
        if parent is not None:
            source = param.get(parent)
            if not isinstance(source, dict):
                source = {}
                param[parent] = source
        else:
            source = param
        if isinstance(source.get(key), str):
            try:
                value = "0x%08X" % (int(value) & 0xFFFFFFFF)
            except (TypeError, ValueError):
                pass
        source[key] = value

    def _load_field_widgets(self, widgets, param, paths):
        for key, widget in widgets.items():
            if param is None:
                widget.setEnabled(False)
                continue
            value = self._field_read(param, key, paths)
            if value is None:
                if isinstance(widget, QComboBox):
                    widget.setCurrentIndex(-1)
                widget.setEnabled(False)
                continue
            if isinstance(widget, QComboBox):
                index = widget.findData(value)
                if index < 0:
                    raw = self._to_int_value(value)
                    if raw is not None:
                        index = widget.findData(raw)
                        if index < 0:
                            widget.addItem("0x%X" % raw, raw)
                            index = widget.count() - 1
                    else:
                        widget.addItem(str(value), value)
                        index = widget.count() - 1
                widget.setCurrentIndex(index)
            elif isinstance(widget, QCheckBox):
                raw = self._to_int_value(value)
                if raw is None:
                    widget.setEnabled(False)
                    continue
                widget.setChecked(bool(raw))
            else:
                raw = self._to_int_value(value)
                if raw is None:
                    widget.setEnabled(False)
                    continue
                widget.setValue(min(max(raw, widget.minimum()), widget.maximum()))
            widget.setEnabled(True)

    def _store_field_widgets(self, widgets, param, paths):
        if param is None:
            return
        for key, widget in widgets.items():
            if not widget.isEnabled():
                continue
            if isinstance(widget, QComboBox):
                value = widget.currentData()
                if value is None:
                    continue
            elif isinstance(widget, QCheckBox):
                value = 1 if widget.isChecked() else 0
            else:
                value = widget.value()
            self._field_write(param, key, value, paths)

    def _camera_load(self, chn):
        self._camera_current = chn
        if chn is not None and 0 <= chn < len(self._camera_configs):
            self._camera_last_channel = chn
        self._load_field_widgets(
            self.camera_widgets, self._camera_param(chn), CAMERA_FIELD_PATHS)
        self._load_field_widgets(
            self.camera_ex_widgets, self._camera_ex_param(chn),
            CAMERA_EX_FIELD_PATHS)
        self._load_field_widgets(
            self.white_light_widgets, self._white_light_param(chn),
            WHITE_LIGHT_FIELD_PATHS)
        self._camera_initial = {
            "camera": self._field_widget_values(self.camera_widgets),
            "ex": self._field_widget_values(self.camera_ex_widgets),
            "white": self._field_widget_values(self.white_light_widgets),
        }
        self._camera_initial_chn = chn

    def _camera_channel_changed(self, *_):
        self._camera_store_current()
        self._camera_load(self.camera_channel_combo.currentData())

    def _camera_store_current(self):
        chn = self._camera_current
        self._store_field_widgets(
            self.camera_widgets, self._camera_param(chn),
            CAMERA_FIELD_PATHS)
        self._store_field_widgets(
            self.camera_ex_widgets, self._camera_ex_param(chn),
            CAMERA_EX_FIELD_PATHS)
        self._store_field_widgets(
            self.white_light_widgets, self._white_light_param(chn),
            WHITE_LIGHT_FIELD_PATHS)
        if chn is None or chn != self._camera_initial_chn:
            return
        dirty = self._camera_dirty.setdefault(chn, set())
        for section, widgets in (
                ("camera", self.camera_widgets),
                ("ex", self.camera_ex_widgets),
                ("white", self.white_light_widgets)):
            initial = self._camera_initial.get(section, {})
            if any(
                    widget.isEnabled()
                    and self._widget_value(widget) != initial.get(key)
                    for key, widget in widgets.items()):
                dirty.add(section)
        if not dirty:
            self._camera_dirty.pop(chn, None)

    def _fill_camera_tab(self, payload):
        configs = payload.get("camera_param")
        self._camera_configs = configs if isinstance(configs, list) else []
        if "camera_ex_param" in payload:
            ex_configs = payload.get("camera_ex_param")
            self._camera_ex_configs = (
                ex_configs if isinstance(ex_configs, list) else [])
        lights = payload.get("white_light")
        self._white_light_configs = lights if isinstance(lights, list) else []
        self._camera_indexed = (
            self._encode_mode == "nvr" or len(self._camera_configs) > 1)
        combo = self.camera_channel_combo
        combo.blockSignals(True)
        combo.clear()
        for chn in range(len(self._camera_configs)):
            combo.addItem("CAM%02d" % (chn + 1), chn)
        def valid(chn):
            return (0 <= chn < len(self._camera_configs)
                    and isinstance(self._camera_configs[chn], dict)
                    and "Ret" not in self._camera_configs[chn])

        target = 0
        for chn, config in enumerate(self._camera_configs):
            if isinstance(config, dict) and "Ret" not in config:
                target = chn
                break
        if valid(self._camera_last_channel):
            target = self._camera_last_channel
        combo.setCurrentIndex(target if self._camera_configs else -1)
        combo.blockSignals(False)
        self._camera_current = None
        self._camera_load(combo.currentData() if self._camera_configs else None)
        self._update_camera_table_button()

    def _update_camera_table_button(self):
        button = getattr(self, "camera_table_button", None)
        if button is None:
            return
        button.setEnabled(
            self._connected_identity is not None
            and self.camera_channel_combo.count() > 1)

    def _open_camera_table(self):
        self._camera_store_current()
        if not self._camera_configs:
            self._message("No camera settings fetched yet.")
            return
        dialog = CameraTableDialog(self, self)
        dialog.exec()

    def _on_camera_applied(self, results):
        self._on_system_applied(results)
        self._camera_dirty.clear()
        if self._camera_current is not None:
            self._camera_load(self._camera_current)

    def _camera_apply(self):
        self._camera_store_current()
        changes = {}
        for chn, sections in sorted(self._camera_dirty.items()):
            camera = self._camera_param(chn)
            if "camera" in sections and isinstance(camera, dict):
                changes.setdefault("camera_param", []).append((chn, camera))
            ex = self._camera_ex_param(chn)
            if "ex" in sections and isinstance(ex, dict):
                changes.setdefault("camera_ex_param", []).append((chn, ex))
            white = self._white_light_param(chn)
            if "white" in sections and isinstance(white, dict):
                command = ("Camera.WhiteLight.[%d]" % chn
                           if self._camera_indexed else "Camera.WhiteLight")
                changes.setdefault("white_light", []).append(
                    (command, white))
        if not changes:
            self._message("No camera settings changed.")
            return
        self._start_system_action(
            "apply", changes=changes, label="Applying camera settings on",
            on_applied=self._on_camera_applied)

    @staticmethod
    def _format_space(value):
        try:
            kb = int(str(value), 0)
        except (TypeError, ValueError):
            return ""
        if kb <= 0:
            return "0"
        gb = kb / (1024.0 * 1024.0)
        if gb >= 1024:
            return "%.2f TB" % (gb / 1024.0)
        if gb >= 1:
            return "%.2f GB" % gb
        return "%.1f MB" % (kb / 1024.0)

    def _fill_storage_tab(self, payload):
        raw = payload.get("storage_info")
        if isinstance(raw, dict):
            disks = raw.get("StorageInfo") if isinstance(raw.get("StorageInfo"), list) else []
        elif isinstance(raw, list):
            disks = raw
        else:
            disks = []
        rows = []
        self._storage_parts = []
        for disk in disks:
            if not isinstance(disk, dict):
                continue
            try:
                serial = int(disk.get("PlysicalNo"))
            except (TypeError, ValueError):
                serial = 0
            physical = serial + 1
            try:
                part_number = int(disk.get("PartNumber"))
            except (TypeError, ValueError):
                part_number = 0
            parts = disk.get("Partition") if isinstance(disk.get("Partition"), list) else []
            if part_number == 255:
                rows.append(("%d-1" % physical, "Unformatted", "", "", "", "", ""))
                self._storage_parts.append((serial, 0))
                continue
            for index in range(max(0, part_number)):
                part = parts[index] if index < len(parts) else {}
                if not isinstance(part, dict):
                    part = {}
                rows.append((
                    "%d-%d" % (physical, index + 1),
                    STORAGE_DRIVE_TYPES.get(
                        part.get("DirverType"), str(part.get("DirverType") or "")),
                    "Normal" if part.get("Status") == 0 else "Error",
                    self._format_space(part.get("TotalSpace")),
                    self._format_space(part.get("RemainSpace")),
                    str(part.get("NewStartTime") or ""),
                    str(part.get("NewEndTime") or "")))
                self._storage_parts.append((serial, index))
        table = self.storage_table
        table.setRowCount(len(rows))
        for row, values in enumerate(rows):
            for column, value in enumerate(values):
                table.setItem(row, column, QTableWidgetItem(value))
        table.resizeColumnsToContents()
        date_width = max(
            table.columnWidth(STORAGE_COLUMNS.index("Start")),
            table.columnWidth(STORAGE_COLUMNS.index("End")),
            table.fontMetrics().horizontalAdvance("0000-00-00 00:00:00") + 12)
        table.setColumnWidth(STORAGE_COLUMNS.index("Start"), date_width)
        table.setColumnWidth(STORAGE_COLUMNS.index("End"), date_width)
        header_height = table.horizontalHeader().height()
        row_height = table.verticalHeader().defaultSectionSize()
        table.setMaximumHeight(
            header_height + row_height * max(8, len(rows)) + table.frameWidth() * 2 + 2)
        if rows:
            table.selectRow(0)

    def _storage_selected_part(self):
        rows = self.storage_table.selectionModel().selectedRows()
        if not rows:
            self._message("Select a disk first.")
            return None
        row = rows[0].row()
        if 0 <= row < len(self._storage_parts):
            return self._storage_parts[row]
        return None

    def _storage_action(self, action, extra=None, confirm=None, label=""):
        part = self._storage_selected_part()
        if part is None:
            return
        serial, part_no = part
        if confirm:
            answer = QMessageBox.warning(
                self, "Storage",
                "%s %d-%d?" % (confirm, serial + 1, part_no + 1),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
            if answer != QMessageBox.StandardButton.Yes:
                return
        payload = {"Action": action, "SerialNo": serial, "PartNo": part_no}
        if extra:
            payload.update(extra)
        self._start_system_action(
            "storage_action", changes={"payload": payload},
            label=label or (action + " on"),
            on_applied=self._on_storage_applied)

    def _storage_set_type(self, set_type):
        self._storage_action(
            "SetType", {"Type": set_type},
            label="Setting %s on" % set_type)

    def _storage_refresh(self):
        self._start_system_action(
            "storage_info", label="Reading storage info on",
            on_fetched=self._on_storage_fetched)

    def _on_storage_fetched(self, payload):
        self._fill_storage_tab(payload)

    def _on_storage_applied(self, results):
        info = results.pop("storage_info", None)
        if info is not None:
            self._fill_storage_tab({"storage_info": info})
        reply = results.get("OPStorageManager")
        ret = reply.get("Ret") if isinstance(reply, dict) else None
        text = RESULT_CODES.get(ret)
        if ret == 100:
            self._message("Storage: OK")
        elif ret == 603:
            self._message("Storage: Ret=603 (%s)" % (text or "reboot required"))
        else:
            self._message("Storage: Ret=%s%s" % (ret, " (%s)" % text if text else ""))

    @staticmethod
    def _select_combo_value(combo, value):
        if value is None:
            return
        index = combo.findData(value)
        if index < 0:
            index = combo.findData(str(value))
        if index >= 0:
            combo.setCurrentIndex(index)

    def _load_uart_entry(self, entry, protocol_combo, baud_combo, data_combo,
                         stop_combo, parity_combo):
        widgets = (protocol_combo, baud_combo, data_combo, stop_combo, parity_combo)
        if not isinstance(entry, dict):
            for widget in widgets:
                widget.setEnabled(False)
            return
        protocol = str(entry.get("ProtocolName") or "")
        if protocol and protocol_combo.findText(protocol) < 0:
            protocol_combo.addItem(protocol, protocol)
        protocol_combo.setCurrentText(protocol)
        attribute = entry.get("Attribute") if isinstance(entry.get("Attribute"), list) else []
        values = [attribute[index] if index < len(attribute) else None for index in range(4)]
        self._select_combo_value(baud_combo, values[0])
        self._select_combo_value(parity_combo, str(values[1] or "None"))
        self._select_combo_value(data_combo, values[2])
        self._select_combo_value(stop_combo, values[3])
        for widget in widgets:
            widget.setEnabled(True)

    def _store_uart_entry(self, entry, protocol_combo, baud_combo, data_combo,
                          stop_combo, parity_combo):
        if not isinstance(entry, dict):
            return
        entry["ProtocolName"] = protocol_combo.currentData() or protocol_combo.currentText()
        attribute = entry.get("Attribute") if isinstance(entry.get("Attribute"), list) else []
        while len(attribute) < 4:
            attribute.append(0)
        try:
            attribute[0] = int(baud_combo.currentData())
        except (TypeError, ValueError):
            attribute[0] = 9600
        attribute[1] = parity_combo.currentData() or "None"
        try:
            attribute[2] = int(data_combo.currentData())
        except (TypeError, ValueError):
            attribute[2] = 8
        try:
            attribute[3] = int(stop_combo.currentData())
        except (TypeError, ValueError):
            attribute[3] = 1
        entry["Attribute"] = attribute

    def _ptz_param(self, chn):
        if chn is not None and 0 <= chn < len(self._uart_ptz or []):
            entry = self._uart_ptz[chn]
            if isinstance(entry, dict):
                return entry
        return None

    def _ptz_load(self, chn):
        self._ptz_current = chn
        entry = self._ptz_param(chn)
        self._load_uart_entry(
            entry, self.ptz_protocol_combo, self.ptz_baud_combo,
            self.ptz_databits_combo, self.ptz_stopbits_combo, self.ptz_parity_combo)
        enabled = entry is not None
        if enabled:
            try:
                address = int(entry.get("DeviceNo") or 0)
            except (TypeError, ValueError):
                address = 0
            self.ptz_address_spin.setValue(address if 0 <= address <= 255 else 0)
        self.ptz_address_spin.setEnabled(enabled)

    def _ptz_channel_changed(self, *_):
        self._ptz_store_current()
        self._ptz_load(self.ptz_channel_combo.currentData())

    def _ptz_store_current(self):
        entry = self._ptz_param(self._ptz_current)
        if entry is None:
            return
        self._store_uart_entry(
            entry, self.ptz_protocol_combo, self.ptz_baud_combo,
            self.ptz_databits_combo, self.ptz_stopbits_combo, self.ptz_parity_combo)
        entry["DeviceNo"] = int(self.ptz_address_spin.value())

    def _fill_serial_ptz_tab(self, payload):
        comm = payload.get("uart_comm")
        self._uart_comm = comm if isinstance(comm, list) and comm else None
        ptz = payload.get("uart_ptz")
        self._uart_ptz = ptz if isinstance(ptz, list) and ptz else None
        rs485 = payload.get("uart_rs485")
        self._uart_rs485 = rs485 if isinstance(rs485, list) and rs485 else None
        for combo, key in ((self.rs232_function_combo, "com_protocol"),
                           (self.ptz_protocol_combo, "ptz_protocol"),
                           (self.rs485_protocol_combo, "uart_protocol")):
            names = payload.get(key)
            if isinstance(names, list) and names:
                combo.clear()
                for name in names:
                    combo.addItem(str(name), str(name))
        comm_entry = self._uart_comm[0] if self._uart_comm else None
        self._load_uart_entry(
            comm_entry, self.rs232_function_combo, self.rs232_baud_combo,
            self.rs232_databits_combo, self.rs232_stopbits_combo, self.rs232_parity_combo)
        combo = self.ptz_channel_combo
        combo.blockSignals(True)
        combo.clear()
        for chn in range(len(self._uart_ptz or [])):
            combo.addItem("CAM%02d" % (chn + 1), chn)
        combo.setCurrentIndex(0 if self._uart_ptz else -1)
        combo.blockSignals(False)
        self._ptz_current = None
        self._ptz_load(0 if self._uart_ptz else None)
        rs485_entry = self._uart_rs485[0] if self._uart_rs485 else None
        self._load_uart_entry(
            rs485_entry, self.rs485_protocol_combo, self.rs485_baud_combo,
            self.rs485_databits_combo, self.rs485_stopbits_combo, self.rs485_parity_combo)
        if rs485_entry is not None:
            try:
                address = int(rs485_entry.get("DeviceNo") or 0)
            except (TypeError, ValueError):
                address = 0
            self.rs485_address_spin.setValue(address if 0 <= address <= 255 else 0)
        self.rs485_address_spin.setEnabled(rs485_entry is not None)

    def _start_ptz_hold(self, command):
        device = self._system_target()
        if not isinstance(device, dict):
            self._message("No device selected — pick a table row first.")
            return
        self._stop_ptz_hold()
        username, password = self._device_credentials(device)
        thread = PtzHoldThread(
            device.get("ip") or "", username, password, command,
            channel=int(self.ptz_control_channel_spin.value()),
            step=int(self.ptz_control_step_spin.value()),
            cloud_id=device.get("cloud_id") or "",
            rps=bool(device.get("rps", True)),
            port=int(device.get("tcp_port") or 34567),
            no_md5=bool(device.get("no_md5")),
            parent=self)
        self._ptz_thread = thread
        self._ptz_hold_command = command
        self._stop_session()
        thread.failed.connect(self._on_ptz_hold_failed)
        thread.finished.connect(
            lambda t=thread: self._on_ptz_hold_finished(t))
        thread.start()
        self._message("PTZ %s ..." % command)

    def _stop_ptz_hold(self, command=None):
        if command is not None and command != self._ptz_hold_command:
            return
        self._ptz_hold_command = None
        thread = self._ptz_thread
        if thread is not None:
            thread.stop()

    def _on_ptz_hold_finished(self, thread):
        if thread is self._ptz_thread:
            self._ptz_thread = None
            self._ptz_hold_command = None
            self._sync_session_monitor()
        thread.deleteLater()

    def _on_ptz_hold_failed(self, text):
        self._message("PTZ: %s" % text)

    def _ptz_control(self, command, preset=-1, step=None, tour=0, pulse=False):
        device = self._system_target()
        if not isinstance(device, dict):
            self._message("No device selected — pick a table row first.")
            return
        if step is None:
            step = self.ptz_control_step_spin.value()
        changes = {
            "command": command,
            "channel": int(self.ptz_control_channel_spin.value()),
            "step": int(step),
            "preset": int(preset),
            "tour": int(tour),
            "pulse": bool(pulse),
        }
        self._start_system_action(
            "ptz_control", changes=changes, label="PTZ %s on" % command)

    def _netip_key(self, key):
        device = self._system_target()
        if not isinstance(device, dict):
            self._message("No device selected — pick a table row first.")
            return
        self._start_system_action(
            "keyboard", changes={"key": key},
            label="NETIP key %s on" % key)

    def _serial_ptz_apply(self):
        self._ptz_store_current()
        changes = {}
        if self._uart_comm:
            self._store_uart_entry(
                self._uart_comm[0], self.rs232_function_combo, self.rs232_baud_combo,
                self.rs232_databits_combo, self.rs232_stopbits_combo,
                self.rs232_parity_combo)
            changes["uart_comm"] = self._uart_comm
        if self._uart_ptz:
            changes["uart_ptz"] = self._uart_ptz
        if self._uart_rs485:
            self._store_uart_entry(
                self._uart_rs485[0], self.rs485_protocol_combo, self.rs485_baud_combo,
                self.rs485_databits_combo, self.rs485_stopbits_combo,
                self.rs485_parity_combo)
            self._uart_rs485[0]["DeviceNo"] = int(self.rs485_address_spin.value())
            changes["uart_rs485"] = self._uart_rs485
        if not changes:
            self._message("No serial/PTZ settings to apply.")
            return
        self._start_system_action(
            "apply", changes=changes, label="Applying serial/PTZ settings on")

    def _fill_users_tab(self, payload):
        users_reply = payload.get("users") if isinstance(payload.get("users"), dict) else {}
        self._users = users_reply.get("Users") if isinstance(
            users_reply.get("Users"), list) else []
        groups_reply = payload.get("groups") if isinstance(payload.get("groups"), dict) else {}
        self._groups = groups_reply.get("Groups") if isinstance(
            groups_reply.get("Groups"), list) else []
        authorities_reply = payload.get("authority_list") if isinstance(
            payload.get("authority_list"), dict) else {}
        authorities = authorities_reply.get("AuthorityList")
        if isinstance(authorities, list) and authorities:
            self._authorities = authorities
        table = self.users_table
        table.setRowCount(len(self._users))
        for row, user in enumerate(self._users):
            if not isinstance(user, dict):
                user = {}
            values = (str(row + 1), str(user.get("Name") or ""),
                      str(user.get("Group") or ""))
            for column, value in enumerate(values):
                table.setItem(row, column, QTableWidgetItem(value))
        table.resizeColumnsToContents()
        if self._users:
            table.selectRow(0)
        groups = self.groups_table
        groups.setRowCount(len(self._groups))
        for row, group in enumerate(self._groups):
            if not isinstance(group, dict):
                group = {}
            values = (str(row + 1), str(group.get("Name") or ""))
            for column, value in enumerate(values):
                groups.setItem(row, column, QTableWidgetItem(value))
        groups.resizeColumnsToContents()
        if self._groups:
            groups.selectRow(0)

    def _selected_user(self):
        rows = self.users_table.selectionModel().selectedRows()
        if not rows:
            self._message("Select a user first.")
            return None
        row = rows[0].row()
        if 0 <= row < len(self._users):
            user = self._users[row]
            if isinstance(user, dict):
                return user
        return None

    def _selected_group(self):
        rows = self.groups_table.selectionModel().selectedRows()
        if not rows:
            self._message("Select a group first.")
            return None
        row = rows[0].row()
        if 0 <= row < len(self._groups):
            group = self._groups[row]
            if isinstance(group, dict):
                return group
        return None

    def _group_authorities(self, name):
        for group in self._groups:
            if isinstance(group, dict) and str(group.get("Name")) == name:
                authorities = group.get("AuthorityList")
                if isinstance(authorities, list):
                    return authorities
        return []

    def _group_authorities_for(self, name):
        for group in self._groups:
            if isinstance(group, dict) and str(group.get("Name")) == name:
                authorities = group.get("AuthorityList")
                return set(authorities) if isinstance(authorities, list) else set()
        return None

    def _filter_user_authorities(self, values):
        allowed = self._group_authorities_for(values.get("group"))
        if allowed is not None:
            values["authority"] = [
                item for item in values.get("authority") or []
                if item in allowed]
        return values

    def _user_add(self):
        if not self._groups:
            self._message("No groups available.")
            return
        dialog = UserDialog(self, self._groups, self._authorities)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        values = self._filter_user_authorities(dialog.values())
        if not values["name"]:
            self._message("User name is required.")
            return
        if len(values["name"]) > 16:
            self._message("User name is too long (max 16).")
            return
        if values["name"].casefold() in (
                "admin", "administrator", "guest", "root", "system"):
            self._message("Invalid user name.")
            return
        if any(
                str(user.get("Name") or "").casefold()
                == values["name"].casefold()
                for user in self._users if isinstance(user, dict)):
            self._message("User already exists.")
            return
        if not values["password"]:
            self._message("Password is required.")
            return
        if values["password"] != values["confirm"]:
            self._message("Passwords do not match.")
            return
        self._start_system_action(
            "user_add", changes={"values": values},
            label="Adding user on", on_applied=self._on_users_applied)

    def _user_modify(self):
        user = self._selected_user()
        if user is None:
            return
        dialog = UserDialog(self, self._groups, self._authorities, user=user)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        values = self._filter_user_authorities(dialog.values())
        if not values["name"]:
            self._message("User name is required.")
            return
        self._start_system_action(
            "user_modify",
            changes={"values": values, "user": dict(user),
                     "original": str(user.get("Name") or "")},
            label="Modifying user on", on_applied=self._on_users_applied)

    def _user_delete(self):
        user = self._selected_user()
        if user is None:
            return
        if user.get("Reserved") or str(user.get("Name")) == "admin":
            self._message("This user cannot be deleted.")
            return
        answer = QMessageBox.warning(
            self, "Users", "Delete user %s?" % user.get("Name"),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if answer != QMessageBox.StandardButton.Yes:
            return
        self._start_system_action(
            "user_delete", changes={"values": {"name": str(user.get("Name") or "")}},
            label="Deleting user on", on_applied=self._on_users_applied)

    def _user_password(self):
        user = self._selected_user()
        if user is None:
            return
        name = str(user.get("Name") or "")
        dialog = PasswordDialog(name, self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        old_password, new_password = dialog.values()
        if not new_password:
            self._message("New password is empty.")
            return
        self._start_system_action(
            "user_password",
            changes={"values": {"name": name, "old": old_password, "new": new_password}},
            label="Changing password on", on_applied=self._on_users_applied)

    def _group_add(self):
        dialog = GroupDialog(self, self._authorities)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        values = dialog.values()
        if not values["name"]:
            self._message("Group name is required.")
            return
        self._start_system_action(
            "group_add", changes={"values": values},
            label="Adding group on", on_applied=self._on_users_applied)

    def _group_modify(self):
        group = self._selected_group()
        if group is None:
            return
        dialog = GroupDialog(self, self._authorities, group=group)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        values = dialog.values()
        if not values["name"]:
            self._message("Group name is required.")
            return
        self._start_system_action(
            "group_modify",
            changes={"values": values, "original": str(group.get("Name") or "")},
            label="Modifying group on", on_applied=self._on_users_applied)

    def _group_delete(self):
        group = self._selected_group()
        if group is None:
            return
        name = str(group.get("Name") or "")
        if name in ("admin", "user"):
            self._message("This group cannot be deleted.")
            return
        if any(isinstance(user, dict) and str(user.get("Group")) == name
               for user in self._users):
            self._message("Group is in use.")
            return
        answer = QMessageBox.warning(
            self, "Users", "Delete group %s?" % name,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if answer != QMessageBox.StandardButton.Yes:
            return
        self._start_system_action(
            "group_delete", changes={"values": {"name": name}},
            label="Deleting group on", on_applied=self._on_users_applied)

    def _users_refresh(self):
        self._start_system_action(
            "users_info", label="Reading users on",
            on_fetched=self._on_users_fetched)

    def _on_users_fetched(self, payload):
        self._fill_users_tab(payload)

    def _on_users_applied(self, results):
        if "users" in results or "groups" in results:
            self._fill_users_tab({
                "users": results.get("users"), "groups": results.get("groups")})
        for key in ("user_add", "user_modify", "user_delete", "user_password",
                    "group_add", "group_modify", "group_delete"):
            reply = results.get(key)
            if not isinstance(reply, dict):
                continue
            ret = reply.get("Ret")
            text = RESULT_CODES.get(ret)
            if ret == 100:
                self._message("Users: OK")
            else:
                self._message("Users: Ret=%s%s" % (ret, " (%s)" % text if text else ""))
            return

    def _system_sync_time(self):
        self._start_system_action("sync_time", label="Syncing time on")

    @staticmethod
    def _app_dir():
        """Folder the app runs from (the PyInstaller onedir folder when frozen)."""
        return APP_DIR

    def add_tab(self, widget, title, *, device=True, fetch_keys=(),
                on_save=None, on_activated=None, scroll=True,
                clear_on_disconnect=False):
        """Insert a tab supplied by a local extension before Settings.

        ``fetch_keys`` requests the same device data as built-in tabs,
        ``on_save`` handles the Save button, and ``on_activated`` runs when
        the tab is opened. Set ``device=False`` for tabs that do not depend
        on a connection.
        """
        if not isinstance(widget, QWidget):
            raise TypeError("add_tab() requires a QWidget")
        title = str(title or "").strip() or "Extension"
        keys = fetch_keys
        if isinstance(keys, str):
            keys = (keys,)
        keys = tuple(str(key) for key in (keys or ()) if str(key))
        info = {
            "device": bool(device),
            "fetch_keys": keys,
            "on_save": on_save if callable(on_save) else None,
            "on_activated": (on_activated if callable(on_activated) else None),
            "clear_on_disconnect": bool(clear_on_disconnect),
        }
        self._private_tabs[widget] = info
        if not scroll:
            widget.setProperty("xm_tab_no_scroll", True)
        panel = widget
        if (scroll and getattr(self, "_device_tabs_scrollable", False)
                and not widget.property("xm_tab_no_scroll")):
            panel = self._scrollable_tab(widget)
        settings = getattr(self, "_settings_scroll", None)
        position = self.tabs.indexOf(settings) if settings is not None else -1
        if position < 0:
            position = self.tabs.count()
        self.tabs.insertTab(position, panel, title)
        if device and self._connected_identity is None:
            for child in widget.findChildren(QWidget):
                child.setEnabled(False)
        return widget

    def add_system_button(self, text, callback, tooltip=""):
        """Append a local/private action below the System tab buttons."""
        grid = getattr(self, "system_buttons_grid", None)
        if grid is None:
            return None
        button = QPushButton(text)
        if tooltip:
            button.setToolTip(tooltip)
        button.setMaximumWidth(84)
        button.clicked.connect(callback)
        grid.addWidget(button, grid.rowCount(), 0)
        button.setEnabled(
            getattr(self, "_connected_identity", None) is not None)
        return button

    def _open_app_dir(self):
        path = self._app_dir()
        if not os.path.isdir(path):
            path = os.path.expanduser("~")
        try:
            if sys.platform.startswith("win") and hasattr(os, "startfile"):
                os.startfile(path)
            elif sys.platform == "darwin":
                subprocess.Popen(
                    ["open", path], stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL)
            else:
                subprocess.Popen(
                    ["xdg-open", path], stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL)
        except OSError as error:
            self._message("Cannot open %s: %s" % (path, error))

    def _config_dir(self):
        if getattr(sys, "frozen", False):
            base = os.path.dirname(os.path.abspath(sys.executable))
            path = os.path.join(base, "cfgs")
            try:
                os.makedirs(path, exist_ok=True)
                probe = os.path.join(path, ".writable")
                with open(probe, "w"):
                    pass
                os.remove(probe)
                return path
            except OSError:
                pass
            base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
            path = os.path.join(base, "xmdm3", "cfgs")
        else:
            path = os.path.join(HERE, "cfgs")
        try:
            os.makedirs(path, exist_ok=True)
        except OSError:
            pass
        return path

    def _export_config(self):
        device = self._system_target()
        if not isinstance(device, dict):
            self._message("No device selected — pick a table row first.")
            return
        self._start_system_action(
            "config_export", device=device, label="Exporting config from",
            on_applied=self._on_config_exported)

    def _on_config_exported(self, results):
        data = results.get("config_export")
        if not isinstance(data, (bytes, bytearray)):
            self._message("Config export failed: %s" % (results,))
            return
        info = {}
        if isinstance(self._fetched_payload, dict):
            info = self._fetched_payload.get("system") or {}

        def clean(value, fallback):
            value = "".join(ch for ch in str(value)
                            if ch.isalnum() or ch in "._-")
            return value or fallback

        hardware = clean(info.get("HardWare") or self.system_hardware_edit.text(),
                         "device")
        software = str(info.get("SoftWareVersion")
                       or self.system_software_edit.text()).strip()
        parts = software.split(".", 3)
        build = clean(parts[3][:8] if len(parts) > 3 else software[:8], "build")
        device = self._system_target() or {}
        serial = clean(info.get("SerialNo") or device.get("sn")
                       or device.get("cloud_id"), "nosn")
        filename = "%s-%s-%s-%s.cfg" % (
            hardware, build, serial, time.strftime("%Y%m%d%H%M%S"))
        path = os.path.join(self._config_dir(), filename)
        try:
            with open(path, "wb") as handle:
                handle.write(bytes(data))
        except OSError as error:
            self._message("Config export failed: %s" % error)
            return
        self._message("Config exported to %s" % path)

    def _import_config(self):
        device = self._system_target()
        if not isinstance(device, dict):
            self._message("No device selected — pick a table row first.")
            return
        path, _ = QFileDialog.getOpenFileName(
            self, "Import config", self._config_dir(), "Config files (*.cfg)")
        if not path:
            return
        try:
            with open(path, "rb") as handle:
                data = handle.read()
        except OSError as error:
            self._message("Config import failed: %s" % error)
            return
        self._start_system_action(
            "config_import", device=device,
            changes={"data": data},
            label="Importing config to",
            on_applied=lambda results, dev=device: self._on_config_imported(
                results, dev))

    def _on_config_imported(self, results, device=None):
        reply = results.get("config_import")
        ret = reply.get("Ret") if isinstance(reply, dict) else None
        text = RESULT_CODES.get(ret)
        if reply is None:
            self._message("Config imported — device is restarting.")
        elif ret == 100:
            self._message("Config imported.")
        elif ret in (150, 603):
            self._message("Config imported — restart required.")
        else:
            self._message("Config import: Ret=%s%s" % (
                ret, " (%s)" % text if text else ""))

    def _check_reboot_required(self, results, device=None):
        if not results_need_reboot(results):
            return False
        self._restart_required(device)
        return True

    def _restart_required(self, device=None):
        message = "The device must be restarted for the changes to take effect."
        if device is None:
            device = self._system_target()
        if not isinstance(device, dict):
            self._message(message)
            return
        answer = QMessageBox.question(
            self, "Restart required",
            "%s\n\nReboot %s now?" % (message, device.get("ip") or ""),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes)
        if answer == QMessageBox.StandardButton.Yes:
            self._start_system_action(
                "reboot", device=device, label="Rebooting")
        else:
            self._message(message)

    def _reset_config(self):
        device = self._system_target()
        if not isinstance(device, dict):
            self._message("No device selected — pick a table row first.")
            return
        dialog = ResetConfigDialog(self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        if dialog.full_reset:
            warning = ("Full reset to factory defaults on %s?\n\n"
                       "Accounts and network settings are kept; the device will "
                       "need a restart." % (device.get("ip") or ""))
        else:
            warning = "Reset the selected config sections on %s?" % (
                device.get("ip") or "")
        answer = QMessageBox.warning(
            self, "Reset config", warning,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if answer != QMessageBox.StandardButton.Yes:
            return
        self._start_system_action(
            "reset_config", changes={"config": dialog.payload()},
            label="Resetting config on",
            on_applied=lambda results, dev=device: self._on_reset_applied(
                results, dev))

    def _on_reset_applied(self, results, device=None):
        reply = results.get("OPDefaultConfig")
        ret = reply.get("Ret") if isinstance(reply, dict) else None
        if reply is None:
            self._message("Config reset — device is restarting.")
        elif ret == 100:
            self._message("Config reset done.")
        elif ret in (150, 603):
            self._message("Config reset — restart required.")
        else:
            text = RESULT_CODES.get(ret)
            self._message("Config reset: Ret=%s%s" % (
                ret, " (%s)" % text if text else ""))

    def _show_capabilities(self):
        device = self._system_target()
        if not isinstance(device, dict):
            self._message("No device selected — pick a table row first.")
            return
        self._start_system_action(
            "capabilities", device=device,
            label="Reading capabilities from",
            on_fetched=self._on_capabilities_fetched)

    def _on_capabilities_fetched(self, payload):
        device = self._system_target()
        label = ""
        if isinstance(device, dict):
            label = str(device.get("ip") or device.get("cloud_id") or "")
        capabilities = payload.get("system_function") if isinstance(
            payload, dict) else None
        dialog = CapabilitiesDialog(capabilities, label, self)
        dialog.exec()

    def _recovery_image(self):
        dialog = RecoveryDialog(self)
        dialog.exec()

    def _dump_image(self):
        dialog = DumpDialog(self)
        dialog.exec()

    def _view_logs(self):
        device = self._system_target()
        if not isinstance(device, dict):
            self._message("No device selected — pick a table row first.")
            return
        if self._logs_dialog is not None:
            self._logs_dialog.show()
            self._logs_dialog.raise_()
            self._logs_dialog.activateWindow()
            return
        name = device.get("ip") or device.get("cloud_id") or ""
        dialog = DeviceLogsDialog(name, self)
        dialog.refresh_requested.connect(self._request_logs)
        dialog.finished.connect(
            lambda _result, d=dialog: self._forget_logs_dialog(d))
        self._logs_dialog = dialog
        dialog.show()
        dialog.raise_()
        dialog.activateWindow()
        dialog.refresh()

    def _forget_logs_dialog(self, dialog):
        if self._logs_dialog is dialog:
            self._logs_dialog = None
        self._logs_pending = False
        dialog.deleteLater()

    def _request_logs(self, begin, end):
        self._logs_pending = True
        self._start_system_action(
            "logs", label="Reading logs from",
            changes={"begin": begin, "end": end},
            on_fetched=self._on_logs_fetched)

    def _on_logs_fetched(self, payload):
        self._logs_pending = False
        reply = payload.get("logs")
        logs = reply.get("OPLogQuery") if isinstance(reply, dict) else None
        if not isinstance(logs, list):
            self._message("No logs returned.")
            if self._logs_dialog is not None:
                self._logs_dialog.set_error(tr("No logs returned."))
            return
        if self._logs_dialog is not None:
            self._logs_dialog.set_logs(logs)

    def _erase_logs(self):
        device = self._system_target()
        if not isinstance(device, dict):
            self._message("No device selected — pick a table row first.")
            return
        answer = QMessageBox.question(
            self, "Erase logs",
            "Erase all logs on %s?" % (device.get("ip") or ""))
        if answer != QMessageBox.StandardButton.Yes:
            return
        self._start_system_action("erase_logs", label="Erasing logs on")

    def _browse_firmware(self):
        settings = QSettings("xmdm3", "xmdms")
        current = self.network_upgrade_file_edit.text().strip()
        start_dir = os.path.dirname(current) or settings.value(
            "firmware_dir", "", type=str)
        path, _ = QFileDialog.getOpenFileName(
            self, "Select firmware file", start_dir, "Firmware files (*.bin)")
        if path:
            self.network_upgrade_file_edit.setText(path)
            settings.setValue("firmware_dir", os.path.dirname(path))

    def _upgrade_firmware(self):
        path = self.network_upgrade_file_edit.text().strip()
        if not path:
            self._browse_firmware()
            path = self.network_upgrade_file_edit.text().strip()
        if not path:
            return
        checked = self.model.checked_devices()
        if self._connected_identity is None and checked:
            devices = checked
        else:
            device = self._system_target()
            if not isinstance(device, dict):
                self._message("Check at least one device first.")
                return
            devices = [device]
        self._upgrade_devices(devices, path)

    def _upgrade_devices(self, devices, path):
        if self._upgrade_active or self._upgrade_threads:
            self._message("Firmware upgrade is already running.")
            return
        if not devices:
            self._message("Check at least one device first.")
            return
        def shown_version(device):
            # The table displays at most 18 characters of the version.
            value = str(device.get("version") or "").strip()
            return value[:18] if value else "unknown"

        versions = {shown_version(device) for device in devices}
        if len(versions) > 1:
            details = "\n".join(
                "%s: %s" % (
                    device.get("ip") or device.get("cloud_id") or "?",
                    shown_version(device))
                for device in devices)
            answer = QMessageBox.warning(
                self, "Firmware versions",
                "Selected devices have different firmware versions:\n\n%s"
                "\n\nContinue with the same firmware file anyway?" % details,
                QMessageBox.StandardButton.Yes
                | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No)
            if answer != QMessageBox.StandardButton.Yes:
                return
        if len(devices) == 1:
            target = devices[0].get("ip") or "1 device"
        else:
            target = "%d devices" % len(devices)
        answer = QMessageBox.question(
            self, "Upgrade firmware",
            "Upload %s to %s?\n\n"
            "The selected devices will upgrade and reboot." % (
                os.path.basename(path), target))
        if answer != QMessageBox.StandardButton.Yes:
            return
        self._pause_search()
        self._upgrade_filename = path
        self._upgrade_queue = list(devices)
        self._upgrade_total = len(devices)
        self._upgrade_done = 0
        self._upgrade_failed = 0
        self._upgrade_active = True
        for device in devices:
            identity = DeviceTableModel.identity(device)
            self.model.set_provision_state(identity, "active")
            self.model.set_progress(identity, 0)
        self._update_upgrade_controls()
        self._message("Upgrading firmware on %d device(s) ..." % len(devices))
        self._start_next_upgrade_job()

    def _release_upgrade_slot(self, identity):
        """Free one upload slot as soon as the device starts flashing."""
        if identity not in self._upgrade_uploading:
            return
        self._upgrade_uploading.discard(identity)
        self._start_next_upgrade_job()

    def _start_next_upgrade_job(self):
        # Only uploads consume bandwidth; device-side flashing can continue
        # in the background while the freed slot starts another upload.
        while (self._upgrade_queue
               and len(self._upgrade_uploading) < MAX_PARALLEL_UPLOADS):
            device = self._upgrade_queue.pop(0)
            identity = DeviceTableModel.identity(device)
            self.model.set_provision_state(identity, "active")
            self.model.set_progress(identity, 0)
            self._upgrade_uploading.add(identity)
            username, password = self._device_credentials(device)
            thread = NetipThread(
                "upgrade",
                device.get("ip") or "",
                username,
                password,
                cloud_id=device.get("cloud_id") or "",
                rps=bool(device.get("rps", True)),
                changes={"filename": self._upgrade_filename},
                port=int(device.get("tcp_port") or 34567),
                parent=self,
                no_md5=bool(device.get("no_md5")))
            thread.progress.connect(
                lambda text, dev=device:
                self._on_upgrade_progress(dev, text))
            thread.applied.connect(
                lambda payload, dev=device:
                self._on_upgrade_result(dev, payload))
            thread.failed.connect(
                lambda text, dev=device:
                self._on_upgrade_failed(dev, text))
            thread.finished.connect(
                lambda t=thread, dev=device:
                self._on_upgrade_finished(t, dev))
            thread.finished.connect(thread.deleteLater)
            self._upgrade_threads.append(thread)
            thread.start()
        if not self._upgrade_queue and not self._upgrade_threads:
            self._upgrade_active = False
            self._update_upgrade_controls()
            self._message("Firmware upgrade done: %d ok, %d failed." % (
                self._upgrade_done, self._upgrade_failed))
            self._resume_search()

    def _on_upgrade_progress(self, device, text):
        identity = DeviceTableModel.identity(device)
        label = device.get("ip") or device.get("cloud_id") or "device"
        message = str(text or "").strip()
        if message:
            lower = message.lower()
            match = re.search(r"(\d+(?:\.\d+)?)\s*%", message)
            if match:
                try:
                    percent = float(match.group(1))
                except ValueError:
                    percent = 0.0
                if lower.startswith("uploading"):
                    percent *= 0.5
                elif lower.startswith("upgrading"):
                    percent = 50.0 + percent * 0.5
                    self._release_upgrade_slot(identity)
                self.model.set_progress(identity, int(round(percent)))
            elif lower.startswith("upgrading"):
                self._release_upgrade_slot(identity)
            self._message("Upgrading %s: %s" % (label, message))

    def _on_upgrade_result(self, device, payload):
        identity = DeviceTableModel.identity(device)
        self._release_upgrade_slot(identity)
        label = device.get("ip") or identity
        result = payload.get("Upgrade") if isinstance(payload, dict) else None
        ret = result.get("Ret") if isinstance(result, dict) else None
        if result is None or ret == 515:
            self._upgrade_done += 1
            self.model.set_progress(identity, 100)
            self.model.set_provision_state(identity, "ok")
            self._message("Firmware upgraded on %s — device is rebooting." % label)
            if self._connected_identity == identity:
                self._upgrade_disconnect.add(identity)
        else:
            self._upgrade_failed += 1
            self.model.set_provision_state(identity, "failed")
            self._message("Firmware upgrade on %s failed: Ret=%s (%s)" % (
                label, ret, RESULT_CODES.get(ret, "unknown")))

    def _on_upgrade_failed(self, device, text):
        identity = DeviceTableModel.identity(device)
        self._release_upgrade_slot(identity)
        self._upgrade_failed += 1
        self.model.set_provision_state(identity, "failed")
        self._message("Firmware upgrade on %s failed: %s" % (
            device.get("ip") or identity, text))

    def _on_upgrade_finished(self, thread, device):
        if thread in self._upgrade_threads:
            self._upgrade_threads.remove(thread)
        identity = DeviceTableModel.identity(device)
        self._upgrade_uploading.discard(identity)
        self.model.clear_progress(identity)
        if identity in self._upgrade_disconnect:
            self._upgrade_disconnect.discard(identity)
            if self._connected_identity == identity:
                self._drop_connection("Upgrade complete — disconnected.")
        self._start_next_upgrade_job()

    def _cloud_upgrade(self):
        device = self._system_target()
        if not isinstance(device, dict):
            self._message("No device selected — pick a table row first.")
            return
        self._start_system_action(
            "cloud_upgrade_list", label="Checking cloud upgrade for",
            device=device, on_fetched=self._on_cloud_versions)

    @staticmethod
    def _version_payload_has_text(value):
        """True when a version payload contains at least one non-empty field."""
        if isinstance(value, str):
            return bool(value.strip())
        if isinstance(value, dict):
            return any(
                MainWindow._version_payload_has_text(child)
                for key, child in value.items()
                if key not in ("Ret", "SessionID", "Name"))
        if isinstance(value, list):
            return any(
                MainWindow._version_payload_has_text(child)
                for child in value)
        return False

    def _on_cloud_versions(self, payload):
        reply = (payload.get("version_list")
                 if isinstance(payload, dict) else None)
        if not isinstance(reply, dict):
            self._message("Cloud upgrade: error searching for update.")
            return
        ret = reply.get("Ret")
        if isinstance(ret, int) and ret != 100:
            self._message(
                "Cloud upgrade: error searching for update (Ret=%s)." % ret)
            return
        version = reply.get("OPVersionList")
        if not self._version_payload_has_text(version):
            self._message("Cloud upgrade: error searching for update.")
            return
        text = json.dumps(version, indent=2, ensure_ascii=False)
        if len(text) > 1200:
            text = text[:1200] + " ..."
        answer = QMessageBox.question(
            self, "Cloud upgrade", "Start cloud upgrade?\n\n%s" % text)
        if answer != QMessageBox.StandardButton.Yes:
            return
        self._start_system_action(
            "cloud_upgrade_apply", changes={"version": version},
            label="Starting cloud upgrade on",
            on_applied=self._on_cloud_upgrade_started)

    def _on_cloud_upgrade_started(self, results):
        reply = results.get("OPReqVersion")
        ret = reply.get("Ret") if isinstance(reply, dict) else None
        self._message("Cloud upgrade: Ret=%s (%s)" % (
            ret, RESULT_CODES.get(ret, "unknown")))

    def _open_channels(self):
        device = self._system_target()
        if not isinstance(device, dict):
            self._message("No device selected — pick a table row first.")
            return
        if self._channels_dialog is not None:
            self._channels_dialog.close()
            self._channels_dialog.deleteLater()
            self._channels_dialog = None
        username, password = self._device_credentials(device)
        dialog = DigitalChannelsDialog(
            device, username, password, parent=self)
        self._channels_dialog = dialog
        dialog.show()
        self._message("Digital channels: %s" % (device.get("ip") or ""))

    def _open_system_ipc_upgrade(self):
        device = self._system_target()
        if not isinstance(device, dict):
            self._message("No device selected — pick a table row first.")
            return
        kind = self._device_kind(device)
        if kind is None:
            self._message(
                "Device type is unknown; connect and fetch settings first.")
            return
        if kind in (0, 7):
            self._message(
                "IPC Upgrade is only available through an NVR or DVR.")
            return
        for child in self.findChildren(IpcUpgradeDialog):
            child.raise_()
            child.activateWindow()
            return
        username, password = self._device_credentials(device)
        dialog = IpcUpgradeDialog(
            device, username, password, parent=self)
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        dialog.show()
        self._message("IPC upgrade: %s" % (device.get("ip") or ""))

    def _system_reboot(self):
        device = self._system_target()
        if not isinstance(device, dict):
            self._message("No device selected — pick a table row first.")
            return
        answer = QMessageBox.question(
            self, "Reboot device", "Reboot %s?" % (device.get("ip") or ""))
        if answer != QMessageBox.StandardButton.Yes:
            return
        self._start_system_action("reboot", label="Rebooting")

    def _on_system_fetched(self, payload, quiet=False):
        sender = self.sender()
        if isinstance(sender, NetipThread) and sender is not self._netip_thread:
            return
        if "system_time" in payload:
            self._set_system_time_fields(payload.get("system_time"))
        merged = dict(self._fetched_payload or {})
        merged.update(payload)
        payload = merged
        self._system_payload = merged
        self._fetched_payload = merged
        self._fetched_keys.update(payload.keys())
        info = payload.get("system") if isinstance(payload.get("system"), dict) else {}
        common = payload.get("common") if isinstance(payload.get("common"), dict) else {}
        general = payload.get("general") if isinstance(payload.get("general"), dict) else {}
        device_desc = payload.get("device_desc") if isinstance(
            payload.get("device_desc"), dict) else {}
        target = self._system_target()
        self._fetched_identity = (
            DeviceTableModel.identity(target) if isinstance(target, dict) else None)
        if isinstance(target, dict) and common:
            raw = target.get("raw") or {}
            raw.update(common)
            for key in ("SoftWareVersion", "BuildTime", "DeviceType", "SerialNo"):
                if info.get(key) is not None:
                    raw[key] = info.get(key)
            target["raw"] = raw
            target["mac"] = common.get("MAC") or target.get("mac") or ""
            target["host_name"] = (common.get("HostName") or info.get("HardWare")
                                   or target.get("host_name") or "")
            target["version"] = str(info.get("SoftWareVersion")
                                    or target.get("version") or "")
            target["build_date"] = normalize_build_time(
                info.get("BuildTime") or target.get("build_date"))
            login_type = payload.get("login_device_type")
            if login_type:
                raw["LoginDeviceType"] = login_type
            if target.get("device_type") is None:
                target["device_type"] = (info.get("DeviceType")
                                         if info.get("DeviceType") is not None
                                         else common.get("DeviceType"))
                if target["device_type"] is None and login_type:
                    # Some HVR/NVR firmware omits DeviceType from SystemInfo
                    # and NetWork.NetCommon; the login reply still has it.
                    target["device_type"] = login_type
            target["http_port"] = common.get("HttpPort") or target.get("http_port")
            # Keep the port used to reach the device. Behind port forwarding
            # it differs from the device's internal TCPPort, and overwriting
            # it here would make later connections use the wrong port.
            self.model.upsert(target)
        network_keys = ("common", "dhcp", "adaptive", "dns", "smartnet", "wifi",
                        "rtsp", "online_upgrade", "upnp", "onvif_pwd", "pms", "ntp",
                        "pubcfg", "caps", "force_dhcp", "disable_xm_server", "nat",
                        "ability", "oemcfg")
        if any(key in payload for key in network_keys):
            self._fill_network_from_fetch(
                common, payload.get("dhcp"), payload.get("adaptive"),
                payload.get("dns"), payload.get("smartnet"), general,
                payload.get("wifi"), payload.get("rtsp"),
                payload.get("online_upgrade"), payload.get("upnp"),
                payload.get("onvif_pwd"), payload.get("pms"), payload.get("ntp"),
                payload.get("pubcfg"), payload.get("caps"),
                payload.get("force_dhcp"), payload.get("disable_xm_server"),
                payload.get("nat"), payload.get("ability"), payload.get("oemcfg"))

        languages = payload.get("languages")
        if isinstance(languages, list) and languages:
            self.system_language_combo.blockSignals(True)
            self.system_language_combo.clear()
            self.system_language_combo.addItems([str(item) for item in languages])
            self.system_language_combo.blockSignals(False)
        if any(key in payload for key in ("system", "common", "chn_status")):
            self.system_hardware_edit.setText(str(info.get("HardWare") or ""))
            self.system_software_edit.setText(str(info.get("SoftWareVersion") or ""))
            cloud = ""
            if isinstance(target, dict):
                cloud = str(target.get("cloud_id") or "")
            if not cloud:
                for key in ("CloudID", "CloudId", "P2PID", "P2PId", "UUID",
                            "CloudCode", "SerialNo", "SerialNumber", "SN"):
                    value = info.get(key) or common.get(key)
                    if value:
                        cloud = str(value)
                        break
            self.system_cloud_edit.setText(cloud)
            self.system_build_edit.setText(
                normalize_build_time(info.get("BuildTime")))
            device_type = info.get("DeviceType")
            if device_type is None:
                device_type = common.get("DeviceType")
            if device_type is None:
                device_type = payload.get("login_device_type")
            self.system_type_edit.setText(
                "" if device_type is None else self._device_type_name(device_type))
            age_source = info.get("BuildTime") or (
                target.get("build_date") if isinstance(target, dict) else "")
            self._age_build_time = age_source
            runtime = info.get("DeviceRunTime")
            runtime_text = format_device_runtime(runtime)
            if runtime_text:
                try:
                    minutes = (int(runtime, 16) if isinstance(runtime, str)
                               and runtime.strip().lower().startswith("0x")
                               else int(runtime))
                except (TypeError, ValueError):
                    minutes = None
                self._age_runtime = (minutes, time.time()) if minutes is not None else None
            else:
                self._age_runtime = None
            self.system_age_edit.setText(
                runtime_text or format_device_age(age_source))
            channels = (common.get("ChannelNum") or info.get("VideoInChannel")
                        or info.get("ChannelNum"))
            if not channels:
                status = payload.get("chn_status")
                if isinstance(status, list):
                    channels = sum(
                        1 for entry in status
                        if isinstance(entry, dict)
                        and (entry.get("ChnName") or entry.get("Status")))
            self.system_channels_edit.setText(
                "" if channels is None else str(channels))
            self._set_channel_count(channels)
            if self._connected_identity is not None:
                identity = self._connected_identity
                if ("channel_titles" in payload
                        or self.db_panel.is_loading(identity)):
                    titles = self.db_panel._titles_list(
                        payload.get("channel_titles"))
                    self.db_panel.set_channels(
                        identity, channels or len(titles) or 16, titles)
                else:
                    self.db_panel.set_channel_count(identity, channels)
        if "general" in payload:
            self._system_general_keys = {}
            location = general.get("Location") if isinstance(
                general.get("Location"), dict) else {}
            for field, candidates in SYSTEM_GENERAL_KEYS.items():
                for key in candidates:
                    if key in location:
                        self._system_general_keys[field] = key
                        break
                else:
                    for key in candidates:
                        if key in general:
                            self._system_general_keys[field] = key
                            break

            def general_value(field):
                key = self._system_general_keys.get(field)
                if not key:
                    return ""
                if key in location:
                    return location.get(key)
                return general.get(key)

            self.system_tv_combo.setCurrentText(str(general_value("tv_standard") or ""))
            self.system_language_combo.setCurrentText(
                str(general_value("language") or ""))
            self.system_date_combo.setCurrentText(
                str(general_value("date_format") or ""))
            self.system_separator_combo.setCurrentText(
                str(general_value("separator") or ""))
            hour = str(general_value("time_format") or "24")
            self.system_hour_combo.setCurrentIndex(
                1 if hour.strip() in ("12", "12H", "12h") else 0)
            maintain = general.get("AutoMaintain") if isinstance(
                general.get("AutoMaintain"), dict) else {}
            self.system_restart_day_combo.setCurrentIndex(
                self.system_restart_day_combo.findText(
                    str(maintain.get("AutoRebootDay") or "")))
            try:
                hour = int(maintain.get("AutoRebootHour"))
            except (TypeError, ValueError):
                hour = 0
            self.system_restart_hour_combo.setCurrentIndex(
                hour if 0 <= hour <= 23 else 0)
        if "max_preview" in payload:
            preview = payload.get("max_preview") if isinstance(
                payload.get("max_preview"), dict) else {}
            preview_num = preview.get("PreviewNum")
            support = preview.get("SupportChannel")
            values = []
            if isinstance(support, list):
                for value in support:
                    if value not in values:
                        values.append(value)
            if preview_num is not None and preview_num not in values:
                values.append(preview_num)
            if values:
                try:
                    values.sort()
                except TypeError:
                    pass
                self.system_maxchannels_combo.blockSignals(True)
                self.system_maxchannels_combo.clear()
                for value in values:
                    self.system_maxchannels_combo.addItem(str(value), value)
                self.system_maxchannels_combo.blockSignals(False)
            index = self.system_maxchannels_combo.findData(preview_num)
            if index >= 0:
                self.system_maxchannels_combo.setCurrentIndex(index)
        if "nat_info" in payload:
            nat_info = payload.get("nat_info") if isinstance(
                payload.get("nat_info"), dict) else {}
            self.system_nat_status_edit.setText(str(nat_info.get("NatStatus") or ""))
            self.system_nat_info_edit.setText(str(nat_info.get("NaInfoCode") or ""))
        if "system_timezone" in payload:
            timezone_config = payload.get("system_timezone") if isinstance(
                payload.get("system_timezone"), dict) else {}
            self._system_timezone_config = timezone_config
            try:
                time_min = int(timezone_config.get("timeMin"))
            except (TypeError, ValueError):
                time_min = None
            if time_min is not None:
                offset = -time_min
                index = self.system_timezone_combo.findData(offset)
                if index < 0:
                    label = "UTC%s%02d:%02d" % ("+" if offset >= 0 else "-",
                                                abs(offset) // 60, abs(offset) % 60)
                    self.system_timezone_combo.addItem(label, offset)
                    index = self.system_timezone_combo.count() - 1
                self.system_timezone_combo.setCurrentIndex(index)
        if "device_desc" in payload:
            self._system_device_desc_config = device_desc
            beep = device_desc.get("EnableBeep")
            try:
                beep_enabled = bool(int(str(beep), 0) & 1)
            except (TypeError, ValueError):
                beep_enabled = bool(beep)
            self.system_beeper_check.setChecked(beep_enabled)
        display_keys = ("video_out", "gui_set", "vga_resolution", "ability",
                        "device_desc")
        if any(key in payload for key in display_keys):
            vga = payload.get("vga_resolution") if isinstance(
                payload.get("vga_resolution"), dict) else {}
            entries = [item.strip() for item in str(
                vga.get("Resolution") or "").split("|")]
            entries = [item for item in entries if item]
            if entries:
                self.display_resolution_combo.blockSignals(True)
                self.display_resolution_combo.clear()
                for entry in entries:
                    base = entry.split("(")[0].strip()
                    if "*" not in base:
                        continue
                    width_text, height_text = base.split("*", 1)
                    try:
                        value = (int(width_text.strip()), int(height_text.strip()))
                    except ValueError:
                        continue
                    self.display_resolution_combo.addItem(
                        entry, "%dx%d" % value)
                self.display_resolution_combo.blockSignals(False)
            video_out = payload.get("video_out") if isinstance(
                payload.get("video_out"), dict) else {}
            self._display_video_out_config = video_out
            mode = video_out.get("Mode") if isinstance(
                video_out.get("Mode"), dict) else {}
            try:
                resolution = (int(mode.get("Width")), int(mode.get("Height")))
            except (TypeError, ValueError):
                resolution = None
            if resolution:
                key = "%dx%d" % resolution
                index = self.display_resolution_combo.findData(key)
                if index < 0:
                    self.display_resolution_combo.addItem(key, key)
                    index = self.display_resolution_combo.count() - 1
                self.display_resolution_combo.setCurrentIndex(index)
            gui_set = payload.get("gui_set") if isinstance(
                payload.get("gui_set"), dict) else {}
            gui_available = bool(gui_set) and "Ret" not in gui_set
            self._display_gui_set_config = gui_set if gui_available else {}
            for key, check in self._display_gui_checks.items():
                check.setEnabled(gui_available)
                if gui_available and key in gui_set:
                    check.setChecked(bool(gui_set.get(key)))
            self.display_window_alpha_spin.setEnabled(gui_available)
            if gui_available:
                try:
                    self.display_window_alpha_spin.setValue(
                        int(gui_set.get("WindowAlpha")))
                except (TypeError, ValueError):
                    self.display_window_alpha_spin.setValue(0)
            ability = payload.get("ability") if isinstance(
                payload.get("ability"), dict) else {}
            self.display_face_check.setChecked(
                bool(ability.get("FaceFunctionEnable")))
            self.display_debug_check.setChecked(
                bool(device_desc.get("EnableDebugMode")))
            audio = device_desc.get("AudioInChannel")
            self.display_audio_edit.setText(
                "" if audio is None else str(audio))
        if any(key in payload for key in ("encode_channels", "encode_smart",
                                          "encode_ability", "av_encode")):
            self._fill_encode_tab(payload)
        if any(key in payload for key in (
                "camera_param", "camera_ex_param", "white_light")):
            self._fill_camera_tab(payload)
        if "storage_info" in payload:
            self._fill_storage_tab(payload)
        if any(key in payload for key in ("uart_comm", "uart_ptz", "uart_rs485",
                                          "com_protocol", "ptz_protocol",
                                          "uart_protocol")):
            self._fill_serial_ptz_tab(payload)
        if any(key in payload for key in ("users", "groups", "authority_list")):
            self._fill_users_tab(payload)
        self._sync_selection_state()

    def _on_system_applied(self, results):
        sender = self.sender()
        if isinstance(sender, NetipThread) and sender is not self._netip_thread:
            return
        sync = results.get("SyncTime")
        if isinstance(sync, dict) and sync.get("Ret") == 100:
            self._set_system_time_fields(
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        set_time = results.get("SetTime")
        if isinstance(set_time, dict) and set_time.get("Ret") == 100:
            self._system_time_initial = self._system_time_fields_value()
        summary = []
        for name, reply in results.items():
            ret = reply.get("Ret") if isinstance(reply, dict) else None
            text = RESULT_CODES.get(ret)
            if ret == 100 or not text:
                summary.append("%s Ret=%s" % (name, ret))
            else:
                summary.append("%s Ret=%s (%s)" % (name, ret, text))
        self._message("NetIP: " + (", ".join(summary) if summary else "done"))

    def _on_system_failed(self, text, thread=None):
        if thread is not None and thread is not self._netip_thread:
            return
        if self._logs_pending:
            self._logs_pending = False
            if self._logs_dialog is not None:
                self._logs_dialog.set_error(str(text))
        failed_identity = self._connected_identity or self._connect_pending
        if failed_identity is not None:
            self.db_panel.channels_failed(failed_identity, text)
        if self._connect_pending is not None:
            self.model.set_connected(self._connect_pending, False)
            if self._connected_identity == self._connect_pending:
                self._connected_identity = None
            self._connect_pending = None
            self._set_connection_text("Disconnected")
        self._fetch_in_progress = False
        self._system_error = True
        self._message("NetIP error: %s" % text)
        if self._connected_identity is not None and is_connection_error(text):
            self._drop_connection()
        else:
            self._sync_selection_state()

    def _on_system_finished(self, thread=None):
        if thread is None:
            thread = self._netip_thread
        if thread is not self._netip_thread:
            if thread is not None:
                if thread in self._stale_threads:
                    self._stale_threads.remove(thread)
                thread.deleteLater()
            return
        self._netip_thread = None
        if thread is not None:
            if (getattr(thread, "_action", "") == "fetch"
                    and not self._system_error):
                self._set_fetch_text("")
            thread.deleteLater()
        self._system_error = False
        self._set_system_busy(False)
        self._update_encode_table_button()
        self._update_camera_table_button()
        self._fetch_in_progress = False
        if self._disconnect_after_upgrade is not None:
            identity = self._disconnect_after_upgrade
            self._disconnect_after_upgrade = None
            if identity == self._connected_identity:
                self._drop_connection("Upgrade complete — disconnected.")
                return
        if self._pending_fetch_keys and self._connected_identity is not None:
            pending = set(self._pending_fetch_keys)
            self._pending_fetch_keys = set()
            self._request_fetch(pending)
        if not self._start_next_system_job():
            self._sync_session_monitor()

    def _table_context_menu(self, point):
        menu = QMenu(self)
        index = self.table.indexAt(point)
        text = table_cell_text(self.table, index)
        copy_action = menu.addAction("Copy")
        copy_action.setEnabled(bool(text))
        copy_action.triggered.connect(
            lambda: QApplication.clipboard().setText(text))
        device = (self.model.device_at(index.row())
                  if index.isValid() else self._selected_device())
        connected = (
            isinstance(device, dict)
            and self._connected_identity == DeviceTableModel.identity(device))
        disconnect = menu.addAction("Disconnect")
        disconnect.setEnabled(connected)
        disconnect.triggered.connect(self._disconnect_device)
        menu.addSeparator()
        menu.addAction(
            "Select all", lambda: self._set_all_checked_filtered(True))
        menu.addAction(
            "Deselect all", lambda: self._set_all_checked_filtered(False))
        menu.addSeparator()
        menu.addAction("Add", self._add_device)
        menu.addAction("Modify", self._modify_device)
        menu.addAction("Delete", self._delete_device)
        menu.addAction("Clear", self._clear_devices)
        menu.exec(self.table.viewport().mapToGlobal(point))

    def _dialog_device_target(self, dialog):
        cloud = dialog.cloud_id()
        kind = device_host_kind(cloud)
        if kind == "sn":
            if not cloud_patch_available():
                self._message("Cloud/SN transport is not available.")
                return None
            return cloud, "", bool(dialog.rps()), kind
        if kind in ("ip", "domain"):
            return "", cloud, False, kind
        address = dialog.address()
        if not address:
            self._message("Invalid IP address or host.")
            return None
        return "", address, False, kind

    def _modify_device(self):
        rows = self.table.selectionModel().selectedRows()
        if not rows:
            self._message("Select a device first.")
            return
        row = rows[0].row()
        device = self.model.device_at(row)
        if device is None:
            return
        dialog = AddDeviceDialog(self)
        dialog.setWindowTitle("Modify device")
        dialog.set_values(device)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        target = self._dialog_device_target(dialog)
        if target is None:
            return
        cloud_id, address, rps, _kind = target
        identity = DeviceTableModel.identity(device)
        updated = manual_device(
            address, dialog.port(), dialog.username(), dialog.password(),
            cloud_id=cloud_id, rps=rps)
        updated["no_md5"] = dialog.no_md5()
        for key in ("sn", "mac", "raw", "http_port", "subnet", "gateway"):
            if device.get(key):
                updated[key] = device[key]
        self.model.remove_device(row)
        self.model.upsert(updated)
        if self._connected_identity == identity:
            self._connected_identity = DeviceTableModel.identity(updated)
        self._message("Updated %s:%d" % (
            updated.get("cloud_id") or updated.get("ip") or "",
            updated.get("tcp_port") or 34567))

    def _delete_device(self):
        rows = self.table.selectionModel().selectedRows()
        if not rows:
            self._message("Select a device first.")
            return
        row = rows[0].row()
        device = self.model.device_at(row)
        if device is None:
            return
        identity = DeviceTableModel.identity(device)
        self.model.remove_device(row)
        if self._connected_identity == identity:
            self._connected_identity = None
        self._message("Deleted %s" % (device.get("ip") or identity))

    def _clear_devices(self):
        if self.model.rowCount() == 0:
            return
        answer = QMessageBox.question(self, "Clear devices", "Remove all discovered devices?")
        if answer != QMessageBox.StandardButton.Yes:
            return
        self.model.clear()
        self._connected_identity = None
        self._message("Cleared.")

    def _target_device(self):
        # A connected/selected device must win over stale table check marks:
        # mass operations leave devices checked, and targeting the first
        # checked row could otherwise show or configure the wrong camera.
        if self._connected_identity is not None:
            device = self._device_by_identity(self._connected_identity)
            if isinstance(device, dict):
                return device
        rows = self.table.selectionModel().selectedRows()
        if rows:
            return self.model.device_at(rows[0].row())
        checked = self.model.checked_devices()
        if checked:
            return checked[0]
        return None

    def _set_channel_count(self, count):
        try:
            count = int(count)
        except (TypeError, ValueError):
            return
        self._channel_count = count
        self._update_channels_button()
        if count < 1:
            return
        if hasattr(self, "video_panel"):
            self.video_panel.set_available_channels(count)
        if self.channel_combo.count() == count:
            return
        current = self.channel_combo.currentData()
        self.channel_combo.blockSignals(True)
        self.channel_combo.clear()
        for channel in range(1, count + 1):
            self.channel_combo.addItem("CAM%02d" % channel, channel)
        if current is not None:
            index = self.channel_combo.findData(current)
            if index >= 0:
                self.channel_combo.setCurrentIndex(index)
        self.channel_combo.blockSignals(False)

    def _channel(self):
        return int(self.channel_combo.currentData() or 1)

    def _stream(self):
        return 0 if self.stream_main_radio.isChecked() else 1

    def _stream_radio_changed(self, checked):
        if checked:
            self._video_source_changed()

    def _add_device(self):
        dialog = AddDeviceDialog(self)
        dialog.set_user(self.user_edit.text().strip() or "admin")
        dialog.set_password(self.password_edit.text())
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        target = self._dialog_device_target(dialog)
        if target is None:
            return
        cloud_id, address, rps, kind = target
        device = manual_device(
            address, dialog.port(), dialog.username(), dialog.password(),
            cloud_id=cloud_id, rps=rps)
        device["no_md5"] = dialog.no_md5()
        self.model.upsert(device)
        if kind == "sn":
            self._message("Added cloud device %s:%d" % (
                cloud_id, device["tcp_port"]))
        else:
            self._message("Added host %s:%d" % (
                address, device["tcp_port"]))

    def _export_devices(self):
        devices = self.model.devices()
        if not devices:
            self._message("Nothing to export.")
            return
        path, _ = QFileDialog.getSaveFileName(self, "Export devices", "devices.csv", "CSV files (*.csv)")
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8", newline="") as handle:
                handle.write(devices_to_csv(devices))
        except OSError as error:
            self._message("Export failed: %s" % error)
            return
        self._message("Exported %d device(s) to %s" % (len(devices), path))

    def _copy_rtsp(self):
        device = self._target_device()
        if device is None:
            self._message("Select or check a device first.")
            return
        if not device.get("ip"):
            self._message("RTSP needs a direct IP address.")
            return
        username, password = self._device_credentials(device)
        url = build_rtsp_url(
            device, username, password, self._channel(), self._stream())
        QApplication.clipboard().setText(url)
        if QDesktopServices.openUrl(QUrl(url)):
            self._message("RTSP opened (URL also copied): %s" % url)
        else:
            self._message("RTSP URL copied (no RTSP app available): %s" % url)

    def _open_playback(self):
        if self._connected_identity is None:
            self._message("Connect a device first.")
            return
        device = self._device_by_identity(self._connected_identity)
        if not isinstance(device, dict):
            self._message("Connect a device first.")
            return
        if not VideoPanel.available():
            self._message("No video decoder is available.")
            return
        existing = getattr(self, "_playback_window", None)
        if existing is not None:
            existing.close()
        username, password = self._device_credentials(device)
        window = PlaybackWindow(
            device, username, password, self._channel_count,
            self._channel(), self._stream(), self)
        window.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        window.destroyed.connect(
            lambda *_, w=window: self._clear_playback_window(w))
        self._playback_window = window
        window.show()
        window.raise_()
        window.activateWindow()

    def _clear_playback_window(self, window):
        if getattr(self, "_playback_window", None) is window:
            self._playback_window = None

    def _toggle_video(self):
        if self.video_panel.is_active():
            self._stop_video()
            return
        device = self._target_device()
        if device is None:
            self._message("Select or check a device first.")
            return
        if not VideoPanel.available():
            self._message("No video decoder is available.")
            return
        username, password = self._device_credentials(device)
        stream = "Sub" if self._stream() else "Main"
        # Free the keepalive session before opening the video session; the
        # monitor is not needed while a real stream is active.
        self._stop_session()
        started = self.video_panel.start(
            device, username, password, stream=stream,
            channel=max(0, self._channel() - 1))
        if not started:
            self._sync_session_monitor()
            return
        self._video_device = device
        self._video_credentials = (username, password)
        self.table_stack.setCurrentWidget(self.video_panel)
        self.video_button.setText("STOP VIDEO")
        self.middle_stack.setCurrentWidget(self.video_status_label)
        self._message("NETIP video: %s" % (
            device.get("cloud_id") or device.get("ip") or ""))
        self._sync_session_monitor()

    def _stop_video(self, restart_monitor=True):
        self._video_device = None
        self.video_panel.stop()
        self.table_stack.setCurrentWidget(self.table)
        self.video_button.setText("START VIDEO")
        self.video_status_label.setText("")
        self.middle_stack.setCurrentWidget(self.status_label)
        self._message("Video stopped")
        if restart_monitor:
            self._sync_session_monitor()

    def _video_source_changed(self, *_):
        if not self.video_panel.is_active() or self._video_device is None:
            return
        stream = "Sub" if self._stream() else "Main"
        self.video_panel.switch(stream, max(0, self._channel() - 1))
        self._message("NETIP video: %s, %s" % (stream, self.channel_combo.currentText()))

    def _open_snapshot(self):
        device = self._target_device()
        if device is None:
            self._message("Select or check a device first.")
            return
        channel = max(0, self._channel() - 1)
        self._start_system_action(
            "snapshot", changes={"channel": channel},
            label="Taking snapshot on", device=device,
            on_fetched=self._on_snapshot)

    def _on_snapshot(self, payload):
        data = payload.get("snapshot") if isinstance(payload, dict) else None
        if not isinstance(data, (bytes, bytearray)) or not data:
            self._message("No snapshot returned.")
            return
        image = QImage.fromData(bytes(data), "JPG")
        if image.isNull():
            self._message("Snapshot is not a valid image.")
            return
        device = self._target_device() or {}
        address = str(device.get("ip") or "device").replace(".", "-")
        filename = "snap_%s_ch%d_%s.jpg" % (
            address, self._channel(), time.strftime("%Y%m%d-%H%M%S"))
        window = SnapshotWindow(
            image, bytes(data), filename, self)
        self._snapshot_windows.append(window)
        window.finished.connect(
            lambda _=0, w=window: self._snapshot_windows.remove(w)
            if w in self._snapshot_windows else None)
        window.show()
        self._message("Snapshot opened: %dx%d" % (image.width(), image.height()))

    NUMBER_ATTEMPTS = 2

    def _number_devices(self):
        if self._number_active or self._ipset_thread is not None:
            self._message("Another operation is running.")
            return
        devices = self.model.checked_devices()
        if not devices:
            self._message("Check at least one device first.")
            return
        base = self.initial_ip_edit.value()
        if not base:
            self._message("Set a valid Initial IP first.")
            return
        base_value = int(ipaddress.IPv4Address(base))
        jobs = []
        for offset, device in enumerate(devices):
            value = base_value + offset
            if value > 0xFFFFFFFF:
                break
            jobs.append((device, str(ipaddress.IPv4Address(value))))
        if not jobs:
            self._message("Initial IP plus device count exceeds 255.255.255.255.")
            return
        interface = self.interface_combo.currentData() or {}
        self._pause_search()
        self._number_queue = jobs
        self._number_total = len(jobs)
        self._number_done = 0
        self._number_failed = 0
        self._number_attempts = {}
        self._number_device_map = {
            DeviceTableModel.identity(device): device for device, _ip in jobs}
        self.model.clear_provision_states()
        for device, _ip in jobs:
            self.model.set_provision_state(
                DeviceTableModel.identity(device), "active")
        self._number_active = True
        self._number_interface = interface
        self.number_button.setEnabled(False)
        self._message("Numbering %d device(s) from %s ..." % (self._number_total, base))
        self._start_next_number_job()

    def _start_next_number_job(self):
        if not self._number_queue:
            self._number_active = False
            self.number_button.setEnabled(True)
            self._message(
                "Numbering done: %d ok, %d failed." % (self._number_done, self._number_failed))
            self._resume_search()
            return
        device, new_ip = self._number_queue.pop(0)
        identity = DeviceTableModel.identity(device)
        self._number_attempts[identity] = self._number_attempts.get(identity, 0) + 1
        self.model.set_provision_state(identity, "active")
        interface = self._number_interface or {}
        username, password = self._device_credentials(device)
        thread = IpSetThread(
            device, new_ip,
            device.get("subnet") or self.network_submask_edit.value(),
            device.get("gateway") or self.network_gateway_edit.value(),
            username,
            password,
            self.new_password_edit.text(),
            interface.get("ip", ""),
            interface.get("broadcast", "255.255.255.255"),
            http_port=device.get("http_port"),
            tcp_port=device.get("tcp_port"),
            parent=self)
        thread.result.connect(
            lambda message, ip=new_ip, ident=identity:
            self._on_number_result(ident, ip, message))
        thread.failed.connect(
            lambda text, ip=new_ip, ident=identity:
            self._on_number_failed(ident, ip, text))
        thread.finished.connect(thread.deleteLater)
        thread.finished.connect(self._on_number_finished)
        self._ipset_thread = thread
        thread.start()

    def _on_number_result(self, identity, ip, message):
        if message.get("Ret") == 100:
            self._number_done += 1
            selected = self._selected_device()
            selected_identity = (
                DeviceTableModel.identity(selected)
                if selected is not None else None)
            old_identity = identity
            device = self._number_device_map.get(identity)
            if device is not None:
                if old_identity == self._connected_identity:
                    if self.video_panel.is_active():
                        self._stop_video()
                    self._drop_connection(
                        "IP changed to %s — reconnect to the new address" % ip)
                identity = self.model.set_device_ip(device, ip)
                if selected_identity == old_identity:
                    row = self.model.row_for_identity(identity)
                    if row >= 0:
                        self.table.selectRow(row)
            self.model.set_provision_state(identity, "ok")
            self._message("Numbering %s: OK" % ip)
        else:
            self._number_retry(identity, ip, "Ret=%s" % message.get("Ret"))

    def _on_number_failed(self, identity, ip, text):
        self._number_retry(identity, ip, text)

    def _number_retry(self, identity, ip, reason):
        attempts = self._number_attempts.get(identity, 0)
        if attempts < self.NUMBER_ATTEMPTS:
            device = self._number_device_map.get(identity)
            if device is not None:
                self._number_queue.append((device, ip))
            self._message("Numbering %s failed (%s) — retry %d/%d ..." % (
                ip, reason, attempts + 1, self.NUMBER_ATTEMPTS))
        else:
            self._number_failed += 1
            self.model.set_provision_state(identity, "failed")
            self._message("Numbering %s failed: %s" % (ip, reason))

    def _on_number_finished(self):
        self._ipset_thread = None
        self._start_next_number_job()

    def _change_passwords(self):
        if self._pass_active or self._pass_thread is not None:
            self._message("Another operation is running.")
            return
        new_password = self.new_password_edit.text()
        devices = self.model.checked_devices()
        if not devices:
            device = self._selected_device()
            devices = [device] if isinstance(device, dict) else []
        if not devices:
            self._message("Check at least one device first.")
            return
        if not new_password:
            answer = QMessageBox.question(
                self, "Change password",
                "The new password is empty. Remove the password on %d device(s)?" % len(devices))
            if answer != QMessageBox.StandardButton.Yes:
                return
        self._pause_search()
        self._pass_queue = list(devices)
        self._pass_total = len(devices)
        self._pass_done = 0
        self._pass_failed = 0
        self._pass_active = True
        self.change_button.setEnabled(False)
        for device in devices:
            self.model.set_provision_state(
                DeviceTableModel.identity(device), "active")
        self._message("Changing password on %d device(s) ..." % self._pass_total)
        self._start_next_password_job()

    def _start_next_password_job(self):
        if not self._pass_queue:
            self._pass_active = False
            self.change_button.setEnabled(True)
            self._message("Password change done: %d ok, %d failed." % (
                self._pass_done, self._pass_failed))
            self._resume_search()
            return
        device = self._pass_queue.pop(0)
        identity = DeviceTableModel.identity(device)
        self.model.set_provision_state(identity, "active")
        username, password = self._device_credentials(device)
        thread = NetipThread(
            "user_password",
            device.get("ip") or "",
            username,
            password,
            cloud_id=device.get("cloud_id") or "",
            rps=bool(device.get("rps", True)),
            changes={"values": {
                "name": username,
                "old": password,
                "new": self.new_password_edit.text()}},
            port=int(device.get("tcp_port") or 34567),
            parent=self,
            no_md5=bool(device.get("no_md5")))
        thread.applied.connect(
            lambda payload, dev=device: self._on_password_result(dev, payload))
        thread.failed.connect(
            lambda text, dev=device: self._on_password_failed(dev, text))
        thread.finished.connect(thread.deleteLater)
        thread.finished.connect(self._on_password_finished)
        self._pass_thread = thread
        thread.start()

    def _on_password_result(self, device, payload):
        reply = payload.get("user_password") if isinstance(payload, dict) else None
        ret = reply.get("Ret") if isinstance(reply, dict) else None
        identity = DeviceTableModel.identity(device)
        label = device.get("ip") or identity
        if ret == 100:
            self._pass_done += 1
            device["password"] = self.new_password_edit.text()
            self.model.upsert(device)
            self.model.set_provision_state(identity, "ok")
            self._message("Password changed on %s" % label)
        else:
            self._pass_failed += 1
            self.model.set_provision_state(identity, "failed")
            self._message("Password change on %s failed: Ret=%s" % (label, ret))
        self._check_reboot_required(payload, device)

    def _on_password_failed(self, device, text):
        identity = DeviceTableModel.identity(device)
        self._pass_failed += 1
        self.model.set_provision_state(identity, "failed")
        self._message("Password change on %s failed: %s" % (
            device.get("ip") or identity, text))

    def _on_password_finished(self):
        self._pass_thread = None
        self._start_next_password_job()

    def _network_config_changes(self):
        changes = {}
        dns1 = self.network_dns1_edit.value()
        dns2 = self.network_dns2_edit.value()
        if dns1 and dns2:
            changes["dns"] = {
                "Address": format_ip_set(dns1),
                "SpareAddress": format_ip_set(dns2),
            }
        if self._network_dhcp_config:
            dhcp = [dict(entry) for entry in self._network_dhcp_config
                    if isinstance(entry, dict)]
            for entry in dhcp:
                entry["Enable"] = self.network_dhcp_check.isChecked()
            if dhcp:
                changes["dhcp"] = dhcp
        changes["adaptive"] = {"IPAdaptive": self.network_adaptive_check.isChecked()}
        changes["smartnet"] = {
            "Enable": self.network_smartnet_auto_check.isChecked(),
            "bChangeIP": self.network_smartnet_change_ip_check.isChecked(),
        }
        changes["project_mode"] = not self.network_smartnet_check.isChecked()
        if self._network_wifi_config:
            wifi = dict(self._network_wifi_config)
            wifi["Enable"] = 1 if self.wifi_group.isChecked() else 0
            wifi["SSID"] = self.network_wifi_ssid_edit.currentText().strip()
            wifi["Keys"] = self.network_wifi_password_edit.text()
            wifi["Auth"] = self.network_wifi_auth_combo.currentText()
            wifi["EncrypType"] = self.network_wifi_encrypt_combo.currentText()
            wifi["NetType"] = self.network_wifi_nettype_combo.currentText()
            changes["wifi"] = wifi
        if self._network_rtsp_config:
            rtsp = dict(self._network_rtsp_config)
            server = dict(rtsp.get("Server") or {})
            server["Port"] = port_value(self.network_rtsp_edit, 554)
            rtsp["Server"] = server
            changes["rtsp"] = rtsp
        if self._network_upgrade_config:
            upgrade = dict(self._network_upgrade_config)
            upgrade["Enable"] = self.upgrade_group.isChecked()
            upgrade["ServerAddr"] = self.network_upgrade_server_edit.text().strip()
            upgrade["ServerPort"] = port_value(self.network_upgrade_port_edit, 8083)
            upgrade["AutoCheck"] = 1 if self.network_upgrade_autocheck_check.isChecked() else 0
            upgrade["AutoUpgradeImp"] = 1 if self.network_upgrade_autoimp_check.isChecked() else 0
            upgrade["IgnoreAllVersion"] = 1 if self.network_upgrade_ignore_all_check.isChecked() else 0
            upgrade["IgnoreCurTime"] = 1 if self.network_upgrade_ignore_time_check.isChecked() else 0
            upgrade["IgnoreCurVersion"] = 1 if self.network_upgrade_ignore_version_check.isChecked() else 0
            upgrade["JustImpVersion"] = 1 if self.network_upgrade_just_imp_check.isChecked() else 0
            changes["upgrade"] = upgrade
        if self._network_upnp_config:
            upnp = dict(self._network_upnp_config)
            upnp["Enable"] = self.network_upnp_check.isChecked()
            changes["upnp"] = upnp
        if self._network_onvif_pwd_config:
            onvif = dict(self._network_onvif_pwd_config)
            onvif["Enable"] = self.network_onvif_pwd_check.isChecked()
            changes["onvif_pwd"] = onvif
        if self._network_pms_config:
            pms = dict(self._network_pms_config)
            pms["Enable"] = self.network_pms_check.isChecked()
            changes["pms"] = pms
        if self._network_ntp_config:
            ntp = dict(self._network_ntp_config)
            ntp["Enable"] = self.ntp_group.isChecked()
            manual = self.network_ntp_manual_radio.isChecked()
            ntp["TimeZone"] = 13 if manual else 14
            server = dict(ntp.get("Server") or {})
            if manual:
                server["Name"] = self.network_ntp_server_edit.text().strip()
            ntp["Server"] = server
            ntp["UpdatePeriod"] = port_value(self.network_ntp_period_edit, 60)
            changes["ntp"] = ntp
        pubcfg = self.network_pubcfg_edit.text().strip()
        if pubcfg:
            changes["pubcfg"] = {"NetPub-Cfg": pubcfg}
        caps = self.network_caps_edit.text().strip()
        if caps:
            changes["caps"] = {"NetCaps": caps}
        changes["force_dhcp"] = {"Enable": self.network_force_dhcp_check.isChecked()}
        if self._network_ability_config:
            ability = dict(self._network_ability_config)
            ability["VNICFunctionEnable"] = self.network_vnic_check.isChecked()
            changes["ability"] = ability
        if self._network_oemcfg_config:
            oemcfg = dict(self._network_oemcfg_config)
            oemcfg["Port"] = port_value(self.network_onvif_edit, 8899)
            changes["oemcfg"] = oemcfg

        if self._network_disable_conn_config:
            disable_conn = {}
            for key, check in self._disable_conn_checks.items():
                if not check.isEnabled():
                    continue
                original = self._network_disable_conn_config.get(key)
                if isinstance(original, str):
                    disable_conn[key] = "true" if check.isChecked() else "false"
                else:
                    disable_conn[key] = check.isChecked()
            if disable_conn:
                changes["disable_xm_server"] = disable_conn
        if self._network_nat_config:
            nat = dict(self._network_nat_config)
            nat["NatEnable"] = self.nat_group.isChecked()
            nat["Addr"] = self.network_nat_addr_edit.text().strip()
            dns1 = self.network_nat_dns1_edit.value()
            dns2 = self.network_nat_dns2_edit.value()
            if dns1:
                nat["DnsServer1"] = format_ip_set(dns1)
            if dns2:
                nat["DnsServer2"] = format_ip_set(dns2)
            nat["Port"] = port_value(self.network_nat_port_edit, 8000)
            nat["XMeyeMTU"] = port_value(self.network_nat_mtu_edit, 1280)
            changes["nat"] = nat
        return changes

    def _apply_network(self):
        if (self._number_active or self._ipset_thread is not None
                or self._network_thread is not None):
            self._message("Another operation is running.")
            return
        device = self._target_device()
        if not isinstance(device, dict):
            self._message("No device selected — pick a table row first.")
            return
        try:
            address = str(ipaddress.IPv4Address(self.network_address_edit.value()))
            submask = str(ipaddress.IPv4Address(self.network_submask_edit.value()))
            gateway = str(ipaddress.IPv4Address(self.network_gateway_edit.value()))
        except (ipaddress.AddressValueError, ValueError):
            self._message("Invalid IP address, subnet mask or gateway.")
            return
        raw = device.get("raw") or {}
        raw["TransferPlan"] = self.network_transfer_combo.currentText().strip()
        raw["UseHSDownLoad"] = self.network_hsdownload_check.isChecked()
        device["raw"] = raw
        self._pause_search()
        self._pending_network = (device, address, submask, gateway)
        username, password = self._device_credentials(device)
        thread = NetipThread(
            "network_config", device.get("ip") or "",
            username, password,
            cloud_id=device.get("cloud_id") or "",
            rps=bool(device.get("rps", True)),
            changes=self._network_config_changes(),
            port=device.get("tcp_port") or 34567,
            parent=self,
            no_md5=bool(device.get("no_md5")))
        thread.applied.connect(self._on_network_config_applied)
        thread.failed.connect(self._on_network_config_failed)
        thread.finished.connect(self._on_network_config_finished)
        self._network_thread = thread
        self._message("Applying network settings on %s ..." % (device.get("ip") or ""))
        thread.start()

    def _on_network_config_applied(self, results):
        summary = []
        for name, reply in results.items():
            ret = reply.get("Ret") if isinstance(reply, dict) else None
            summary.append("%s Ret=%s" % (name, ret))
        self._message("Network config: " + (", ".join(summary) if summary else "nothing to set"))
        pending = self._pending_network
        device = pending[0] if pending else None
        old_address = (str(device.get("ip") or "").strip()
                       if isinstance(device, dict) else "")
        new_address = str(pending[1] or "").strip() if pending else ""
        if new_address and new_address != old_address:
            # The address is applied by the UDP IP-set request below; the
            # device reconnects at the new address, so a reboot is not
            # needed (and would be impossible to answer from the old one).
            self._message(
                "Network config saved; the address will change to %s."
                % new_address)
            return
        self._check_reboot_required(results, device)

    def _on_network_config_failed(self, text):
        self._message("Network config failed: %s" % text)

    def _on_network_config_finished(self):
        thread = self._network_thread
        self._network_thread = None
        if thread is not None:
            thread.deleteLater()
        pending = self._pending_network
        self._pending_network = None
        if pending is None:
            self._resume_search()
            return
        device, address, submask, gateway = pending
        self._ipset_target = (device, address, submask, gateway)
        interface = self.interface_combo.currentData()
        if not isinstance(interface, dict):
            interface = {"ip": "", "broadcast": "255.255.255.255"}
        self._message(
            "Applying %s / %s / %s, HTTP %d, TCP %d via %s ..." % (
                address, submask, gateway,
                port_value(self.network_http_edit, 80), port_value(self.network_tcp_edit, 34567),
                interface.get("broadcast") or "255.255.255.255"))
        username, password = self._device_credentials(device)
        thread = IpSetThread(
            device, address, submask, gateway,
            username,
            password,
            self.new_password_edit.text(),
            interface.get("ip", ""),
            interface.get("broadcast", "255.255.255.255"),
            http_port=port_value(self.network_http_edit, 80),
            tcp_port=port_value(self.network_tcp_edit, 34567),
            host_name=self.network_name_edit.text().strip() or None,
            parent=self,
        )
        thread.result.connect(self._on_network_result)
        thread.failed.connect(self._on_network_failed)
        thread.finished.connect(self._on_network_finished)
        self._ipset_thread = thread
        thread.start()

    def _on_network_result(self, message):
        ret = message.get("Ret")
        text = RESULT_CODES.get(ret, "Unknown result")
        self._message("Device replied: Ret=%s (%s)" % (ret, text))
        target = self._ipset_target
        self._ipset_target = None
        if ret not in (100, 150, 515) or target is None:
            return
        device, address, submask, gateway = target
        if not address:
            return
        selected = self._selected_device()
        selected_identity = (
            DeviceTableModel.identity(selected) if selected is not None else None)
        old_identity = DeviceTableModel.identity(device)
        old_address = str(device.get("ip") or "")
        address_changed = address != old_address
        if address_changed and old_identity == self._connected_identity:
            if self.video_panel.is_active():
                self._stop_video()
            self._drop_connection(
                "IP changed to %s — reconnect to the new address" % address)
        identity = self.model.set_device_ip(device, address)
        device["subnet"] = submask or device.get("subnet") or ""
        device["gateway"] = gateway or device.get("gateway") or ""
        raw = device.get("raw")
        if isinstance(raw, dict):
            if submask:
                raw["Submask"] = format_ip_set(submask)
            if gateway:
                raw["GateWay"] = format_ip_set(gateway)
        payload = self._fetched_payload
        common = (payload.get("common")
                  if isinstance(payload, dict) else None)
        if isinstance(common, dict):
            common["HostIP"] = format_ip_set(address)
            if submask:
                common["Submask"] = format_ip_set(submask)
            if gateway:
                common["GateWay"] = format_ip_set(gateway)
        row = self.model.row_for_identity(identity)
        if selected_identity == old_identity and row >= 0:
            self.table.selectRow(row)
        if self._selected_device() is device:
            self._fill_network_fields(device)

    def _on_network_failed(self, text):
        self._message("Failed: %s" % text)

    def _on_network_finished(self):
        thread = self._ipset_thread
        self._ipset_thread = None
        if thread is not None:
            thread.deleteLater()
        self._resume_search()

    def _on_failed(self, message):
        self._status_text = "Error: %s" % message
        self.status_label.setText(self._refresh_status_text())
        if self.search_button.isChecked():
            self.search_button.setChecked(False)

    def closeEvent(self, event):
        self._save_database_panel_state()
        self._stop_session()
        ptz_thread = self._ptz_thread
        self._ptz_thread = None
        self._ptz_hold_command = None
        if ptz_thread is not None:
            ptz_thread.stop()
            ptz_thread.wait(10000)
        if hasattr(self, "db_panel"):
            self.db_panel.stop()
        playback_window = getattr(self, "_playback_window", None)
        self._playback_window = None
        if playback_window is not None:
            playback_window.close()
            playback_window.deleteLater()
        channels_dialog = self._channels_dialog
        self._channels_dialog = None
        if channels_dialog is not None:
            channels_dialog.close()
            channels_dialog.deleteLater()
        logs_dialog = self._logs_dialog
        self._logs_dialog = None
        self._logs_pending = False
        if logs_dialog is not None:
            logs_dialog.close()
            logs_dialog.deleteLater()
        self.video_panel.stop(wait=True)
        thread = self._thread
        self._thread = None
        if thread is not None:
            thread.stop()
            thread.wait(3000)
        ipset_thread = self._ipset_thread
        self._ipset_thread = None
        if ipset_thread is not None:
            ipset_thread.wait(4000)
        pass_thread = self._pass_thread
        self._pass_thread = None
        if pass_thread is not None:
            pass_thread.wait(10000)
        upgrade_threads = list(self._upgrade_threads)
        self._upgrade_threads = []
        self._upgrade_uploading.clear()
        self._upgrade_active = False
        self._upgrade_queue = []
        for thread in upgrade_threads:
            thread.cancel()
        for thread in upgrade_threads:
            thread.wait(3000)
        probe_thread = self._probe_thread
        self._probe_thread = None
        if probe_thread is not None:
            probe_thread.wait(4000)
        release_thread = self._release_thread
        self._release_thread = None
        if release_thread is not None:
            release_thread.wait(6000)
        self._netip_queue.clear()
        netip_thread = self._netip_thread
        self._netip_thread = None
        if netip_thread is not None:
            netip_thread.wait(10000)
        for stale in list(self._stale_threads):
            stale.wait(10000)
        self._stale_threads = []
        network_thread = self._network_thread
        self._network_thread = None
        if network_thread is not None:
            network_thread.wait(10000)
        super().closeEvent(event)


def fit_window_to_screen(window):
    """Keep the title bar reachable when the layout minimum exceeds the screen."""
    screen = window.screen() or QApplication.primaryScreen()
    if screen is None:
        return
    available = screen.availableGeometry()
    frame = window.frameGeometry()
    width = max(1, frame.width())
    height = max(1, frame.height())
    x = frame.x()
    y = frame.y()
    if x < available.left() or x + width > available.right() + 1:
        x = available.left() + max(0, (available.width() - width) // 2)
    if y < available.top() or y + height > available.bottom() + 1:
        y = available.top() + max(0, (available.height() - height) // 2)
    x = max(available.left(), x)
    y = max(available.top(), y)
    if (x, y) != (frame.x(), frame.y()):
        window.move(x, y)


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("XMDMS")
    app.setWindowIcon(app_icon())
    settings = QSettings("xmdm3", "xmdms")
    load_language()
    retranslate_filter = RetranslateFilter(app)
    app.installEventFilter(retranslate_filter)
    apply_theme(app, settings.value("theme", "auto"))
    install_query_logger()
    window = MainWindow()
    icon = app_icon()
    window.setWindowIcon(icon)
    app.setWindowIcon(icon)
    fit_window_to_screen(window)
    window.show()
    fit_window_to_screen(window)
    QTimer.singleShot(0, lambda: fit_window_to_screen(window))
    window.setWindowIcon(icon)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())

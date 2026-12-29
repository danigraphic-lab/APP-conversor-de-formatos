import sys, os, re, json, time, math, wave, struct, shutil, tempfile, subprocess, logging, getpass
from pathlib import Path
from PySide6.QtCore import Qt, QThread, Signal, QUrl, QSettings, QTimer, QEvent, QPoint, QPointF, QRectF, QRect, QSize, QItemSelectionModel
from PySide6.QtGui import QDesktopServices, QImage, QImageReader, QPainterPath, QKeySequence, QShortcut, QPixmap, QPainter, QColor, QPen, QIcon, QPolygonF, QFont, QFontDatabase, QPalette
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWidgets import (QGridLayout, QBoxLayout, QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QFormLayout, QSplitter,
    QTableWidget, QTableWidgetItem, QAbstractItemView, QHeaderView, QPushButton, QCheckBox, QComboBox, QLabel,
    QLineEdit, QProgressBar, QSlider, QSpinBox, QDoubleSpinBox, QTabWidget, QFileDialog, QMenu, QMessageBox, QRubberBand, QListView, QToolTip, QFrame, QStyledItemDelegate, QStyleOptionViewItem, QStyle, QStyleOptionButton, QStyleOptionSlider, QScrollArea, QSizePolicy, QAbstractSpinBox)
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput, QSoundEffect, QVideoSink

NOWIN = 0x08000000 if os.name == "nt" else 0
AUD = "mp3 wav flac m4a aac ogg opus wma aiff aif ac3 amr mka oga mp2 wv weba".split()
VID = "mp4 mov mkv avi webm wmv flv m4v mpg mpeg ts mts m2ts 3gp vob ogv".split()
IMG = "jpg jpeg jfif png webp bmp tif tiff gif heic heif avif ico".split()
OUT = {"audio": "mp3 wav flac m4a ogg opus aac wma aiff ac3".split(),
       "video": "mp4 mkv mov avi webm wmv flv m4v mpg ts".split(),
       "image": "jpg png webp bmp tiff gif".split()}
RECO = {"audio": "mp3", "video": "mp4", "image": "jpg"}
VERSION = "2.7.6"
APPID = "ConversorLocal.Conversor"
SRV = "ConversorLocal-Conversor-" + re.sub(r"\W", "", getpass.getuser())
DATA = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "Conversor"
DATA.mkdir(parents=True, exist_ok=True)
logging.basicConfig(filename=str(DATA / "errores.log"), level=logging.WARNING, encoding="utf-8",
                    format="%(asctime)s %(levelname)s %(message)s")
REDES = [("Instagram", "https://www.instagram.com/danigraphic/"), ("TikTok", "https://www.tiktok.com/@danigraphic"),
         ("YouTube", "https://www.youtube.com/@danigraphic_yt"), ("Facebook", "https://www.facebook.com/danigraphic.es/")]
G = dict(help="\uE897", all="\uE8B3", info="\uE946", close="\uE711", add="\uE710", trash="\uE74D", bell="\uEA8F", bell_off="\uE7ED", system="\uE7F4", light="\uE706", dark="\uE708",
         folder="\uE8B7", open="\uE8E5", convert="\uE8AB", codec="\uE943", quality="\uE734", res="\uE740",
         fps="\uE916", vol="\uE767", mute="\uE74F", freq="\uE9E9", ch="\uE7F5", compress="\uE73F", gpu="\uE945", tag="\uE8EC",
         settings="\uE713", tools="\uE90F", cancel="\uE711", drop="\uE896", clear="\uE894",
         audio="\uE8D6", video="\uE714", image="\uE91B")
IC = {"audio": G["audio"], "video": G["video"], "image": G["image"]}
TC = {"audio": "#5B8DEF", "video": "#E0873A", "image": "#3FA772"}
ACODEC = {"mp3": "libmp3lame", "wav": "pcm_s16le", "flac": "flac", "m4a": "aac", "ogg": "libvorbis", "opus": "libopus",
          "aac": "aac", "wma": "wmav2", "aiff": "pcm_s16be", "ac3": "ac3"}
CAP = {"libmp3lame": 320, "libopus": 510, "libvorbis": 500, "aac": 512, "wmav2": 384, "ac3": 640, "mp2": 384}
VC = {"mp4": (["h264", "h265"], "aac"), "m4v": (["h264", "h265"], "aac"), "mov": (["h264", "h265"], "aac"),
      "ts": (["h264", "h265"], "aac"), "mkv": (["h264", "h265", "vp9"], "aac"), "flv": (["h264"], "aac"),
      "avi": (["h264", "mpeg4"], "libmp3lame"), "webm": (["vp9"], "libopus"), "wmv": (["wmv2"], "wmav2"),
      "mpg": (["mpeg2"], "mp2")}
ENC = {"h264": "libx264", "h265": "libx265", "vp9": "libvpx-vp9", "mpeg4": "mpeg4", "wmv2": "wmv2", "mpeg2": "mpeg2video"}
GPU = {"h264": "h264_nvenc", "h265": "hevc_nvenc"}
UN = {"KB": 1 / 1024, "MB": 1, "GB": 1024}
CN = {"h264": "H.264", "h265": "H.265 (HEVC)", "vp9": "VP9", "mpeg4": "MPEG-4", "wmv2": "WMV2", "mpeg2": "MPEG-2"}
NOF = {"kind": None, "dur": 0, "v": None, "a": None, "br": 0}
STC = {"ok": "#3FA772", "err": "#E5484D", "warn": "#E9B949"}


def kind_ext(e):
    return next(k for k, v in OUT.items() if e in v)


def defcfg(kind):
    """Ajustes de un archivo recién añadido: formato recomendado y todo lo demás como el original."""
    return dict(fmt=RECO.get(kind, "mp3"), vcodec=None, q=None, res=None, fps=None, abr=None, sr=None, ch=None,
                size_on=False, mb=25.0, unit="MB", strip=False)


def compat(kind, tk):
    return bool(kind) and not ((tk == "video" and kind != "video") or (tk == "audio" and kind == "image") or (tk == "image" and kind == "audio"))


def size_ok(c):
    e = c["fmt"]; k = kind_ext(e)
    return (k == "audio" and e not in ("wav", "flac", "aiff")) or k in ("video", "image")


def set_fmt(c, e):
    """Cambia el formato de un archivo; si cambia de tipo, sus ajustes de vídeo/imagen vuelven al original."""
    if kind_ext(c["fmt"]) != kind_ext(e): c.update(vcodec=None, q=None, res=None, fps=None)
    c["fmt"] = e
    if c["vcodec"] not in VC.get(e, ([],))[0]: c["vcodec"] = None


def load_cfg():
    try: return json.loads((DATA / "config.json").read_text(encoding="utf-8"))
    except Exception: return {}


def save_cfg(c):
    try:
        t = DATA / "config.json.tmp"; t.write_text(json.dumps(c, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(t, DATA / "config.json")
    except Exception: logging.exception("No se pudo guardar la configuración")

LIGHT = dict(bg="#F5F4EE", card="#FFFFFF", inp="#FBFAF7", fg="#1F1E1D", mut="#8A857A", bd="#E3DACC", bdh="#CFC4B2",
             ac="#D97757", ach="#C96A4B", acp="#B85E41", hv="#F0E9DD", sel="#F6DCCD", dis="#F1EEE7", track="#E8E1D5",
             sb="#D5CCBD", sbh="#BFB4A2", byh="#5F5B53")
DARK = dict(bg="#262624", card="#30302E", inp="#2B2B29", fg="#ECEBE6", mut="#9B978E", bd="#43423E", bdh="#5A5853",
            ac="#D97757", ach="#E2876A", acp="#C96A4B", hv="#3A3937", sel="#51382D", dis="#2A2A28", track="#45443F",
            sb="#55534E", sbh="#6E6C66", byh="#C9C6BF")
QSS = """
QMainWindow,#root{background:@bg}
*{color:@fg}
QFrame#card{background:@card;border:1px solid @bd;border-radius:12px}
QLabel{background:transparent}
QLabel#sect{font-size:14px;font-weight:600}
QLabel#muted{color:@mut;font-size:12px}
QLabel#hint{color:@mut;font-size:12px}
QLabel#dot{color:@mut;font-size:16px;font-weight:700;padding:0 2px}
QLabel#by{color:@mut;font-size:12px}
QLabel#by[hov="1"]{color:@byh}
QPushButton#about{background:transparent;border:1px solid @bd;border-radius:11px;min-height:22px;padding:0 10px;color:@mut;font-size:12px}
QPushButton#about:hover{background:@hv;color:@fg;border-color:@bdh}
QWidget#scrim{background:rgba(0,0,0,110)}
QFrame#aboutcard{background:@card;border:1px solid @bd;border-radius:14px}
QLabel#atitle{font-size:16px;font-weight:600}
QLabel#red{color:@mut;font-size:13px}
QLabel#red[hov="1"]{color:@byh}
QPushButton#x{background:transparent;border:none;border-radius:8px;min-height:28px;min-width:28px;max-width:28px;padding:0}
QPushButton#x:hover{background:@hv}
QToolTip{background:@card;color:@fg;border:1px solid @bd;border-radius:6px;padding:4px 8px}

QPushButton{background:@card;border:1px solid @bd;border-radius:8px;padding:0 14px;min-height:32px}
QPushButton:hover{background:@hv;border-color:@bdh}
QPushButton:pressed{background:@sel}
QPushButton:disabled{color:@mut;background:@dis;border-color:@bd}
QPushButton#go{background:@ac;border:none;color:white;font-weight:600;padding:0 22px;min-height:36px}
QPushButton#go:hover{background:@ach}
QPushButton#go:pressed{background:@acp}
QPushButton#go:disabled{background:@bd;color:@mut}
QPushButton#danger:hover{background:rgba(229,72,77,30);border-color:#E5484D;color:#E5484D}
QPushButton#danger:pressed{background:rgba(229,72,77,55)}
QPushButton#danger:disabled{color:@mut;background:@dis;border-color:@bd}
QPushButton#play{border-radius:17px;min-width:34px;max-width:34px;min-height:34px;max-height:34px;padding:0}

QComboBox,QLineEdit,QAbstractSpinBox{background:@inp;border:1px solid @bd;border-radius:8px;min-height:20px;
  selection-background-color:@sel;selection-color:@fg}
QComboBox{padding:6px 30px 6px 10px;combobox-popup:0}
QLineEdit{padding:6px 10px}
QAbstractSpinBox{padding:6px 26px 6px 10px}
QComboBox:hover,QLineEdit:hover,QAbstractSpinBox:hover{border-color:@bdh}
QComboBox:focus,QComboBox:on,QLineEdit:focus,QAbstractSpinBox:focus{border-color:@ac}
QComboBox:disabled,QLineEdit:disabled,QAbstractSpinBox:disabled{color:@mut;background:@dis;border-color:@bd}
QComboBox::drop-down{subcontrol-origin:padding;subcontrol-position:center right;width:28px;border:none}
QComboBox::down-arrow{image:url("@chev");width:12px;height:12px}
QComboBox::down-arrow:disabled{image:url("@chevd")}
QComboBox QFrame{background:transparent;border:none}
QComboBox QAbstractItemView{background:@card;border:1px solid @bd;border-radius:10px;padding:4px;outline:0}
QComboBox QAbstractItemView::item{min-height:30px;padding:0 8px;border-radius:6px;color:@fg}
QComboBox QAbstractItemView::item:hover{background:@hv}
QComboBox QAbstractItemView::item:selected{background:@sel;color:@fg}
QAbstractSpinBox::up-button,QAbstractSpinBox::down-button{subcontrol-origin:border;width:22px;border:none;background:transparent}
QAbstractSpinBox::up-button{subcontrol-position:top right;border-top-right-radius:8px;margin:1px 1px 0 0}
QAbstractSpinBox::down-button{subcontrol-position:bottom right;border-bottom-right-radius:8px;margin:0 1px 1px 0}
QAbstractSpinBox::up-button:hover,QAbstractSpinBox::down-button:hover{background:@hv}
QAbstractSpinBox::up-arrow{image:url("@up");width:10px;height:10px}
QAbstractSpinBox::down-arrow{image:url("@chev");width:10px;height:10px}
QAbstractSpinBox::up-arrow:disabled{image:url("@upd")}
QAbstractSpinBox::down-arrow:disabled{image:url("@chevd")}

QCheckBox{spacing:8px;background:transparent}
QCheckBox:disabled{color:@mut}
QCheckBox::indicator{width:18px;height:18px;border:1px solid @bdh;border-radius:5px;background:@inp}
QCheckBox::indicator:hover{border-color:@ac}
QCheckBox::indicator:checked{background:@ac;border:1px solid @ac;image:url("@tick")}
QCheckBox::indicator:checked:hover{background:@ach;border-color:@ach}
QCheckBox::indicator:disabled{background:@dis;border-color:@bd}

QTabWidget::pane{border:none;background:transparent;padding-top:8px}
QTabBar{qproperty-drawBase:0;background:transparent}
QTabBar::tab{background:transparent;padding:8px 14px;margin-right:4px;border:none;border-bottom:2px solid transparent;color:@mut}
QTabBar::tab:hover{color:@fg}
QTabBar::tab:selected{color:@fg;border-bottom:2px solid @ac;font-weight:600}

QTableWidget{background:transparent;border:none;outline:0;gridline-color:transparent}
QHeaderView{background:transparent;border:none}
QHeaderView::section{background:transparent;border:none;border-bottom:1px solid @bd;padding:8px 10px;font-weight:600;color:@mut}
QTableWidget::item{border:none;padding-left:10px}
QTableWidget::item:selected,QTableWidget::item:selected:!active{background:@sel;color:@fg;border:none}
QTableWidget::item:focus{border:none;outline:none}
QRubberBand{border:1px solid @ac;background:rgba(217,119,87,60)}

QProgressBar{background:@track;border:none;border-radius:4px;max-height:8px;min-height:8px}
QProgressBar::chunk{background:@ac;border-radius:4px}
QFrame#pop{background:@card;border:1px solid @bd;border-radius:12px}
QFrame#tip{background:@sel;border:none;border-radius:8px}
QLabel#ptitle{font-size:14px;font-weight:600}
QLabel#num{background:@hv;border-radius:10px;min-width:20px;max-width:20px;min-height:20px;max-height:20px;font-size:11px;font-weight:600}

QSlider{background:transparent}
QSlider::groove:horizontal{height:4px;background:@track;border-radius:2px}
QSlider::sub-page:horizontal{background:@ac;border-radius:2px}
QSlider::handle:horizontal{background:@ac;border:2px solid @card;width:10px;height:10px;margin:-6px 0;border-radius:7px}
QSlider::handle:horizontal:hover{background:@ach}
QSlider::handle:horizontal:pressed{background:@acp}
QPushButton#icon{background:transparent;border:none;border-radius:8px;min-height:30px;padding:0 8px;color:@mut;font-size:12px}
QPushButton#icon:hover{background:@hv;color:@fg}
QPushButton#icon:pressed{background:@sel}
QPushButton#seek{background:@inp;border:1px solid @bd;border-radius:8px;min-height:32px;min-width:40px;max-width:40px;padding:0}
QPushButton#seek:hover{background:@hv;border-color:@bdh}
QPushButton#seek:pressed{background:@sel}
QPushButton#seek:disabled{background:@dis}
QScrollArea,#page,QWidget#qt_scrollarea_viewport{background:transparent;border:none}

QScrollBar:vertical{background:transparent;width:10px;margin:2px 0}
QScrollBar:horizontal{background:transparent;height:10px;margin:0 2px}
QScrollBar::handle:vertical{background:@sb;border-radius:3px;min-height:30px;margin:0 2px}
QScrollBar::handle:horizontal{background:@sb;border-radius:3px;min-width:30px;margin:2px 0}
QScrollBar::handle:hover{background:@sbh}
QScrollBar::add-line,QScrollBar::sub-line{width:0;height:0}
QScrollBar::add-page,QScrollBar::sub-page{background:transparent}

QSplitter::handle{background:transparent}
QMenu{background:@card;border:1px solid @bd;border-radius:10px;padding:4px}
QMenu::item{padding:7px 16px 7px 10px;border-radius:6px;background:transparent}
QMenu::item:selected{background:@sel;color:@fg}
QMenu::icon{padding-left:6px}
QMenu::separator{height:1px;background:@bd;margin:4px 8px}
"""


def find(n):
    p = shutil.which(n)
    if p: return p
    base = Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "WinGet"
    for q in [base / "Links" / (n + ".exe"), *base.glob(f"Packages/Gyan.FFmpeg*/*/bin/{n}.exe")]:
        if q.exists(): return str(q)
    return None


FF, FP = find("ffmpeg"), find("ffprobe")


def kind_of(p):
    e = Path(p).suffix[1:].lower()
    return "audio" if e in AUD else "video" if e in VID else "image" if e in IMG else None


def fps(v):
    try:
        a, b = v.get("avg_frame_rate", "0/1").split("/")
        return round(int(a) / int(b), 2) if int(b) else 0
    except Exception:
        return 0


def abr(d):
    a = d["a"]
    if a and a.get("bit_rate"): return int(a["bit_rate"]) // 1000
    return d["br"] if d["kind"] == "audio" else 0


def vbr(d):
    v = d["v"]
    if not v: return 0
    if v.get("bit_rate"): return int(v["bit_rate"]) // 1000
    return max(d["br"] - abr(d), 0)


def probe(p):
    d = dict(NOF, kind=kind_of(p))
    try:
        r = subprocess.run([FP, "-v", "error", "-print_format", "json", "-show_format", "-show_streams", p],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", creationflags=NOWIN)
        j = json.loads(r.stdout)
    except Exception:
        j = {}
    f = j.get("format", {})
    d["dur"] = float(f.get("duration") or 0)
    d["br"] = int(f.get("bit_rate") or 0) // 1000
    for st in j.get("streams", []):
        if st.get("codec_type") == "video" and not d["v"] and not st.get("disposition", {}).get("attached_pic"): d["v"] = st
        elif st.get("codec_type") == "audio" and not d["a"]: d["a"] = st
    if d["kind"] == "video" and not d["v"]: d["kind"] = "audio"
    return d


def info_txt(src, d):
    """Lo básico: formato del archivo, resolución, fps (vídeo), kbps (audio) y duración. Lo que no exista no se muestra."""
    v, k = d["v"], d["kind"]; t = [Path(src).suffix[1:].upper() or "?"]
    if k in ("video", "image") and v and v.get("width") and v.get("height"): t.append(f'{v["width"]}×{v["height"]}')
    if k == "video" and v and fps(v): t.append(f"{fps(v):g} fps")
    if k == "audio" and abr(d): t.append(f"{abr(d)} kbps")
    if k != "image" and d["dur"]:
        x = int(round(d["dur"])); t.append(f"{x // 3600}:{x // 60 % 60:02d}:{x % 60:02d}" if x >= 3600 else f"{x // 60}:{x % 60:02d}")
    return " · ".join(t)


def make_ding():
    p = os.path.join(tempfile.gettempdir(), "conversor_ding.wav")
    if not os.path.exists(p):
        w = wave.open(p, "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(44100)
        n = int(44100 * .7)
        w.writeframes(b"".join(struct.pack("<h", int(9000 * math.exp(-6 * i / n) * (math.sin(2 * math.pi * 1319 * i / 44100)
                       + .4 * math.sin(2 * math.pi * 2637 * i / 44100)))) for i in range(n)))
        w.close()
    return p


def fill(cb, items, on=True):
    cb.blockSignals(True); cb.clear()
    for t, dv in items: cb.addItem(t, dv)
    cb.setEnabled(on and bool(items)); cb.blockSignals(False)


def sysdark():
    try: return QApplication.styleHints().colorScheme() == Qt.ColorScheme.Dark
    except Exception: return QApplication.palette().window().color().lightness() < 128


def make_arrow(color, up=False):
    p = os.path.join(tempfile.gettempdir(), f"conversor_{'up' if up else 'down'}_{color.strip('#')}.png")
    if not os.path.exists(p):
        pm = QPixmap(24, 24); pm.fill(Qt.transparent)
        q = QPainter(pm); q.setRenderHint(QPainter.Antialiasing)
        pen = QPen(QColor(color), 2.6); pen.setCapStyle(Qt.RoundCap); pen.setJoinStyle(Qt.RoundJoin); q.setPen(pen)
        y1, y2 = (15, 9) if up else (9, 15)
        q.drawPolyline(QPolygonF([QPointF(6, y1), QPointF(12, y2), QPointF(18, y1)])); q.end(); pm.save(p, "PNG")
    return p.replace("\\", "/")


def make_tick():
    p = os.path.join(tempfile.gettempdir(), "conversor_tick.png")
    pm = QPixmap(18, 18); pm.fill(Qt.transparent)
    q = QPainter(pm); q.setRenderHint(QPainter.Antialiasing)
    pen = QPen(QColor("#000000"), 2.4); pen.setCapStyle(Qt.RoundCap); pen.setJoinStyle(Qt.RoundJoin); q.setPen(pen)
    q.drawPolyline(QPolygonF([QPointF(4, 9.5), QPointF(7.6, 13), QPointF(14, 5.5)])); q.end()
    pm.save(p, "PNG"); return p.replace("\\", "/")


def mkicon(kind, color):
    pm = QPixmap(24, 24); pm.fill(Qt.transparent)
    q = QPainter(pm); q.setRenderHint(QPainter.Antialiasing); q.setPen(Qt.NoPen); q.setBrush(QColor(color))
    if kind == "play": q.drawPolygon(QPolygonF([QPointF(7, 4), QPointF(7, 20), QPointF(20, 12)]))
    else: q.drawRoundedRect(QRectF(6, 4, 4.5, 16), 1, 1); q.drawRoundedRect(QRectF(13.5, 4, 4.5, 16), 1, 1)
    q.end(); return QIcon(pm)


_IF = None


def icon_font():
    global _IF
    if _IF is None:
        fams = set(QFontDatabase.families())
        _IF = next((f for f in ("Segoe Fluent Icons", "Segoe MDL2 Assets") if f in fams), "")
    return _IF


def gpix(code, color, px=16):
    pm = QPixmap(px * 3, px * 3); pm.fill(Qt.transparent)
    if icon_font():
        q = QPainter(pm); q.setRenderHint(QPainter.Antialiasing); q.setRenderHint(QPainter.TextAntialiasing)
        ft = QFont(icon_font()); ft.setPixelSize(px * 3 - 6); q.setFont(ft); q.setPen(QColor(color))
        q.drawText(pm.rect(), Qt.AlignCenter, code); q.end()
    pm.setDevicePixelRatio(3); return pm


def gicon(code, color): return QIcon(gpix(code, color))


def seek_icon(color, fwd):
    S, cx, cy, r = 60, 30, 32, 19
    pm = QPixmap(S, S); pm.fill(Qt.transparent)
    q = QPainter(pm); q.setRenderHint(QPainter.Antialiasing); q.setRenderHint(QPainter.TextAntialiasing)
    pen = QPen(QColor(color), 4.2); pen.setCapStyle(Qt.RoundCap); q.setPen(pen)
    start, span, end = (45, -305, 100) if fwd else (135, 305, 80)
    q.drawArc(QRectF(cx - r, cy - r, 2 * r, 2 * r), start * 16, span * 16)
    ex, ey = cx + r * math.cos(math.radians(end)), cy - r * math.sin(math.radians(end)); d = 1 if fwd else -1
    q.setPen(Qt.NoPen); q.setBrush(QColor(color))
    q.drawPolygon(QPolygonF([QPointF(ex + 9 * d, ey), QPointF(ex - 3 * d, ey - 8), QPointF(ex - 3 * d, ey + 8)]))
    ft = QFont(); ft.setPixelSize(17); ft.setBold(True); q.setFont(ft); q.setPen(QColor(color))
    q.drawText(QRectF(cx - r, cy - r + 1, 2 * r, 2 * r), Qt.AlignCenter, "10"); q.end()
    pm.setDevicePixelRatio(3); return QIcon(pm)


def show_in_folder(p):
    """Abre el Explorador con el archivo señalado; si ya no está, abre su carpeta."""
    p = os.path.normpath(p)
    if os.name == "nt" and os.path.exists(p):
        subprocess.Popen(f'explorer /select,"{p}"'); return True
    d = os.path.dirname(p)
    if os.path.isdir(d): QDesktopServices.openUrl(QUrl.fromLocalFile(d)); return True
    return False


def rounded_popup(w):
    w.setWindowFlags(w.windowFlags() | Qt.FramelessWindowHint | Qt.NoDropShadowWindowHint)
    w.setAttribute(Qt.WA_TranslucentBackground)


class Casilla(QCheckBox):
    """Casilla que solo se marca al pulsar el cuadradito, no el texto (y solo ahí sale la mano)."""
    def __init__(s, *a):
        super().__init__(*a); s.setMouseTracking(True)

    def mouseMoveEvent(s, e):
        s.setCursor(Qt.PointingHandCursor if s.isEnabled() and s.hitButton(e.position().toPoint()) else Qt.ArrowCursor)
        super().mouseMoveEvent(e)

    def hitButton(s, pos):
        o = QStyleOptionButton(); s.initStyleOption(o)
        return s.style().subElementRect(QStyle.SE_CheckBoxIndicator, o, s).adjusted(-2, -2, 2, 2).contains(pos)


class Num(QDoubleSpinBox):
    def __init__(s):
        super().__init__(); s.setFocusPolicy(Qt.StrongFocus)

    def wheelEvent(s, e):
        if s.hasFocus(): super().wheelEvent(e)
        else: e.ignore()


def window_identity(hwnd, appid, cmd, icon, name):
    """Identifica la ventana ante Windows para que, al anclarla desde la barra, use su propio icono y lanzador."""
    if os.name != "nt": return
    try:
        import ctypes, uuid
        from ctypes import wintypes
        class GUID(ctypes.Structure): _fields_ = [("d", ctypes.c_ubyte * 16)]
        class PKEY(ctypes.Structure): _fields_ = [("fmtid", GUID), ("pid", wintypes.DWORD)]
        class PROPVAR(ctypes.Structure): _fields_ = [("vt", ctypes.c_ushort), ("r", ctypes.c_ushort * 3), ("p", ctypes.c_void_p), ("p2", ctypes.c_void_p)]
        def guid(t): g = GUID(); ctypes.memmove(g.d, uuid.UUID(t).bytes_le, 16); return g
        store = ctypes.c_void_p()
        hr = ctypes.windll.shell32.SHGetPropertyStoreForWindow(wintypes.HWND(hwnd), ctypes.byref(guid("886D8EEB-8CF2-4446-8D02-CDBA1DBDCF99")), ctypes.byref(store))
        if hr != 0 or not store: return
        vt = ctypes.cast(store, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p)))[0]
        setv = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.POINTER(PKEY), ctypes.POINTER(PROPVAR))(vt[6])
        commit = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p)(vt[7])
        release = ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(vt[2])
        keep = []
        for pid, val in ((2, cmd), (3, icon), (4, name), (5, appid)):  # los de relanzado antes que el ID
            buf = ctypes.create_unicode_buffer(val); keep.append(buf)
            pv = PROPVAR(); pv.vt = 31; pv.p = ctypes.cast(buf, ctypes.c_void_p)
            k = PKEY(); k.fmtid = guid("9F4C2855-9F79-4B39-A8D0-E1D42DE1D5F3"); k.pid = pid
            setv(store, ctypes.byref(k), ctypes.byref(pv))
        commit(store); release(store)
    except Exception:
        logging.exception("No se pudo identificar la ventana")


class Combo(QComboBox):
    def showPopup(s):
        s.view().setMinimumWidth(max(s.width(), s.view().sizeHintForColumn(0) + 36))
        super().showPopup()

    def wheelEvent(s, e):
        if s.hasFocus(): super().wheelEvent(e)
        else: e.ignore()

    def __init__(s):
        super().__init__(); s.setView(QListView()); s.setMaxVisibleItems(12); s.setFocusPolicy(Qt.StrongFocus)
        s.setSizeAdjustPolicy(QComboBox.AdjustToContents)
        s.view().installEventFilter(s); rounded_popup(s.view().window())

    def jump(s, e):
        t = e.text().lower()
        if len(t) != 1 or not t.isalnum() or e.modifiers() & (Qt.ControlModifier | Qt.AltModifier | Qt.MetaModifier): return False
        ms = [i for i in range(s.count()) if re.sub(r"^\W+", "", s.itemText(i)).lower().startswith(t)]
        if not ms: return False
        pop = s.view().isVisible()
        cur = s.view().currentIndex().row() if pop else s.currentIndex()
        i = ms[(ms.index(cur) + 1) % len(ms)] if cur in ms else ms[0]
        if pop: s.view().setCurrentIndex(s.model().index(i, 0))
        else: s.setCurrentIndex(i); s.activated.emit(i)
        return True

    def keyPressEvent(s, e):
        if not s.jump(e): super().keyPressEvent(e)

    def eventFilter(s, o, e):
        if o is s.view() and e.type() == QEvent.KeyPress and s.jump(e): return True
        return super().eventFilter(o, e)


class Barra(QSlider):
    """Deslizador que salta al punto pulsado y se puede arrastrar desde ahí."""
    def __init__(s):
        super().__init__(Qt.Horizontal); s.setCursor(Qt.PointingHandCursor); s.setMinimumHeight(20)

    def wheelEvent(s, e): e.ignore()

    def mousePressEvent(s, e):
        if e.button() == Qt.LeftButton and s.maximum() > s.minimum():
            o = QStyleOptionSlider(); s.initStyleOption(o)
            gr = s.style().subControlRect(QStyle.CC_Slider, o, QStyle.SC_SliderGroove, s)
            hd = s.style().subControlRect(QStyle.CC_Slider, o, QStyle.SC_SliderHandle, s)
            if not hd.contains(e.position().toPoint()):
                v = QStyle.sliderValueFromPosition(s.minimum(), s.maximum(), int(e.position().x() - gr.x() - hd.width() / 2),
                                                   max(1, gr.width() - hd.width()))
                s.setValue(v); s.sliderMoved.emit(v)
        super().mousePressEvent(e)


class Scroll(QScrollArea):
    """Panel con desplazamiento que, si hay sitio, ocupa lo que necesita su contenido."""
    def __init__(s, w):
        super().__init__(); w.setObjectName("page"); s.setWidget(w); s.setWidgetResizable(True)
        s.setFrameShape(QFrame.NoFrame); s.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

    def sizeHint(s):
        h = s.widget().sizeHint(); return QSize(h.width() + 14, h.height() + 4)

    def minimumSizeHint(s): return QSize(200, 90)


def mmss(ms):
    t = max(0, ms) // 1000
    return f"{t // 3600}:{t // 60 % 60:02d}:{t % 60:02d}" if t >= 3600 else f"{t // 60}:{t % 60:02d}"


class Visor(QWidget):
    """Muestra fotogramas de vídeo e imágenes ajustados a su tamaño, recortados a su recuadro."""
    def __init__(s):
        super().__init__(); s.img = None; s.msg = ""
        s.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding); s.setMinimumHeight(160)

    def show_image(s, img):
        s.img = img; s.msg = ""; s.update()

    def clear(s, msg=""):
        s.img = None; s.msg = msg; s.update()

    def paintEvent(s, e):
        q = QPainter(s); q.setRenderHint(QPainter.Antialiasing); q.setRenderHint(QPainter.SmoothPixmapTransform)
        r = s.rect(); path = QPainterPath(); path.addRoundedRect(QRectF(r), 10, 10); q.setClipPath(path)
        q.fillRect(r, QColor("#151514"))
        if s.img is not None and not s.img.isNull():
            sz = s.img.size().scaled(r.size(), Qt.KeepAspectRatio)
            q.drawImage(QRect((r.width() - sz.width()) // 2, (r.height() - sz.height()) // 2, sz.width(), sz.height()), s.img)
        elif s.msg:
            q.setPen(QColor("#9B978E")); q.drawText(r, Qt.AlignCenter, s.msg)
        q.end()


class Enlace(QLabel):
    def __init__(s, html, url, name="by"):
        super().__init__(html); s.url = url; s.setObjectName(name); s.setCursor(Qt.PointingHandCursor)
        s.setTextFormat(Qt.RichText); s.setProperty("hov", "0")

    def _hov(s, v):
        s.setProperty("hov", v); s.style().unpolish(s); s.style().polish(s)

    def enterEvent(s, e): s._hov("1"); super().enterEvent(e)

    def leaveEvent(s, e): s._hov("0"); super().leaveEvent(e)

    def mouseReleaseEvent(s, e):
        if e.button() == Qt.LeftButton and s.rect().contains(e.position().toPoint()): QDesktopServices.openUrl(QUrl(s.url))
        super().mouseReleaseEvent(e)


class Hover(QStyledItemDelegate):
    def __init__(s, t):
        super().__init__(t); s.t = t

    def paint(s, p, o, i):
        t, r = s.t, i.row(); sel = o.state & QStyle.State_Selected
        ps = t.ps[r] if r < len(t.ps) else None; bar = bool(ps and ps["on"])
        if sel: p.fillRect(o.rect, QColor(t.selc))
        elif r == t.hr: p.fillRect(o.rect, QColor(t.hvc))
        oo = QStyleOptionViewItem(o)
        if bar: oo.rect = o.rect.adjusted(0, 2, 0, -16)  # con barra, el texto sube y la barra va debajo
        if i.column() == 2: oo.rect = oo.rect.adjusted(0, 0, -34, 0)  # hueco fijo para el icono de carpeta
        super().paint(p, oo, i)
        if i.column() == 2 and r < len(t.outs) and t.outs[r] and t.ficon is not None:
            ir = t.icon_rect(r); p.save(); p.setRenderHint(QPainter.Antialiasing)
            if r == t.hic: c = QColor(t.fgc); c.setAlpha(30); p.setPen(Qt.NoPen); p.setBrush(c); p.drawRoundedRect(QRectF(ir), 6, 6)
            p.drawPixmap(ir.center().x() - 8, ir.center().y() - 8, 16, 16, t.ficon); p.restore()
        p.save(); p.setRenderHint(QPainter.Antialiasing); p.setPen(Qt.NoPen)
        if r == t.lr and i.column() == 0:
            p.setBrush(QColor("#D97757")); p.drawRoundedRect(QRectF(o.rect.left() + 2, o.rect.top() + 9, 4, o.rect.height() - 18), 2, 2)
        if bar:
            last = t.columnCount() - 1
            x0 = t.columnViewportPosition(0) + 14; x1 = t.columnViewportPosition(last) + t.columnWidth(last) - 12
            band = QRectF(x0, o.rect.bottom() - 13, max(0, x1 - x0), 6); p.setClipRect(o.rect)
            p.setBrush(QColor(t.trk)); p.drawRoundedRect(band, 3, 3)
            w = band.width() * max(0, min(100, ps["v"])) / 100
            if w > 0:
                p.setBrush(QColor(STC.get(ps["st"], t.acc))); p.drawRoundedRect(QRectF(band.left(), band.top(), max(w, 6), 6), 3, 3)
        p.restore()


class Tabla(QTableWidget):
    supr = Signal(); openf = Signal(int)

    def __init__(s, *a):
        super().__init__(*a); s.rb = QRubberBand(QRubberBand.Rectangle, s.viewport()); s.o = None
        s.hr, s.lr, s.hvc = -1, -1, "#F0E9DD"; s.setItemDelegate(Hover(s)); s.setMouseTracking(True)
        s.ps, s.selc, s.trk, s.acc = [], "#F6DCCD", "#E8E1D5", "#D97757"
        s.outs, s.ficon, s.fgc, s.hic = [], None, "#1F1E1D", -1
        s.tipt = QTimer(s); s.tipt.setSingleShot(True); s.tipt.setInterval(1000); s.tipt.timeout.connect(s.show_tip)

    def show_tip(s):
        """Tras 1 s quieto sobre el icono de carpeta, «Mostrar en carpeta» debajo del ratón."""
        from PySide6.QtGui import QCursor
        pt = s.viewport().mapFromGlobal(QCursor.pos())
        if s.on_icon(pt) >= 0: QToolTip.showText(QCursor.pos() + QPoint(0, 22), "Mostrar en carpeta", s.viewport())

    def viewportEvent(s, e):
        if e.type() == QEvent.ToolTip: return True  # sin la etiqueta estándar de Qt
        return super().viewportEvent(e)
        s.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)

    def hover(s, r):
        if r != s.hr: s.hr = r; s.viewport().update()

    def icon_rect(s, r):
        h = s.rowHeight(r); y = s.rowViewportPosition(r); bar = r < len(s.ps) and s.ps[r]["on"]
        top, hh = (y + 2, h - 18) if bar else (y, h)
        x = s.columnViewportPosition(2) + s.columnWidth(2) - 32
        return QRect(x, top + (hh - 26) // 2, 26, 26)

    def on_icon(s, pt):
        r = s.rowAt(pt.y())
        return r if r >= 0 and r < len(s.outs) and s.outs[r] and s.icon_rect(r).contains(pt) else -1

    def mouseDoubleClickEvent(s, e):
        if s.on_icon(e.position().toPoint()) >= 0: return
        super().mouseDoubleClickEvent(e)

    def leaveEvent(s, e):
        s.hic = -1; s.tipt.stop(); QToolTip.hideText(); s.hover(-1); super().leaveEvent(e)

    def keyPressEvent(s, e):
        if e.key() == Qt.Key_Delete: s.supr.emit()
        else: super().keyPressEvent(e)

    def mousePressEvent(s, e):
        pt = e.position().toPoint(); r = s.on_icon(pt)
        if r >= 0:  # el icono de carpeta no selecciona ni abre la fila
            if e.button() == Qt.LeftButton: s.openf.emit(r)
            return
        if not s.indexAt(pt).isValid():
            s.clearSelection(); s.setCurrentCell(-1, -1); s.setFocus()
            if e.button() == Qt.LeftButton: s.o = pt; s.rb.setGeometry(QRect(pt, QSize())); s.rb.show(); return
        super().mousePressEvent(e)

    def mouseMoveEvent(s, e):
        if s.o is None:
            pt = e.position().toPoint(); ic = s.on_icon(pt)
            s.viewport().setCursor(Qt.PointingHandCursor if ic >= 0 else Qt.ArrowCursor)
            if ic != s.hic: s.hic = ic; s.viewport().update(); QToolTip.hideText()
            if ic >= 0: s.tipt.start()  # se reinicia con cada movimiento: cuenta 1 s con el ratón quieto
            else: s.tipt.stop()
            s.hover(s.rowAt(int(e.position().y()))); return super().mouseMoveEvent(e)
        r = QRect(s.o, e.position().toPoint()).normalized(); s.rb.setGeometry(r)
        old = {i.row() for i in s.selectedIndexes()}; sm = s.selectionModel(); rows = []
        s.blockSignals(True); s.clearSelection()
        for i in range(s.rowCount()):
            if r.intersects(QRect(0, s.rowViewportPosition(i), s.viewport().width(), s.rowHeight(i))):
                sm.select(s.model().index(i, 0), QItemSelectionModel.Select | QItemSelectionModel.Rows); rows.append(i)
        if rows: sm.setCurrentIndex(s.model().index(rows[0], 0), QItemSelectionModel.NoUpdate)
        s.blockSignals(False)
        if set(rows) != old: s.itemSelectionChanged.emit()

    def mouseReleaseEvent(s, e):
        if s.o is not None: s.o = None; s.rb.hide(); return
        super().mouseReleaseEvent(e)


class Pop(QFrame):
    """Ventanita que se cierra al pulsar fuera o con Esc."""
    hidden = Signal()

    def __init__(s, parent):
        super().__init__(parent, Qt.Popup | Qt.FramelessWindowHint | Qt.NoDropShadowWindowHint)
        s.setAttribute(Qt.WA_TranslucentBackground)

    def keyPressEvent(s, e):
        if e.key() == Qt.Key_Escape: s.hide()
        else: super().keyPressEvent(e)

    def hideEvent(s, e):
        s.hidden.emit(); super().hideEvent(e)


class Worker(QThread):
    prog = Signal(int, int); tot = Signal(int); done = Signal(int, bool, str)

    def __init__(s, jobs):
        super().__init__(); s.jobs = jobs; s.stopped = False; s.proc = None; s.i = 0

    def run(s):
        s.n = len(s.jobs)
        for s.i, (row, cmds, dur, fit) in enumerate(s.jobs):
            ok, msg = False, "Cancelado"
            if not s.stopped: s.prog.emit(row, 0)
            if fit: ok, msg = s.fit(row, fit)
            for c in ([] if fit else cmds):
                if s.stopped: break
                ok, msg = s.exec(row, c, dur)
                if ok: break
            if not ok:
                if s.stopped: msg = "Cancelado"
                out = fit[2] if fit else cmds[-1][-1]
                try:
                    if os.path.exists(out): os.remove(out)
                except OSError: logging.warning("No se pudo borrar el archivo a medias: %s", out)
                if msg != "Cancelado": logging.warning("Fallo al convertir %s: %s", out, msg)
            s.done.emit(row, ok, msg if (ok and msg == "LIMITE") else ("Listo" if ok else msg))
            s.tot.emit(int((s.i + 1) * 100 / s.n))

    def fit(s, row, f):
        mk, atts, out, lim = f
        for i, a in enumerate(atts):
            if s.stopped: return False, "Cancelado"
            ok, msg = s.exec(row, mk(a), 0)
            if not ok: return False, msg
            if os.path.getsize(out) <= lim: return True, "OK"
            s.prog.emit(row, min(95, int((i + 1) * 100 / len(atts))))
        return True, "LIMITE"

    def exec(s, row, cmd, dur):
        s.proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                                  errors="replace", creationflags=NOWIN)
        tail = []
        for line in s.proc.stdout:
            if line.startswith(("out_time_us=", "out_time_ms=")):
                try: us = int(line.split("=")[1])
                except ValueError: continue
                if dur:
                    p = max(0, min(99, int(us / 1e6 / dur * 100)))
                    s.prog.emit(row, p); s.tot.emit(int((s.i + p / 100) * 100 / s.n))
            elif not re.match(r"^[a-z_0-9]+=", line) and line.strip():
                tail.append(line.strip())
        s.proc.wait()
        return (s.proc.returncode == 0 and not s.stopped), " ".join(tail[-2:])[:200] or "Error"

    def stop(s):
        s.stopped = True
        if s.proc and s.proc.poll() is None: s.proc.kill()


class Win(QMainWindow):
    def __init__(s):
        super().__init__()
        s.setWindowTitle("Conversor de formatos")
        try: s.resize(1200, min(980, s.screen().availableGeometry().height() - 60))
        except Exception: s.resize(1200, 760)
        s.setAcceptDrops(True)
        s.files, s.bars, s.cur, s.worker, s.running, s.used = [], [], None, None, False, set()
        s.reg, s.lreg, s.col = [], [], "#1F1E1D"
        s.conf = load_cfg()
        if s.conf.get("tema") not in ("system", "light", "dark"):
            try: s.conf["tema"] = QSettings("ConversorLocal", "Conversor").value("theme", "system") or "system"
            except Exception: s.conf["tema"] = "system"
        s.ding = QSoundEffect(); s.ding.setSource(QUrl.fromLocalFile(make_ding())); s.ding.setVolume(.6)

        s.add_b = s.btn("Añadir", "add"); s.add_b.clicked.connect(s.pick)
        s.del_b = s.btn("Quitar", "trash"); s.del_b.setObjectName("danger"); s.del_b.clicked.connect(s.remove)
        s.show_b = s.btn("Mostrar en carpeta", "folder"); s.show_b.setEnabled(False); s.show_b.clicked.connect(s.show_sel)
        s.snap, s.gfmt, s.pend = {}, None, {}
        s.snd = s.btn("Sonido al terminar", None, QCheckBox); s.snd.setChecked(True); s.snd.toggled.connect(s.bell)
        s.theme = Combo()
        for t, v in (("Sistema", "system"), ("Claro", "light"), ("Oscuro", "dark")): s.theme.addItem(t, v)
        s.theme.setCurrentIndex(max(0, s.theme.findData(s.conf["tema"])))
        s.theme.setMinimumWidth(140); s.theme.currentIndexChanged.connect(s.set_theme)

        s.table = Tabla(0, 3); s.table.supr.connect(s.remove); s.table.openf.connect(s.open_row)
        s.table.itemSelectionChanged.connect(s.upd_show)
        s.table.setHorizontalHeaderLabels(["Archivo", "Información", "Convertir a"])
        h = s.table.horizontalHeader(); h.setSectionResizeMode(0, QHeaderView.Stretch); h.setSectionResizeMode(1, QHeaderView.Stretch)
        h.setSectionResizeMode(2, QHeaderView.Fixed); s.table.setColumnWidth(2, 205); h.setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter); h.setHighlightSections(False)
        s.table.verticalHeader().hide(); s.table.setShowGrid(False); s.table.setWordWrap(False)
        s.table.setSelectionBehavior(QAbstractItemView.SelectRows); s.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        s.table.setSelectionMode(QAbstractItemView.ExtendedSelection)
        s.table.setContextMenuPolicy(Qt.CustomContextMenu); s.table.customContextMenuRequested.connect(s.menu)
        s.loaded = None; s.table.cellDoubleClicked.connect(lambda r, _c: s.load(r))

        s.same = s.btn("Misma carpeta que el original", "folder", QCheckBox); s.same.setChecked(True)
        s.outdir = QLineEdit(); s.outdir.setReadOnly(True); s.outdir.setPlaceholderText("Carpeta de destino")
        s.brw = s.btn("Examinar…", "open"); s.brw.clicked.connect(s.browse); s.same.toggled.connect(s.same_toggled)

        s.player = QMediaPlayer(); s.ao = QAudioOutput(); s.ao.setVolume(.7); s.player.setAudioOutput(s.ao)
        s.visor = Visor(); s.visor.installEventFilter(s); s.peek = False
        s.sink = QVideoSink(); s.player.setVideoSink(s.sink); s.sink.videoFrameChanged.connect(s.on_frame)
        s.pl = QPushButton(); s.pl.setObjectName("play"); s.pl.clicked.connect(s.toggle); s.ic = {}
        s.back = QPushButton(); s.fwd = QPushButton()
        for b, t in ((s.back, "Retroceder 10 segundos"), (s.fwd, "Avanzar 10 segundos")):
            b.setObjectName("seek"); b.setIconSize(QSize(20, 20))
        s.back.clicked.connect(s.seek_back); s.fwd.clicked.connect(s.seek_fwd)
        s.pos = Barra(); s.tl = QLabel("0:00 / 0:00"); s.tl.setObjectName("muted"); s.dur = 0
        s.mute_b = QPushButton(); s.mute_b.setObjectName("icon"); s.mute_b.clicked.connect(s.toggle_mute)
        s.vol = Barra(); s.vol.setRange(0, 100); s.vol.setValue(70); s.vol.setFixedWidth(90); s.prev_vol = 70
        s.vol.valueChanged.connect(s.vol_icon)
        s.player.durationChanged.connect(lambda x: (setattr(s, "dur", x), s.pos.setRange(0, x), s.tl.setText(f"{mmss(s.player.position())} / {mmss(x)}")))
        s.player.positionChanged.connect(s.on_pos)
        QShortcut(QKeySequence(Qt.Key_Space), s, activated=s.space)
        s.player.playbackStateChanged.connect(s.upd_icon)
        s.pos.sliderMoved.connect(s.player.setPosition); s.vol.valueChanged.connect(lambda v: s.ao.setVolume(v / 100))

        s.fmt, s.vcodec, s.q, s.res, s.fps, s.abr, s.sr, s.ch = (Combo() for _ in range(8))
        s.fmt.setIconSize(QSize(18, 18))
        for k, l in OUT.items():
            for e in l: s.fmt.addItem(e.upper() + (" (Recomendado)" if e == RECO[k] else ""), e)
        t1 = QWidget(); t1.setObjectName("page"); f = QFormLayout(t1); f.setRowWrapPolicy(QFormLayout.WrapLongRows); f.setVerticalSpacing(10); f.setHorizontalSpacing(16); f.setLabelAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        for key, lab, w in (("convert", "Formato de salida", s.fmt), ("codec", "Códec de vídeo", s.vcodec), ("quality", "Calidad", s.q),
                            ("res", "Resolución", s.res), ("fps", "Fotogramas", s.fps), ("vol", "Bitrate de audio", s.abr),
                            ("freq", "Frecuencia", s.sr), ("ch", "Canales", s.ch)):
            f.addRow(s.lab(key, lab), w)
        s.hint1 = QLabel(""); s.hint1.setObjectName("hint"); s.hint1.setWordWrap(True); s.hint1.setMinimumHeight(18); f.addRow(s.hint1)
        t2 = QWidget(); t2.setObjectName("page"); g = QFormLayout(t2); g.setVerticalSpacing(12)
        s.size_on = s.btn("Comprimir a un tamaño máximo", "compress", QCheckBox)
        s.mb = Num(); s.mb.setDecimals(2); s.mb.setRange(0.01, 100000); s.mb.setValue(25)
        s.unit = Combo(); [s.unit.addItem(u, u) for u in UN]; s.unit.setCurrentIndex(1)
        hb = QHBoxLayout(); hb.addWidget(s.mb, 1); hb.addWidget(s.unit)
        s.gpu = s.btn("Aceleración por GPU NVIDIA (si falla, usa CPU)", "gpu", QCheckBox)
        s.strip = s.btn("Quitar metadatos", "tag", QCheckBox)
        s.hint2 = QLabel(""); s.hint2.setObjectName("hint"); s.hint2.setWordWrap(True); s.hint2.setMinimumHeight(18)
        g.addRow(s.size_on); g.addRow(hb); g.addRow(s.hint2); g.addRow(s.gpu); g.addRow(s.strip)
        s.panel = QTabWidget(); s.panel.addTab(t1, "Ajustes"); s.panel.addTab(t2, "Avanzado"); s.panel.tabBar().installEventFilter(s)
        for cb in (s.fmt, s.vcodec, s.q, s.res, s.fps, s.abr, s.sr, s.ch, s.unit):
            cb.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon); cb.setMinimumContentsLength(10)
        # cada archivo guarda sus ajustes; solo se guardan los cambios hechos por el usuario
        s.loading = False
        for k in ("fmt", "vcodec", "q", "res", "fps", "abr", "sr", "ch", "unit"):
            getattr(s, k).activated.connect(lambda _i, k=k: s.changed(k))
        s.size_on.clicked.connect(lambda *_: s.changed("size_on")); s.size_on.toggled.connect(s.size_ui); s.strip.clicked.connect(lambda *_: s.changed("strip"))
        s.mb.valueChanged.connect(lambda *_: s.changed("mb"))
        s.all_b = s.btn("Aplicar cambios a toda la lista", "all", QCheckBox); s.all_b.toggled.connect(s.all_toggled)

        s.tot = QProgressBar(); s.tot.setTextVisible(False); s.st = QLabel("Arrastra archivos para empezar")
        s.ver = QLabel(f"Versión {VERSION}"); s.ver.setObjectName("by")
        s.by = Enlace("por <b>Danigraphic</b>", REDES[0][1])
        s.about_b = s.btn("Acerca de", "info"); s.about_b.setObjectName("about"); s.about_b.setIconSize(QSize(13, 13)); s.about_b.clicked.connect(s.show_about)
        s.help_b = s.btn("Cómo usar", "help"); s.help_b.setObjectName("about"); s.help_b.setIconSize(QSize(13, 13)); s.help_b.clicked.connect(s.show_help)
        s.hpop, s.hpop_t = None, 0.0
        s.detail = {}
        s.rt = QTimer(s); s.rt.setSingleShot(True); s.rt.timeout.connect(s.reset_bar)
        s.go = QPushButton("Convertir"); s.go.setObjectName("go"); s.go.clicked.connect(s.convert)
        s.cancel = s.btn("Cancelar", "cancel"); s.cancel.setObjectName("danger"); s.cancel.setEnabled(False); s.cancel.clicked.connect(lambda: s.worker and s.worker.stop())

        def card():
            fr = QFrame(); fr.setObjectName("card"); v = QVBoxLayout(fr); v.setContentsMargins(14, 12, 14, 14); v.setSpacing(10); return fr, v

        def title(text, extra=None):
            hl = QHBoxLayout(); t = QLabel(text); t.setObjectName("sect"); hl.addWidget(t); hl.addStretch()
            if extra: hl.addWidget(extra)
            return hl

        s.setMinimumSize(670, 434)
        root = QWidget(); root.setObjectName("root"); s.setCentralWidget(root)
        lay = QVBoxLayout(root); lay.setContentsMargins(16, 14, 16, 14); lay.setSpacing(12)
        top = QHBoxLayout(); top.setSpacing(8)
        for w in (s.add_b, s.del_b, s.show_b): top.addWidget(w)
        top.addStretch(); top.addWidget(s.snd); top.addSpacing(10); top.addWidget(s.theme); lay.addLayout(top)
        L, ll = card(); s.Lcard, s.Rcol = L, None
        ll.addLayout(title("Archivos", s.lab("drop", "Arrastra aquí tus archivos o haz clic derecho › Importar", True)))
        ll.addWidget(s.table, 1)
        s.orow = QBoxLayout(QBoxLayout.LeftToRight); s.orow.setSpacing(8); s.orow.addWidget(s.same)
        od = QHBoxLayout(); od.setSpacing(8); od.addWidget(s.outdir, 1); od.addWidget(s.brw); s.orow.addLayout(od, 1)
        s.outdir.setMinimumWidth(60); ll.addLayout(s.orow); L.installEventFilter(s)
        R = QWidget(); R.setObjectName("page"); rl = QVBoxLayout(R); rl.setContentsMargins(0, 0, 6, 0); rl.setSpacing(12)
        P, pl = card(); pl.addLayout(title("Vista previa")); pl.addWidget(s.visor, 1)
        pl.addSpacing(8); pl.addWidget(s.pos)
        cr = QHBoxLayout(); cr.setSpacing(6)
        for w in (s.back, s.pl, s.fwd): cr.addWidget(w)
        cr.addSpacing(8); cr.addWidget(s.tl); cr.addStretch(); cr.addWidget(s.mute_b); cr.addWidget(s.vol)
        pl.addLayout(cr); rl.addWidget(P, 1); s.Rcol = R
        A, al = card(); al.setContentsMargins(14, 12, 14, 14); al.setSpacing(4); al.addWidget(s.all_b); al.addWidget(s.panel); rl.addWidget(A, 0)
        A.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        s.rscroll = QScrollArea(); s.rscroll.setWidget(R); s.rscroll.setWidgetResizable(True); s.rscroll.setFrameShape(QFrame.NoFrame)
        s.rscroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff); s.rscroll.viewport().installEventFilter(s)
        sp = QSplitter(); sp.setHandleWidth(12); sp.setChildrenCollapsible(False)
        sp.addWidget(L); sp.addWidget(s.rscroll); sp.setSizes([640, 520]); lay.addWidget(sp, 1)
        lay.addWidget(s.tot)
        s.foot = QWidget(); fl = QHBoxLayout(s.foot); fl.setContentsMargins(0, 0, 18, 0); fl.setSpacing(8)
        for i, w in enumerate((s.about_b, s.ver, s.by)):
            if i: d = QLabel("•"); d.setObjectName("dot"); d.setAlignment(Qt.AlignCenter); fl.addWidget(d)
            fl.addWidget(w, 0, Qt.AlignVCenter)
        for b in (s.cancel, s.go): b.setMinimumWidth(b.sizeHint().width())
        s.st.setMinimumWidth(60)
        s.bt = QGridLayout(); s.bt.setHorizontalSpacing(8); s.bt.setVerticalSpacing(6); s.bt.setColumnStretch(1, 1); s.foot_row = None
        s.bt.addWidget(s.help_b, 0, 0); s.bt.addWidget(s.st, 0, 1); s.bt.addWidget(s.cancel, 0, 3); s.bt.addWidget(s.go, 0, 4)
        lay.addLayout(s.bt); s.place_foot()
        s.build_about(root)
        s.rscroll.setMinimumWidth(R.minimumSizeHint().width() + 14)
        s.panel.tabBar().setMouseTracking(True)
        for typ in (QPushButton, QComboBox, QSlider):  # mano en lo que se puede pulsar
            for w in s.findChildren(typ): s.hand(w)

        try: QApplication.styleHints().colorSchemeChanged.connect(lambda *_: s.theme.currentData() == "system" and s.set_theme())
        except Exception: pass
        if not (FF and FP):
            QMessageBox.critical(s, "FFmpeg no encontrado", "Instala FFmpeg ejecutando instalar.bat de nuevo, o con:\nwinget install Gyan.FFmpeg\ny vuelve a abrir la app.")
            s.go.setEnabled(False)
        s.set_theme(); s.refresh()

    def btn(s, text, key, cls=QPushButton):
        w = (Casilla if cls is QCheckBox else cls)(text)
        if key: s.reg.append((w, G[key]))
        return w

    def lab(s, key, text, muted=False):
        w = QWidget(); hl = QHBoxLayout(w); hl.setContentsMargins(0, 0, 0, 0); hl.setSpacing(6)
        i = QLabel(); s.lreg.append((i, G[key])); t = QLabel(text)
        if muted: t.setObjectName("muted")
        hl.addWidget(i); hl.addWidget(t); hl.addStretch(); return w

    def bell(s, *_):
        s.snd.setIcon(gicon(G["bell"] if s.snd.isChecked() else G["bell_off"], s.col))

    def apply_icons(s):
        c = s.col
        for w, code in s.reg: w.setIcon(gicon(code, c))
        for l, code in s.lreg: l.setPixmap(gpix(code, c))
        for i in range(s.fmt.count()):
            e = s.fmt.itemData(i); k = next(k for k, v in OUT.items() if e in v); s.fmt.setItemIcon(i, gicon(IC[k], TC[k]))
        for i, k in enumerate(("system", "light", "dark")): s.theme.setItemIcon(i, gicon(G[k], c))
        for i, k in enumerate(("settings", "tools")): s.panel.setTabIcon(i, gicon(G[k], c))
        s.go.setIcon(gicon(G["convert"], "#FFFFFF")); s.bell(); s.vol_icon()
        s.table.ficon, s.table.fgc = gpix(G["folder"], c), c; s.table.viewport().update()
        s.back.setIcon(seek_icon(c, False)); s.fwd.setIcon(seek_icon(c, True))

    # ---------- Acerca de (tarjeta dentro de la ventana) ----------
    def build_about(s, root):
        s.scrim = QWidget(root); s.scrim.setObjectName("scrim"); s.scrim.setAttribute(Qt.WA_StyledBackground, True); s.scrim.hide()
        s.scrim.installEventFilter(s)
        card = QFrame(s.scrim); card.setObjectName("aboutcard"); card.setFixedWidth(380); s.acard = card
        v = QVBoxLayout(card); v.setContentsMargins(22, 16, 16, 20); v.setSpacing(8)
        top = QHBoxLayout(); top.addStretch(); xb = s.btn("", "close"); xb.setObjectName("x"); xb.clicked.connect(s.hide_about); top.addWidget(xb); v.addLayout(top)
        ic = QLabel(); ic.setAlignment(Qt.AlignCenter)
        ico = Path(__file__).with_name("conversor.ico")
        if ico.exists(): ic.setPixmap(QIcon(str(ico)).pixmap(56, 56))
        v.addWidget(ic)
        t = QLabel("Conversor de formatos"); t.setObjectName("atitle"); t.setAlignment(Qt.AlignCenter); v.addWidget(t)
        ver = QLabel(f"Versión {VERSION}"); ver.setObjectName("muted"); ver.setAlignment(Qt.AlignCenter); v.addWidget(ver)
        v.addSpacing(8)
        dev = QLabel("Desarrollado con IA por <b>@danigraphic</b>"); dev.setAlignment(Qt.AlignCenter); v.addWidget(dev)
        rr = QHBoxLayout(); rr.setSpacing(6); rr.addStretch()
        for i, (n, u) in enumerate(REDES):
            if i: d = QLabel("•"); d.setObjectName("dot"); rr.addWidget(d)
            rr.addWidget(Enlace(n, u, "red"))
        rr.addStretch(); v.addLayout(rr)
        v.addSpacing(10)
        lic = QLabel("Gratis y de código abierto (licencia MIT). Funciona sin conexión: tus archivos no salen de tu PC. "
                     "Usa FFmpeg, que se instala aparte. Proyecto independiente, sin relación con FFmpeg, NVIDIA ni Microsoft.")
        lic.setObjectName("muted"); lic.setWordWrap(True); lic.setAlignment(Qt.AlignCenter); v.addWidget(lic)
        QShortcut(QKeySequence(Qt.Key_Escape), s, activated=s.hide_about)

    def show_about(s):
        s.scrim.setGeometry(s.centralWidget().rect()); s.place_about(); s.scrim.show(); s.scrim.raise_()

    def hide_about(s):
        s.scrim.hide()

    def place_about(s):
        c = s.acard; c.adjustSize(); r = s.scrim.rect()
        c.move((r.width() - c.width()) // 2, max(10, (r.height() - c.height()) // 2))

    # ---------- Cómo usar (tarjeta que sale del botón) ----------
    def hand(s, w):
        w.setProperty("hand", True); w.setCursor(Qt.PointingHandCursor if w.isEnabled() else Qt.ArrowCursor)

    def build_help(s):
        p = Pop(s); v = QVBoxLayout(p); v.setContentsMargins(0, 0, 0, 0)
        c = QFrame(); c.setObjectName("pop"); c.setFixedWidth(370); v.addWidget(c)
        cl = QVBoxLayout(c); cl.setContentsMargins(18, 14, 18, 16); cl.setSpacing(10)
        t = QLabel("Cómo usar"); t.setObjectName("ptitle"); cl.addWidget(t)
        for n, txt in enumerate((
                "Añade archivos: arrástralos a la ventana o pulsa «Añadir».",
                "Si no cambias nada, cada archivo se convierte al formato recomendado para su tipo: vídeos a MP4, audios a MP3 e imágenes a JPG. Lo ves en la columna «Convertir a».",
                "Para elegir otro formato, abre el archivo con doble clic y cámbialo. La calidad y las demás opciones se mantienen como en el original si no las tocas.",
                "Para que todos se conviertan al mismo formato, activa «Aplicar cambios a toda la lista»: los ajustes del archivo abierto se copian a los demás. Los que no se pueden convertir a ese formato salen como «No compatible» y no se tocan. Al desactivarla, cada uno vuelve a lo que tenía.",
                "Pulsa «Convertir»: se convierte el archivo abierto o, si tienes activado «Aplicar cambios a toda la lista», toda la lista. El progreso aparece debajo de cada archivo.",
                "Los archivos nuevos se guardan junto al original, salvo que elijas otra carpeta. Para verlos, pulsa el icono de carpeta de cada fila o «Mostrar en carpeta»."), 1):
            row = QHBoxLayout(); row.setSpacing(10)
            nl = QLabel(str(n)); nl.setObjectName("num"); nl.setAlignment(Qt.AlignCenter); row.addWidget(nl, 0, Qt.AlignTop)
            tl = QLabel(txt); tl.setWordWrap(True); row.addWidget(tl, 1); cl.addLayout(row)
        tip = QFrame(); tip.setObjectName("tip"); tv = QVBoxLayout(tip); tv.setContentsMargins(12, 10, 12, 10)
        tt = QLabel("<b>Un clic:</b> selecciona el archivo para quitarlo de la lista (Supr o «Quitar»). "
                    "No cambia la vista previa ni los ajustes.<br><br>"
                    "<b>Doble clic:</b> abre el archivo en la vista previa y en los ajustes. Lo que cambies se aplica "
                    "solo a ese archivo, o a toda la lista si «Aplicar cambios a toda la lista» está activado.")
        tt.setWordWrap(True); tv.addWidget(tt); cl.addSpacing(2); cl.addWidget(tip)
        p.hidden.connect(lambda: setattr(s, "hpop_t", time.monotonic())); s.hpop = p

    def show_help(s):
        if time.monotonic() - s.hpop_t < .25: return  # el mismo clic que la ha cerrado no la vuelve a abrir
        if s.hpop is None: s.build_help()
        p = s.hpop; p.resize(p.sizeHint()); b = s.help_b; g = b.mapToGlobal(QPoint(0, 0))
        x, y = g.x(), g.y() - p.height() - 6
        try:
            a = b.screen().availableGeometry(); x = max(a.left() + 6, min(x, a.right() - p.width() - 6))
            if y < a.top() + 6: y = g.y() + b.height() + 6
        except Exception: pass
        p.move(x, y); p.show()

    def place_foot(s):
        """En ancho, el pie va junto a los botones; en estrecho, debajo, para no cortar nada."""
        row = 1 if s.width() < 1000 else 0
        if row == s.foot_row: return
        s.bt.removeWidget(s.foot)
        if row: s.bt.addWidget(s.foot, 1, 0, 1, 5, Qt.AlignLeft)
        else: s.bt.addWidget(s.foot, 0, 2)
        s.foot_row = row

    def resizeEvent(s, e):
        super().resizeEvent(e)
        if hasattr(s, "bt"): s.place_foot()
        if hasattr(s, "scrim") and s.scrim.isVisible(): s.scrim.setGeometry(s.centralWidget().rect()); s.place_about()

    def identity(s):
        base = Path(__file__).resolve().parent; pyw = Path(sys.executable).with_name("pythonw.exe")
        window_identity(int(s.winId()), APPID, f'"{pyw}" "{base / "Conversor.pyw"}"', f'{base / "conversor.ico"},0', "Conversor de formatos")

    def titlebar(s, dark):
        try:
            import ctypes; v = ctypes.c_int(1 if dark else 0)
            ctypes.windll.dwmapi.DwmSetWindowAttribute(int(s.winId()), 20, ctypes.byref(v), 4)
        except Exception: pass

    # ---------- una sola ventana ----------
    def ipc(s, srv):
        c = srv.nextPendingConnection()
        if not c: return
        buf = b""
        while c.waitForReadyRead(400): buf += bytes(c.readAll())
        buf += bytes(c.readAll()); c.disconnectFromServer()
        try: msg = json.loads(buf.decode("utf-8") or "{}")
        except Exception: logging.exception("Mensaje no válido de otra instancia"); return
        if msg.get("cmd") == "salir": s.close(); return
        s.add(msg.get("files") or []); s.front()

    def front(s):
        if s.isMinimized(): s.showNormal()
        s.show(); s.raise_(); s.activateWindow()
        try:
            import ctypes; ctypes.windll.user32.SetForegroundWindow(int(s.winId()))
        except Exception: pass

    # ---------- tema ----------
    def set_theme(s, *_):
        m = s.theme.currentData(); s.conf["tema"] = m; save_cfg(s.conf)
        dark = m == "dark" or (m == "system" and sysdark())
        c = dict(DARK if dark else LIGHT); c["tick"] = make_tick(); s.col = c["fg"]
        c["chev"], c["chevd"] = make_arrow(c["fg"]), make_arrow(c["mut"])
        c["up"], c["upd"] = make_arrow(c["fg"], True), make_arrow(c["mut"], True)
        s.table.hvc, s.table.selc, s.table.trk, s.table.acc = c["hv"], c["sel"], c["track"], c["ac"]; app = QApplication.instance(); pal = QPalette()
        for role, k in ((QPalette.Window, "bg"), (QPalette.WindowText, "fg"), (QPalette.Base, "card"), (QPalette.AlternateBase, "hv"),
                        (QPalette.Text, "fg"), (QPalette.Button, "card"), (QPalette.ButtonText, "fg"), (QPalette.Highlight, "sel"),
                        (QPalette.HighlightedText, "fg"), (QPalette.ToolTipBase, "card"), (QPalette.ToolTipText, "fg"),
                        (QPalette.PlaceholderText, "mut")):
            pal.setColor(role, QColor(c[k]))
        app.setPalette(pal)
        s.ic = {k: mkicon(k, c["fg"]) for k in ("play", "pause")}; s.upd_icon()
        q = QSS
        for k in sorted(c, key=len, reverse=True): q = q.replace("@" + k, c[k])
        QApplication.instance().setStyleSheet(q)
        s.apply_icons(); s.titlebar(dark)

    def upd_icon(s, *_):
        s.pl.setIcon(s.ic["pause" if s.player.playbackState() == QMediaPlayer.PlayingState else "play"])

    def reset_bar(s):
        if s.running: return
        s.tot.setValue(0); s.st.setText("Listo para convertir" if s.files else "Arrastra archivos para empezar")

    def deselect(s):
        s.table.clearSelection(); s.table.setCurrentCell(-1, -1)

    def reselect(s):
        r = s.lrow()
        if r < 0: return
        sel = {i.row() for i in s.table.selectedIndexes()}
        if sel != {r}: s.table.selectRow(r)

    # ---------- archivos ----------
    def tk(s):
        return kind_ext(s.fmt.currentData())

    def lcfg(s):
        r = s.lrow(); return s.files[r][1]["cfg"] if r >= 0 else None

    def wval(s, k):
        if k in ("size_on", "strip"): return getattr(s, k).isChecked()
        if k == "mb": return s.mb.value()
        return getattr(s, k).currentData()

    def changed(s, k):
        """El usuario cambia un ajuste: se guarda en el archivo abierto y, si está activado, en el resto donde tenga sentido."""
        c = s.lcfg()
        if s.loading or c is None: return
        val, tk0, r0 = s.wval(k), kind_ext(c["fmt"]), s.lrow()
        for r, (src, d) in enumerate(s.files):
            oc = d["cfg"]; old = oc["fmt"]
            if r == r0:
                set_fmt(oc, val) if k == "fmt" else oc.__setitem__(k, val)
            elif not s.all_b.isChecked(): continue
            elif k == "fmt":
                if compat(d["kind"], kind_ext(val)): set_fmt(oc, val)
            elif not s.nc(d) and kind_ext(oc["fmt"]) == tk0 and (k != "vcodec" or val in VC.get(oc["fmt"], ([],))[0]):
                oc[k] = val
            if oc["fmt"] != old and r < len(s.table.ps): s.table.ps[r] = dict(on=False, v=0, st="", t="")
        if k == "fmt":
            if s.all_b.isChecked(): s.gfmt = val
            s.refresh()
        s.targets()

    def all_toggled(s, on):
        """Al marcar: los ajustes del archivo abierto pasan a los compatibles. Al desmarcar: los demás vuelven a lo que tenían."""
        lc = s.lcfg()
        if on:
            s.snap = {src: dict(d["cfg"]) for src, d in s.files}; s.gfmt = lc["fmt"] if lc else None
            for src, d in s.files:
                if lc and src != s.loaded and compat(d["kind"], kind_ext(lc["fmt"])): d["cfg"].update(dict(lc))
        else:
            for src, d in s.files:
                if src != s.loaded and src in s.snap: d["cfg"].update(s.snap[src])
            s.snap, s.gfmt = {}, None
        s.targets()

    def nc(s, d):
        return bool(s.all_b.isChecked() and s.gfmt and not compat(d["kind"], kind_ext(s.gfmt)))

    def apply_cfg(s):
        """Pone en los ajustes los valores guardados del archivo abierto."""
        c = s.lcfg() or defcfg(None); s.loading = True
        for k in ("vcodec", "q", "res", "fps", "abr", "sr", "ch", "unit"):
            cb = getattr(s, k); i = cb.findData(c[k]) if c[k] is not None else 0
            cb.blockSignals(True); cb.setCurrentIndex(max(0, i)); cb.blockSignals(False)
        s.size_on.setChecked(c["size_on"]); s.strip.setChecked(c["strip"]); s.mb.setValue(c["mb"]); s.loading = False
        s.size_ui()

    def size_ui(s, *_):
        """Valor y unidad solo se pueden tocar con la casilla marcada; al desmarcarla se conservan."""
        on = s.size_on.isEnabled() and s.size_on.isChecked(); s.mb.setEnabled(on); s.unit.setEnabled(on)

    def rowtxt(s, r):
        ps = s.table.ps[r] if r < len(s.table.ps) else None; d = s.files[r][1]
        f = s.gfmt if ps and ps.get("nc") else d["cfg"]["fmt"]
        return "→ " + f.upper() + (f' · {ps["t"]}' if ps and ps["t"] else "")

    def targets(s):
        """Columna «Convertir a»: formato, estado, «No compatible» con la casilla marcada e icono de carpeta."""
        for r, (src, d) in enumerate(s.files):
            if r >= len(s.table.ps): break
            ps = s.table.ps[r]
            if s.nc(d):
                if not ps.get("nc") or ps.get("g") != s.gfmt:
                    s.table.ps[r] = dict(on=True, v=100, st="err", t="No compatible", nc=True, g=s.gfmt)
            elif ps.get("nc") or (ps["on"] and ps.get("f") not in (None, d["cfg"]["fmt"])):
                s.table.ps[r] = dict(on=False, v=0, st="", t="")
            it = s.table.item(r, 2)
            if it and it.text() != s.rowtxt(r): it.setText(s.rowtxt(r))
        s.table.outs = [bool(d.get("out")) for _, d in s.files]
        s.table.viewport().update(); s.upd_show()

    def upd_show(s, *_):
        rows = {i.row() for i in s.table.selectedIndexes()}
        n = sum(1 for r in rows if r < len(s.files) and s.files[r][1].get("out"))  # archivos, no carpetas
        s.show_b.setEnabled(n > 0); s.show_b.setText(f"Mostrar en carpeta ({n})" if n > 1 else "Mostrar en carpeta")

    def open_row(s, r):
        if r < len(s.files) and s.files[r][1].get("out") and not show_in_folder(s.files[r][1]["out"]):
            QMessageBox.information(s, "Mostrar en carpeta", "La carpeta de este archivo ya no existe.")

    def show_sel(s):
        """Abre una vez cada carpeta de los archivos seleccionados ya exportados."""
        seen = set()
        for r in sorted({i.row() for i in s.table.selectedIndexes()}):
            o = s.files[r][1].get("out") if r < len(s.files) else None
            if not o: continue
            k = os.path.normcase(os.path.dirname(os.path.abspath(o)))
            if k in seen: continue
            seen.add(k); show_in_folder(o)

    def setps(s, r, **kw):
        if r >= len(s.table.ps): return
        kw.setdefault("nc", False); kw.setdefault("f", s.files[r][1]["cfg"]["fmt"])
        s.table.ps[r].update(kw); it = s.table.item(r, 2)
        if it: it.setText(s.rowtxt(r))
        s.table.viewport().update()

    def pick(s):
        p, _ = QFileDialog.getOpenFileNames(s, "Importar archivos"); s.add(p)

    def add(s, paths):
        if s.running: return
        first, n0 = not s.files, len(s.files)
        for p in paths:
            if kind_of(p) and all(p != f[0] for f in s.files):
                d = probe(p); d["cfg"] = defcfg(d["kind"]); s.files.append((p, d))
        if len(s.files) == n0: return
        s.rebuild()
        if s.loaded is None: s.load(n0)
        else: s.deselect(); s.table.selectRow(n0)

    def mark_loaded(s):
        s.table.lr = s.lrow()
        for r in range(s.table.rowCount()):
            for c in (0, 1):
                it = s.table.item(r, c)
                if it: f = it.font(); f.setBold(r == s.table.lr); it.setFont(f)
        s.table.viewport().update()

    def lrow(s):
        return next((i for i, f in enumerate(s.files) if f[0] == s.loaded), -1)

    def rebuild(s):
        s.detail = {}; s.table.setRowCount(0); s.table.lr = s.lrow(); s.table.ps = []
        for src, d in s.files:
            r = s.table.rowCount(); s.table.insertRow(r); s.table.ps.append(dict(on=False, v=0, st="", t=""))
            s.table.setItem(r, 0, QTableWidgetItem(Path(src).name)); s.table.setItem(r, 1, QTableWidgetItem(info_txt(src, d)))
            s.table.setItem(r, 2, QTableWidgetItem(s.rowtxt(r)))
            if src == s.loaded:
                for c in (0, 1):
                    f = s.table.item(r, c).font(); f.setBold(True); s.table.item(r, c).setFont(f)
            s.table.setRowHeight(r, 50)
        if not s.running and not s.rt.isActive(): s.reset_bar()
        s.targets()

    def remove(s, clear=False):
        if s.running: return
        rows = sorted({i.row() for i in s.table.selectedIndexes()}, reverse=True)
        if clear: s.files = []
        elif rows:
            for r in rows: del s.files[r]
        else: return
        if s.lrow() < 0: s.unload()
        s.rebuild(); s.deselect()

    def menu(s, pos):
        row = s.table.rowAt(pos.y()); det = s.detail.get(row) if row >= 0 else None
        m = QMenu(s); rounded_popup(m)
        dv = m.addAction(gicon(G["info"], s.col), "Ver detalle") if det else None
        if dv: m.addSeparator()
        sf = m.addAction(gicon(G["folder"], s.col), "Mostrar en carpeta"); sf.setEnabled(s.show_b.isEnabled()); m.addSeparator()
        a = m.addAction(gicon(G["open"], s.col), "Importar archivos…")
        b = m.addAction(gicon(G["trash"], s.col), "Quitar seleccionados"); c = m.addAction(gicon(G["clear"], s.col), "Vaciar lista")
        x = m.exec(s.table.viewport().mapToGlobal(pos))
        if dv is not None and x == dv: QMessageBox.information(s, "Detalle", det)
        elif x == sf: s.show_sel()
        elif x == a: s.pick()
        elif x == b: s.remove()
        elif x == c: s.remove(True)

    def dragEnterEvent(s, e):
        if e.mimeData().hasUrls(): e.acceptProposedAction()

    def dropEvent(s, e):
        s.add([u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()])

    # ---------- salida ----------
    def browse(s):
        d = QFileDialog.getExistingDirectory(s, "Carpeta de destino")
        if d: s.outdir.setText(d); s.same.setChecked(False)
        elif not s.outdir.text(): s.same.setChecked(True)

    def same_toggled(s, on):
        if not on and not s.outdir.text(): s.browse()

    def outpath(s, src, ext):
        base = Path(src).parent if s.same.isChecked() or not s.outdir.text() else Path(s.outdir.text())
        st = Path(src).stem; p = base / f"{st}.{ext}"; n = 1
        while p.exists() or str(p) in s.used: p = base / f"{st} ({n}).{ext}"; n += 1
        s.used.add(str(p)); return str(p)

    # ---------- vista previa ----------
    def on_pos(s, p):
        if not s.pos.isSliderDown(): s.pos.setValue(p)
        s.tl.setText(f"{mmss(p)} / {mmss(s.dur)}")

    def seek(s, d):
        dur = s.player.duration() or s.dur
        if not dur or not s.cur or s.cur["kind"] == "image": return
        p = max(0, min(dur, s.player.position() + d))
        s.player.setPosition(p)
        # en pausa algunos sistemas no avisan del cambio: se actualizan barra y tiempo a mano
        s.pos.setValue(p); s.tl.setText(f"{mmss(p)} / {mmss(dur)}")

    def seek_back(s, *_): s.seek(-10000)

    def seek_fwd(s, *_): s.seek(10000)

    def space(s):
        fw = QApplication.focusWidget()
        if isinstance(fw, (QLineEdit, QAbstractSpinBox)): return
        if s.cur and s.cur["kind"] != "image" and not s.player.source().isEmpty(): s.toggle()

    def toggle_mute(s):
        if s.vol.value() > 0: s.prev_vol = s.vol.value(); s.vol.setValue(0)
        else: s.vol.setValue(s.prev_vol or 70)

    def vol_icon(s, *_):
        v = s.vol.value(); s.ao.setVolume(v / 100)
        s.mute_b.setIcon(gicon(G["mute"] if v == 0 else G["vol"], s.col))

    def square(s):
        """Vista previa como mínimo en proporción 4:3 (horizontal), sin pasar del alto visible para que sus controles se vean siempre."""
        cap = s.rscroll.viewport().height() - 130
        h = max(160, min(s.visor.width() * 3 // 4, cap))
        if s.visor.minimumHeight() != h: s.visor.setMinimumHeight(h)

    def on_frame(s, fr):
        if not fr.isValid() or not s.cur or s.cur["kind"] != "video": return
        s.visor.show_image(fr.toImage())
        if s.peek:
            s.peek = False; s.player.pause(); s.player.setPosition(0); s.ao.setMuted(False)

    def eventFilter(s, o, e):
        if e.type() == QEvent.EnabledChange and isinstance(o, QWidget) and o.property("hand"):
            o.setCursor(Qt.PointingHandCursor if o.isEnabled() else Qt.ArrowCursor)
        if e.type() == QEvent.MouseMove and o is s.panel.tabBar():
            o.setCursor(Qt.PointingHandCursor if o.tabAt(e.position().toPoint()) >= 0 else Qt.ArrowCursor)
        if e.type() == QEvent.Wheel and o is s.panel.tabBar():  # la rueda desplaza la página, no cambia de pestaña
            QApplication.sendEvent(s.rscroll.viewport(), e); return True
        if o is getattr(s, "scrim", None) and e.type() == QEvent.MouseButtonPress and not s.acard.geometry().contains(e.position().toPoint()):
            s.hide_about(); return True
        if e.type() == QEvent.Resize and o is s.Lcard:
            # en estrecho, la carpeta de destino pasa a la línea de debajo
            s.orow.setDirection(QBoxLayout.TopToBottom if o.width() < 560 else QBoxLayout.LeftToRight)
            s.table.setColumnWidth(2, max(120, min(205, o.width() * 33 // 100)))
        if e.type() == QEvent.Resize and (o is s.visor or o is s.rscroll.viewport()):
            s.square()
        elif e.type() == QEvent.MouseButtonPress and isinstance(o, QWidget) and s.Rcol is not None:
            if o is s.Rcol or s.Rcol.isAncestorOf(o): s.reselect()
            elif o is s.Lcard: s.deselect()
        return super().eventFilter(o, e)

    def toggle(s):
        s.player.pause() if s.player.playbackState() == QMediaPlayer.PlayingState else s.player.play()

    def unload(s):
        s.player.stop(); s.player.setSource(QUrl()); s.visor.clear(); s.peek = False; s.ao.setMuted(False); s.dur = 0
        s.tl.setText("0:00 / 0:00"); s.pos.setRange(0, 0); s.loaded = None; s.cur = None; s.table.lr = -1; s.refresh()

    def load(s, r):
        if r < 0 or r >= len(s.files): return
        s.player.stop(); src, d = s.files[r]; s.loaded, s.cur = src, d
        s.fmt.setCurrentIndex(max(0, s.fmt.findData(d["cfg"]["fmt"])))
        s.mark_loaded(); s.deselect(); s.table.selectRow(r)
        s.peek = False; s.ao.setMuted(False); s.dur = 0
        if d["kind"] == "image":
            s.player.setSource(QUrl()); rd = QImageReader(src); rd.setAutoTransform(True); img = rd.read()
            if img.isNull(): s.visor.clear("Sin vista previa para este formato")
            else: s.visor.show_image(img)
        else:
            s.visor.clear("Archivo de audio · pulsa reproducir" if d["kind"] == "audio" else "")
            s.player.setSource(QUrl.fromLocalFile(src))
            if d["kind"] == "video": s.peek = True; s.ao.setMuted(True); s.player.play()
        s.refresh()

    # ---------- ajustes según formato y archivo ----------
    def refresh(s, *_):
        ext, tk, d = s.fmt.currentData(), s.tk(), s.cur or NOF
        a, v = d["a"], d["v"]
        au = (tk == "audio" and ext not in ("wav", "flac", "aiff")) or tk == "video"
        o = abr(d); rec = 192 if tk == "audio" else 128
        fill(s.abr, [(f"Original ({o} kbps)" if o else "Original", None)] + [(f"{k} kbps" + (" (Recomendado)" if k == rec else ""), k)
                                                                        for k in (64, 96, 128, 192, 256, 320)], au)
        sr0 = int(a["sample_rate"]) if a and a.get("sample_rate") else 0; rs = 44100 if tk == "audio" else 48000
        fill(s.sr, [(f"Original ({sr0} Hz)" if sr0 else "Original", None)] + [(f"{k} Hz" + (" (Recomendado)" if k == rs else ""), k)
                                                                           for k in (48000, 44100, 32000, 22050, 16000)],
             tk in ("audio", "video") and ext != "opus")
        c0 = a.get("channels") if a else 0
        fill(s.ch, [(f"Original ({c0} canal{'' if c0 == 1 else 'es'})" if c0 else "Original", None), ("Mono", 1), ("Estéreo (Recomendado)", 2)], tk in ("audio", "video"))
        fill(s.vcodec, [(CN[c] + (" (Recomendado)" if i == 0 else ""), c) for i, c in enumerate(VC[ext][0] if tk == "video" else [])], tk == "video")
        ri = []
        if tk in ("video", "image"):
            ri = [(f'Original ({v["width"]}x{v["height"]})' if v else "Original", None)] + \
                 [(f"{h}p" + (" (Recomendado)" if h == 1080 else ""), h) for h in (2160, 1440, 1080, 720, 480)]
        fill(s.res, ri)
        f0 = fps(v) if v else 0
        fill(s.fps, [(f"Original ({f0:g} fps)" if f0 else "Original", None)] + [(f"{k} fps" + (" (Recomendado)" if k == 30 else ""), k)
                                                                              for k in (24, 25, 30, 50, 60)], tk == "video")
        if tk == "video":
            b = vbr(d); qi = [(f"Original (≈{b} kbps)" if b else "Original", None), ("Alta", 18), ("Equilibrada (Recomendado)", 23), ("Baja", 28)]
        elif tk == "image":
            qi = [("Máxima (Original)", None), ("Alta", 95), ("Media (Recomendado)", 85), ("Baja", 60)]
        else: qi = []
        fill(s.q, qi, tk == "video" or ext in ("jpg", "webp"))
        ok = au or tk == "image"; s.size_on.setEnabled(ok)
        s.hint2.setText("" if ok else "WAV, FLAC y AIFF no tienen compresión ajustable.")
        off = [cb for cb in (s.vcodec, s.q, s.res, s.fps, s.abr, s.sr, s.ch) if not cb.isEnabled()]
        s.hint1.setText(f"Las opciones en gris no se aplican a {ext.upper()}." if off else "")
        s.apply_cfg()

    # ---------- conversión ----------
    def aargs(s, d, codec, size=0, vid=False):
        r = ["-c:a", codec]; k = d["cfg"]
        if not (codec.startswith("pcm") or codec == "flac"):
            br = k["abr"] or abr(d) or (128 if vid else 192)
            if size and not vid and d["dur"]: br = int(size * 8192 * .95 / d["dur"])
            r += ["-b:a", f"{max(32, min(br, CAP.get(codec, 320)))}k"]
        if k["sr"] and codec != "libopus": r += ["-ar", str(k["sr"])]
        if k["ch"]: r += ["-ac", str(k["ch"])]
        return r

    @staticmethod
    def vcod(k):
        l = VC.get(k["fmt"], ([],))[0]
        return k["vcodec"] if k["vcodec"] in l else (l[0] if l else None)

    def cmd(s, d, src, out, gpu, qs=None, sc=1.0):
        k = d["cfg"]; ext = k["fmt"]; tk = kind_ext(ext)
        c = [FF, "-y", "-hide_banner", "-loglevel", "error", "-progress", "pipe:1", "-nostats", "-i", src]
        if k["strip"]: c += ["-map_metadata", "-1"]
        size = k["mb"] * UN[k["unit"]] if k["size_on"] and size_ok(k) else 0
        h = k["res"]; vf = [f"scale=-2:{h}"] if h else []
        if tk == "audio":
            c += ["-vn", "-map", "0:a:0"] + s.aargs(d, ACODEC[ext], size)
            vf = []
        elif tk == "image":
            c += ["-an", "-frames:v", "1"]; q = qs if qs else k["q"]
            if ext == "jpg": c += ["-q:v", str(max(2, min(31, round(2 + (95 - (q or 95)) * 29 / 95))))]
            elif ext == "webp": c += ["-quality", str(q or 100)]
            if sc < 1: vf = vf + [f"scale=iw*{sc}:-2"]
        else:
            vc = s.vcod(k); q = k["q"]; g = gpu and vc in GPU
            c += ["-map", "0:v:0", "-map", "0:a?", "-c:v", GPU[vc] if g else ENC[vc], "-pix_fmt", "yuv420p"]
            if size and d["dur"]: c += ["-b:v", f'{max(100, int(size * 8192 * .95 / d["dur"]) - 128)}k']
            elif q is None: c += ["-b:v", f"{vbr(d) or 4000}k"]
            elif vc in ("h264", "h265"): c += ["-rc", "vbr", "-cq", str(q), "-b:v", "0"] if g else ["-crf", str(q)]
            elif vc == "vp9": c += ["-crf", str(q + 7), "-b:v", "0"]
            else: c += ["-qscale:v", str(max(2, (q - 14) // 2))]
            if vc == "h265" and ext in ("mp4", "mov", "m4v"): c += ["-tag:v", "hvc1"]
            if k["fps"]: c += ["-r", str(k["fps"])]
            c += s.aargs(d, VC[ext][1], size, True)
        if vf: c += ["-vf", ",".join(vf)]
        return c + [out]

    def convert(s):
        if not s.files or s.running: return
        jobs = []; s.used = set(); s.pend = {}
        todo = range(len(s.files)) if s.all_b.isChecked() else [s.lrow()]  # sin la casilla, solo el archivo abierto
        for row, (src, d) in enumerate(s.files):
            if row not in todo: continue
            k = d["cfg"]; ext = k["fmt"]; tk = kind_ext(ext); s.detail.pop(row, None)
            if s.nc(d):
                s.setps(row, on=True, v=100, st="err", t="No compatible", nc=True, g=s.gfmt)
                s.detail[row] = f"Este archivo no se puede convertir a {s.gfmt.upper()}, así que no se ha tocado."; continue
            s.setps(row, on=True, v=0, st="", t="En cola")
            if not compat(d["kind"], tk):
                s.setps(row, v=100, st="err", t="No compatible"); s.detail[row] = f"Este archivo no se puede convertir a {ext.upper()}."; continue
            out = s.outpath(src, ext); cmds = []; s.pend[row] = out
            if s.gpu.isChecked() and tk == "video" and s.vcod(k) in GPU: cmds.append(s.cmd(d, src, out, True))
            fit = None
            if tk == "image" and k["size_on"] and size_ok(k):
                lim = int(k["mb"] * UN[k["unit"]] * 1048576)
                atts = ([(q, 1.0) for q in (95, 85, 75, 65, 55, 45, 35, 25)] + [(25, f) for f in (.85, .7, .55, .45, .35, .25, .18, .12, .08)]
                        if ext in ("jpg", "webp") else [(None, f) for f in (1.0, .9, .8, .7, .6, .5, .4, .3, .22, .15, .1, .07)])
                fit = (lambda a, d=d, src=src, out=out: s.cmd(d, src, out, False, a[0], a[1]), atts, out, lim)
            cmds.append(s.cmd(d, src, out, False)); jobs.append((row, cmds, d["dur"], fit))
        if not jobs: s.st.setText("Ningún archivo se puede convertir al formato elegido (clic derecho › Ver detalle)"); return
        s.worker = Worker(jobs); s.worker.prog.connect(lambda r, p: s.setps(r, v=p, t=f"{p} %")); s.worker.tot.connect(lambda v: (s.tot.setValue(v), s.st.setText(f"Convirtiendo… {v} %")))
        s.worker.done.connect(s.on_done); s.worker.finished.connect(s.finish)
        s.running = True; s.rt.stop(); s.tot.setValue(0); s.busy(True); s.st.setText("Convirtiendo…"); s.worker.start()

    def on_done(s, row, ok, msg):
        if ok and row in s.pend and row < len(s.files): s.files[row][1]["out"] = s.pend[row]; s.targets()
        if ok and msg == "LIMITE":
            s.setps(row, v=100, st="warn", t="Tamaño mínimo"); s.detail[row] = "No se pudo llegar al tamaño pedido: el archivo se ha guardado lo más pequeño posible."
        elif msg == "Cancelado": s.setps(row, v=0, st="", t="Cancelado")
        elif ok: s.setps(row, v=100, st="ok", t="Listo")
        else:
            s.setps(row, v=100, st="err", t="Error")
            s.detail[row] = f"No se pudo convertir este archivo.\n\nMotivo (FFmpeg): {msg}\n\nEl registro completo está en %LOCALAPPDATA%\\Conversor\\errores.log"

    def busy(s, on):
        for w in (s.add_b, s.del_b, s.panel, s.all_b, s.go): w.setEnabled(not on)
        s.cancel.setEnabled(on)

    def finish(s):
        s.running = False; s.busy(False); stopped = s.worker.stopped
        n = sum(1 for p in s.table.ps if p["st"] in ("err", "warn"))
        s.st.setText("Cancelado" if stopped else "Conversión terminada" + (f" · {n} con aviso (clic derecho › Ver detalle)" if n else "")); s.rt.start(15000)
        if not stopped and s.snd.isChecked(): s.ding.play()

    def closeEvent(s, e):
        if s.worker and s.running: s.worker.stop(); s.worker.wait(3000)
        s.player.stop(); e.accept()


def enviar(msg):
    so = QLocalSocket(); so.connectToServer(SRV)
    if not so.waitForConnected(800): return False
    try:
        import ctypes; ctypes.windll.user32.AllowSetForegroundWindow(-1)
    except Exception: pass
    so.write(json.dumps(msg).encode("utf-8")); so.flush(); so.waitForBytesWritten(1500); so.disconnectFromServer()
    if so.state() != QLocalSocket.UnconnectedState: so.waitForDisconnected(1000)
    return True


def main():
    args = sys.argv[1:]
    if "--comprobar-ffmpeg" in args: sys.exit(0 if FF and FP else 1)
    salir = "--salir" in args
    files = [str(Path(x).resolve()) for x in args if not x.startswith("--") and os.path.isfile(x)]
    try:
        import ctypes; ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APPID)
    except Exception: pass
    sys.excepthook = lambda t, v, tb: logging.error("Error no controlado", exc_info=(t, v, tb))
    app = QApplication(sys.argv); app.setStyle("Fusion")
    fnt = QFont(); fnt.setFamilies(["Segoe UI Variable Text", "Segoe UI"]); fnt.setPixelSize(13); app.setFont(fnt)
    if enviar({"cmd": "salir" if salir else "mostrar", "files": files}) or salir: sys.exit(0)
    QLocalServer.removeServer(SRV); srv = QLocalServer(); srv.listen(SRV)
    ico = Path(__file__).with_name("conversor.ico")
    if ico.exists(): app.setWindowIcon(QIcon(str(ico)))
    w = Win(); app.installEventFilter(w); srv.newConnection.connect(lambda: w.ipc(srv)); w.show(); w.identity(); w.add(files)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()

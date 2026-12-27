import os
import sys
import json
import time
import ctypes
import threading
import shutil
import queue
import subprocess
import webbrowser
import winsound
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from pathlib import Path
import tkinter as tk
from tkinter import filedialog
import requests
import psutil
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageTk

def resource_path(relative_path):
    base_path = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base_path, relative_path)

CFX_CODE = "mlr53a"
SERVER_IP = "play.familyrp.es"
DISCORD_URL = "https://discord.com/invite/usSBQNQrBT"
X_URL = "https://x.com/FamilyRPES"
VERSION = "v4.3.1"

FONDO_PATH = resource_path("fondo.png")
LOGO_PATH = resource_path("logo.png")
ICONO_PATH = resource_path("icono.ico")
SOUND_BEFORE_PATH = resource_path("mixkit-software-interface-start-2574.wav")
SOUND_RESTART_PATH = resource_path("mixkit-software-interface-back-2575.wav")
CONFIG_PATH = Path(os.path.dirname(os.path.abspath(sys.argv[0]))) / "config.json"

FIVEM_DIR = Path(os.environ.get("LOCALAPPDATA", "")) / "FiveM"
RUTA_AUTO = FIVEM_DIR / "FiveM.exe"
LOGS_DIR = FIVEM_DIR / "FiveM.app" / "logs"

REINICIOS_HORAS_ES = (4, 12, 20)
AVISOS_MINUTOS = (30, 15, 10, 5, 4, 3, 2, 1)

W, H, S = 860, 510, 4
NOCHE = (13, 14, 18)
TEXTO_CREMA = "#F8FAFC"
VERDE_ONLINE = "#4ADE80"
AMBAR_WARN = "#FBBF24"

PAISES_ES = {
    "Morocco": "Marruecos",
    "Maroc": "Marruecos",
    "Spain": "España",
    "España": "España",
    "France": "Francia",
    "Mexico": "México",
    "Argentina": "Argentina",
    "Colombia": "Colombia",
    "Chile": "Chile",
    "Peru": "Perú",
    "United States": "Estados Unidos",
    "Germany": "Alemania",
    "United Kingdom": "Reino Unido",
    "Italy": "Italia",
    "Portugal": "Portugal",
}

def obtener_pais_windows():
    try:
        tz_name = str(datetime.now().astimezone().tzinfo)
        if any(k in tz_name for k in ("Casablanca", "Morocco", "Marruecos", "WET")):
            return "Marruecos"
        if any(k in tz_name for k in ("Madrid", "CET", "CEST")):
            return "España"
    except Exception:
        pass
    try:
        buf = ctypes.create_unicode_buffer(85)
        if ctypes.windll.kernel32.GetLocaleInfoEx(None, 0x00001002, buf, 85) > 0:
            pais = buf.value.strip()
            if pais:
                return PAISES_ES.get(pais, pais)
    except Exception:
        pass
    return "Marruecos"

def cargar_fuente_pil(nombre_ttf, fallback_win, tamano):
    ruta_local = resource_path(nombre_ttf)
    try:
        if os.path.exists(ruta_local):
            return ImageFont.truetype(ruta_local, tamano)
        return ImageFont.truetype(fallback_win, tamano)
    except Exception:
        return ImageFont.load_default()

def registrar_fuentes():
    fuentes = (
        "Unbounded-508.ttf",
        "Unbounded-Medium.ttf",
        "Unbounded-SemiBold.ttf",
        "PlusJakartaSans-Regular.ttf",
        "PlusJakartaSans-SemiBold.ttf",
    )
    for nombre in fuentes:
        ruta = resource_path(nombre)
        if os.path.exists(ruta) and hasattr(ctypes, "windll"):
            ctypes.windll.gdi32.AddFontResourceExW(ruta, 0x10, 0)

def limpiar_cache(carpeta_fivem):
    data = Path(carpeta_fivem) / "FiveM.app" / "data"
    borrados = fallos = 0
    for nombre in ("cache", "server-cache", "server-cache-priv"):
        carpeta = data / nombre
        if not carpeta.is_dir():
            continue
        for item in carpeta.iterdir():
            if nombre == "cache" and item.name.lower() == "game":
                continue
            try:
                if item.is_dir():
                    shutil.rmtree(item)
                else:
                    item.unlink()
                borrados += 1
            except OSError:
                fallos += 1
    return borrados, fallos

def ya_abierto():
    if not hasattr(ctypes, "WinDLL"):
        return False
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateMutexW(None, False, "FamilyRPLauncher")
    if ctypes.get_last_error() != 183:
        return False
    hwnd = ctypes.windll.user32.FindWindowW(None, "FamilyRP Launcher")
    if hwnd:
        ctypes.windll.user32.ShowWindow(hwnd, 9)
        ctypes.windll.user32.SetForegroundWindow(hwnd)
    return True

def mascara(size, r):
    m = Image.new("L", (size[0] * S, size[1] * S), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, m.width - 1, m.height - 1), r * S, fill=255)
    return m.resize(size, Image.Resampling.LANCZOS)

def cargar_logo_circular(ruta, diametro=32):
    if not os.path.exists(ruta):
        return None
    try:
        im = Image.open(ruta).convert("RGBA")
        lado = diametro * S
        im = im.resize((lado, lado), Image.Resampling.LANCZOS)
        mask = Image.new("L", (lado, lado), 0)
        ImageDraw.Draw(mask).ellipse((2, 2, lado - 3, lado - 3), fill=255)
        out = Image.new("RGBA", (lado, lado), (0, 0, 0, 0))
        out.paste(im, (0, 0), mask)
        return ImageTk.PhotoImage(out.resize((diametro, diametro), Image.Resampling.LANCZOS))
    except Exception:
        return None

def degradado(img, y, alto, a0, a1):
    g = Image.new("L", (1, alto))
    g.putdata([int(a0 + (a1 - a0) * i / (alto - 1)) for i in range(alto)])
    capa = Image.new("RGBA", (img.width, alto), NOCHE)
    capa.putalpha(g.resize((img.width, alto)))
    img.alpha_composite(capa, (0, y))

def cristal(img, box, r=20, border_px=2.2):
    x0, y0, x1, y1 = box
    size = (x1 - x0, y1 - y0)
    sombra = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sombra).rounded_rectangle((x0, y0 + 8, x1, y1 + 8), r, fill=(0, 0, 0, 175))
    img.alpha_composite(sombra.filter(ImageFilter.GaussianBlur(14)))

    panel = img.crop(box).filter(ImageFilter.GaussianBlur(16))
    panel = Image.alpha_composite(panel, Image.new("RGBA", size, NOCHE + (170,)))

    borde = Image.new("RGBA", (size[0] * S, size[1] * S), (0, 0, 0, 0))
    ImageDraw.Draw(borde).rounded_rectangle(
        (0, 0, borde.width - 1, borde.height - 1),
        r * S,
        outline=(255, 195, 230, 130),
        width=int(S * border_px)
    )
    panel.alpha_composite(borde.resize(size, Image.Resampling.LANCZOS))
    img.paste(panel, (x0, y0), mascara(size, r))

def crear_boton_gradiente(texto, c0, c1, size=(215, 52), radius=14, font_size=17, draw_play=True):
    w, h = size
    g = Image.new("RGB", (w, 1))
    g.putdata([tuple(int(a + (b - a) * x / (w - 1)) for a, b in zip(c0, c1)) for x in range(w)])
    img = g.resize(size).convert("RGBA")

    hi = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0))
    draw = ImageDraw.Draw(hi)
    fuente = cargar_fuente_pil("Unbounded-508.ttf", "segoeuib.ttf", font_size * S)

    if draw_play:
        bbox = draw.textbbox((0, 0), texto, font=fuente)
        tw = bbox[2] - bbox[0]
        tri_w = int(12 * S)
        tri_h = int(14 * S)
        gap = int(10 * S)
        total_w = tri_w + gap + tw
        start_x = (w * S - total_w) // 2
        cy = (h * S) // 2

        tri = [
            (start_x, cy - tri_h // 2),
            (start_x, cy + tri_h // 2),
            (start_x + tri_w, cy)
        ]
        draw.polygon(tri, fill=NOCHE)
        draw.text((start_x + tri_w + gap, cy), texto, font=fuente, fill=NOCHE, anchor="lm")
    else:
        draw.text(((w * S) // 2, (h * S) // 2), texto, font=fuente, fill=NOCHE, anchor="mm")

    hi_small = hi.resize(size, Image.Resampling.LANCZOS)
    img.alpha_composite(hi_small)
    img.putalpha(mascara(size, radius))
    return ImageTk.PhotoImage(img)

def crear_pildora_img(size, fill_rgba, border_rgba, radius=15, border_px=2.0):
    w, h = size
    img = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0))
    ImageDraw.Draw(img).rounded_rectangle(
        (0, 0, img.width - 1, img.height - 1),
        radius * S,
        fill=fill_rgba,
        outline=border_rgba,
        width=int(S * border_px)
    )
    return ImageTk.PhotoImage(img.resize(size, Image.Resampling.LANCZOS))

class FamilyRPLauncher:
    def __init__(self):
        registrar_fuentes()
        self.root = tk.Tk()
        self.root.title("FamilyRP Launcher")
        self.root.geometry(f"{W}x{H}")
        self.root.overrideredirect(True)
        self.root.configure(bg="#0D0E12")
        try:
            if os.path.exists(ICONO_PATH):
                self.root.iconbitmap(ICONO_PATH)
        except Exception:
            pass

        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        self.root.geometry(f"{W}x{H}+{(sw - W) // 2}+{(sh - H) // 2}")

        self.config = self._cargar_config()
        self.auto_close = self.config.get("auto_close", True)
        self.avisos_reinicio = self.config.get("avisos_reinicio", True)
        self.silenciado = self.config.get("silenciado", False)
        self.volumen = int(self.config.get("volumen", 80))
        ruta_guardada = self.config.get("fivem_path", "")
        self.fivem_exe = Path(ruta_guardada) if ruta_guardada else RUTA_AUTO

        self.pais_local = obtener_pais_windows()
        self.tab_actual = "inicio"
        self.home_items = []
        self.restarts_items = []
        self.ui_refs = []

        self.avisar_hueco = False
        self.estaba_lleno = False
        self.entrar_tras_reinicio = False
        self.esperando_reconexion = False
        self.servidor_cayo = False
        self.cancelar_autologin = False
        self.avisos_disparados = set()

        self.confirmar_cache = False
        self.last_error = None
        self.status_error = None
        self.ui_queue = queue.Queue()
        self.is_launching = False
        self.settings_visible = False
        self.settings_items = []
        self._drag = None
        self.tray_icon = None

        self.font_logo_main = ("Unbounded", 14)
        self.font_logo_rp = ("Unbounded", 10)
        self.font_nav = ("Plus Jakarta Sans SemiBold", 9)
        self.font_ui_bold = ("Plus Jakarta Sans SemiBold", 10)
        self.font_ui = ("Plus Jakarta Sans", 9)
        self.font_timer = ("Unbounded", 32)

        self.root.protocol("WM_DELETE_WINDOW", self._salir)
        self._configurar_ventana_windows()
        self._construir_interfaz()
        self._procesar_ui()
        self._bucle_reinicios()

        threading.Thread(target=self._actualizar_estado_servidor, daemon=True).start()

    def _ui(self, funcion):
        self.ui_queue.put(funcion)

    def _texto(self, item, **opciones):
        self._ui(lambda: self.cv.itemconfig(item, **opciones))

    def _procesar_ui(self):
        self.root.after(200, self._procesar_ui)
        while not self.ui_queue.empty():
            funcion = self.ui_queue.get()
            funcion()

    def _cargar_config(self):
        try:
            if CONFIG_PATH.exists():
                return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        except Exception:
            pass
        return {
            "auto_close": True,
            "fivem_path": "",
            "avisos_reinicio": True,
            "silenciado": False,
            "volumen": 80
        }

    def _guardar_config(self):
        try:
            ruta_str = "" if self.fivem_exe == RUTA_AUTO else str(self.fivem_exe)
            data = {
                "auto_close": self.auto_close,
                "fivem_path": ruta_str,
                "avisos_reinicio": self.avisos_reinicio,
                "silenciado": self.silenciado,
                "volumen": self.volumen
            }
            CONFIG_PATH.write_text(json.dumps(data, indent=2), encoding="utf-8")
        except Exception:
            pass

    def _reproducir_sonido(self, wav_path, forzar=False):
        if self.silenciado and not forzar:
            return
        if not os.path.exists(wav_path):
            return
        try:
            if hasattr(ctypes, "windll") and self.volumen < 100:
                vol_word = int((self.volumen / 100.0) * 0xFFFF)
                vol_both = (vol_word << 16) | vol_word
                ctypes.windll.winmm.waveOutSetVolume(0, vol_both)
            winsound.PlaySound(wav_path, winsound.SND_FILENAME | winsound.SND_ASYNC)
        except Exception:
            pass

    def _configurar_ventana_windows(self):
        self.root.update_idletasks()
        try:
            hwnd = ctypes.windll.user32.GetParent(self.root.winfo_id())
            style = ctypes.windll.user32.GetWindowLongW(hwnd, -20)
            style = (style & ~0x00000080) | 0x00040000
            ctypes.windll.user32.SetWindowLongW(hwnd, -20, style)
            ctypes.windll.dwmapi.DwmSetWindowAttribute(
                hwnd, 33, ctypes.byref(ctypes.c_int(2)), ctypes.sizeof(ctypes.c_int)
            )
            self.root.withdraw()
            self.root.after(10, self.root.deiconify)
        except Exception:
            pass

    def _construir_interfaz(self):
        self.cv = tk.Canvas(self.root, width=W, height=H, highlightthickness=0, bd=0, bg="#0D0E12")
        self.cv.place(x=0, y=0)

        if os.path.exists(FONDO_PATH):
            fondo = Image.open(FONDO_PATH).convert("RGBA").resize((W, H), Image.Resampling.LANCZOS)
        else:
            fondo = Image.new("RGBA", (W, H), NOCHE + (255,))

        degradado(fondo, 0, 95, 225, 0)
        degradado(fondo, H - 135, 135, 0, 185)
        cristal(fondo, (135, 416, 840, 494), r=20, border_px=2.4)

        self.bg_tk = ImageTk.PhotoImage(fondo)
        self.cv.create_image(0, 0, image=self.bg_tk, anchor="nw")

        # Logo circular + FAMILY RP bien proporcionado
        self.logo_tk = cargar_logo_circular(LOGO_PATH, diametro=32)
        if self.logo_tk:
            self.cv.create_image(24, 14, image=self.logo_tk, anchor="nw")
            text_x = 64
        else:
            text_x = 26

        logo = self.cv.create_text(text_x, 30, text="FAMILY", fill=TEXTO_CREMA, font=self.font_logo_main, anchor="w")
        bbox_logo = self.cv.bbox(logo)
        rp_item = self.cv.create_text(bbox_logo[2] + 5, 30, text="RP", fill="#FF8A1F", font=self.font_logo_rp, anchor="w")
        bbox_rp = self.cv.bbox(rp_item)

        # Píldora de estado con borde más grueso y moderno
        pill_x = bbox_rp[2] + 18
        self.pill_img = crear_pildora_img((176, 30), (13, 14, 18, 195), (255, 255, 255, 195), radius=15, border_px=2.2)
        self.cv.create_image(pill_x, 15, image=self.pill_img, anchor="nw")
        self.players_item = self.cv.create_text(
            pill_x + 88, 30, text="●  COMPROBANDO...", fill=VERDE_ONLINE, font=("Plus Jakarta Sans SemiBold", 8), anchor="center"
        )

        # Botón Avisarme cuando esté lleno
        self.hueco_item = self._crear_link_superior(pill_x + 188, 30, "Avisarme", self._toggle_hueco, font_override=self.font_nav)
        self.cv.itemconfig(self.hueco_item, anchor="w", state="hidden")

        # Barra de navegación unificada
        self.tab_inicio_item = self._crear_link_superior(488, 30, "Inicio", lambda: self._cambiar_tab("inicio"), font_override=self.font_nav)
        self.tab_reinicios_item = self._crear_link_superior(545, 30, "Reinicios", lambda: self._cambiar_tab("reinicios"), font_override=self.font_nav)
        self.cv.itemconfig(self.tab_inicio_item, fill="#FF8A1F")

        self._crear_link_superior(615, 30, "Normativa", lambda: webbrowser.open("https://" + "normativa.familyrp.es"), font_override=self.font_nav)
        self._crear_link_superior(670, 30, "Web", lambda: webbrowser.open("https://" + "familyrp.es"), font_override=self.font_nav)
        self._crear_link_superior(718, 30, "Discord", lambda: webbrowser.open(DISCORD_URL), font_override=self.font_nav)
        self._crear_link_superior(756, 30, "X", lambda: webbrowser.open(X_URL), font_override=self.font_nav)

        # Controles de ventana a la derecha
        self.gear_item = self._crear_link_superior(786, 30, "⚙", self._toggle_settings, font_override=("Segoe UI", 13))
        self._crear_link_superior(813, 30, "—", self._minimizar_bandeja, font_override=("Segoe UI", 12))
        self._crear_link_superior(839, 30, "✕", self._salir, font_override=("Segoe UI", 13), hover_color="#FF5E3A")

        # ==========================================
        # VISTA 1: INICIO (Muelle inferior)
        # ==========================================
        self.status_item = self.cv.create_text(
            162, 443, text="Listo para entrar", fill=TEXTO_CREMA, font=("Plus Jakarta Sans SemiBold", 13), anchor="w"
        )
        self.substatus_item = self.cv.create_text(
            162, 467, text=SERVER_IP, fill="#94A3B8", font=self.font_ui, anchor="w"
        )

        self.btn_normal = crear_boton_gradiente("Conectar", (255, 138, 31), (255, 94, 58), size=(215, 52), draw_play=True)
        self.btn_hover = crear_boton_gradiente("Conectar", (255, 168, 65), (255, 118, 82), size=(215, 52), draw_play=True)
        self.btn_busy = crear_boton_gradiente("Iniciando...", (100, 105, 115), (80, 85, 95), size=(215, 52), draw_play=False)

        self.btn_item = self.cv.create_image(608, 429, image=self.btn_normal, anchor="nw")
        self.cv.tag_bind(self.btn_item, "<Enter>", self._on_btn_enter)
        self.cv.tag_bind(self.btn_item, "<Leave>", self._on_btn_leave)
        self.cv.tag_bind(self.btn_item, "<Button-1>", self._iniciar_conexion)

        self.home_items.extend([self.status_item, self.substatus_item, self.btn_item])

        # ==========================================
        # VISTA 2: PESTAÑA REINICIOS
        # ==========================================
        self._construir_vista_reinicios()
        self._construir_panel_ajustes()

        self.cv.bind("<Button-1>", self._pulsar_ventana)
        self.cv.bind("<B1-Motion>", self._mover_ventana)

    def _crear_boton_redondeado(self, x, y, w, h, texto, comando, lista_grupo, accent=False):
        fill_n = (36, 38, 48, 245) if accent else (24, 26, 33, 245)
        fill_h = (52, 55, 68, 255) if accent else (36, 39, 49, 255)
        border = (255, 138, 31, 230) if accent else (255, 255, 255, 55)

        img_n = crear_pildora_img((w, h), fill_n, border, radius=10, border_px=2.0)
        img_h = crear_pildora_img((w, h), fill_h, border, radius=10, border_px=2.0)
        self.ui_refs.extend([img_n, img_h])

        bg_item = self.cv.create_image(x, y, image=img_n, anchor="nw", state="hidden")
        lbl_item = self.cv.create_text(
            x + w // 2, y + h // 2, text=texto, fill=TEXTO_CREMA, font=("Plus Jakarta Sans SemiBold", 8), state="hidden"
        )
        lista_grupo.extend([bg_item, lbl_item])

        for tag in (bg_item, lbl_item):
            self.cv.tag_bind(tag, "<Enter>", lambda e, b=bg_item, ih=img_h: (self.cv.itemconfig(b, image=ih), self.cv.config(cursor="hand2")))
            self.cv.tag_bind(tag, "<Leave>", lambda e, b=bg_item, inorm=img_n: (self.cv.itemconfig(b, image=inorm), self.cv.config(cursor="")))
            self.cv.tag_bind(tag, "<Button-1>", lambda e: comando())
        return lbl_item

    def _crear_checkbox_redondeado(self, x, y, marcado, texto, comando, lista_grupo):
        img_on = crear_pildora_img((17, 17), (255, 138, 31, 255), (255, 175, 75, 255), radius=5, border_px=2.0)
        img_off = crear_pildora_img((17, 17), (13, 14, 18, 255), (255, 138, 31, 235), radius=5, border_px=2.0)
        self.ui_refs.extend([img_on, img_off])

        box = self.cv.create_image(x, y, image=img_on if marcado else img_off, anchor="nw", state="hidden")
        mark = self.cv.create_text(
            x + 8, y + 8, text="✓", fill="#0D0E12", font=("Plus Jakarta Sans SemiBold", 9), state="hidden"
        )
        lbl = self.cv.create_text(
            x + 25, y + 8, text=texto, fill=TEXTO_CREMA, font=self.font_ui, anchor="w", state="hidden"
        )
        lista_grupo.extend([box, mark, lbl])
        for tag in (box, mark, lbl):
            self.cv.tag_bind(tag, "<Button-1>", comando)
            self.cv.tag_bind(tag, "<Enter>", lambda e: self.cv.config(cursor="hand2"))
            self.cv.tag_bind(tag, "<Leave>", lambda e: self.cv.config(cursor=""))
        return box, mark, img_on, img_off

    def _construir_vista_reinicios(self):
        rx, ry, rw, rh = 190, 96, 480, 300
        self.restarts_card_bg = crear_pildora_img((rw, rh), (13, 14, 18, 235), (255, 255, 255, 210), radius=22, border_px=2.4)
        bg = self.cv.create_image(rx, ry, image=self.restarts_card_bg, anchor="nw", state="hidden")
        self.restarts_items.append(bg)

        cx = rx + rw // 2
        t_head = self.cv.create_text(
            cx, ry + 26, text="PRÓXIMO REINICIO PROGRAMADO", fill="#94A3B8", font=("Plus Jakarta Sans SemiBold", 9), anchor="center", state="hidden"
        )
        self.countdown_item = self.cv.create_text(
            cx, ry + 66, text="00:00:00", fill=TEXTO_CREMA, font=self.font_timer, anchor="center", state="hidden"
        )
        self.local_time_item = self.cv.create_text(
            cx, ry + 104, text=f"A LAS 11:00  •  HORA LOCAL DE {self.pais_local.upper()}",
            fill="#FF8A1F", font=("Plus Jakarta Sans SemiBold", 9), anchor="center", state="hidden"
        )
        self.schedules_item = self.cv.create_text(
            cx, ry + 126, text="HORARIOS DIARIOS:  03:00  •  11:00  •  19:00",
            fill="#94A3B8", font=("Plus Jakarta Sans", 8), anchor="center", state="hidden"
        )
        sep = self.cv.create_line(rx + 36, ry + 146, rx + rw - 36, ry + 146, fill="#262934", width=2, state="hidden")
        self.restarts_items.extend([t_head, self.countdown_item, self.local_time_item, self.schedules_item, sep])

        (
            self.chk_aviso_box,
            self.chk_aviso_mark,
            self.chk_aviso_on,
            self.chk_aviso_off,
        ) = self._crear_checkbox_redondeado(
            rx + 42, ry + 161, self.avisos_reinicio,
            "Avisos sonoros (30, 15, 10, 5, 4, 3, 2, 1 min y reinicio)",
            self._toggle_avisos_reinicio, self.restarts_items
        )

        (
            self.chk_autojoin_box,
            self.chk_autojoin_mark,
            self.chk_autojoin_on,
            self.chk_autojoin_off,
        ) = self._crear_checkbox_redondeado(
            rx + 42, ry + 189, False,
            "Entrar tras este reinicio (1 sola vez)",
            self._toggle_autojoin_reinicio, self.restarts_items
        )

        self.mute_btn_lbl = self._crear_boton_redondeado(
            rx + 42, ry + 224, 96, 28,
            "Silenciado" if self.silenciado else "Silenciar",
            self._toggle_silencio, self.restarts_items
        )
        self._crear_boton_redondeado(rx + 146, ry + 224, 28, 28, "−", lambda: self._cambiar_volumen(-10), self.restarts_items)
        self.vol_txt_item = self.cv.create_text(
            rx + 198, ry + 238, text=f"{self.volumen}%", fill=TEXTO_CREMA, font=("Plus Jakarta Sans SemiBold", 9), anchor="center", state="hidden"
        )
        self.restarts_items.append(self.vol_txt_item)
        self._crear_boton_redondeado(rx + 222, ry + 224, 28, 28, "+", lambda: self._cambiar_volumen(10), self.restarts_items)
        self._crear_boton_redondeado(
            rx + 260, ry + 224, 178, 28, "Probar sonido",
            lambda: self._reproducir_sonido(SOUND_BEFORE_PATH, forzar=True), self.restarts_items, accent=True
        )

        self.autologin_status_item = self.cv.create_text(
            rx + 42, ry + 272, text="", fill=VERDE_ONLINE, font=("Plus Jakarta Sans SemiBold", 9), anchor="w", state="hidden"
        )
        self.restarts_items.append(self.autologin_status_item)

        cancel_img = crear_pildora_img((82, 24), (75, 29, 63, 245), (255, 94, 58, 230), radius=8, border_px=2.0)
        self.ui_refs.append(cancel_img)
        self.cancel_rect = self.cv.create_image(rx + rw - 124, ry + 260, image=cancel_img, anchor="nw", state="hidden")
        self.cancel_lbl = self.cv.create_text(
            rx + rw - 83, ry + 272, text="Cancelar", fill=TEXTO_CREMA, font=("Plus Jakarta Sans SemiBold", 8), state="hidden"
        )
        for tag in (self.cancel_rect, self.cancel_lbl):
            self.cv.tag_bind(tag, "<Button-1>", self._cancelar_reconexion)
            self.cv.tag_bind(tag, "<Enter>", lambda e: self.cv.config(cursor="hand2"))
            self.cv.tag_bind(tag, "<Leave>", lambda e: self.cv.config(cursor=""))

    def _cambiar_tab(self, tab):
        if self.settings_visible:
            self._toggle_settings()
        self.tab_actual = tab
        if tab == "inicio":
            self.cv.itemconfig(self.tab_inicio_item, fill="#FF8A1F")
            self.cv.itemconfig(self.tab_reinicios_item, fill=TEXTO_CREMA)
            for item in self.restarts_items:
                self.cv.itemconfig(item, state="hidden")
            self.cv.itemconfig(self.cancel_rect, state="hidden")
            self.cv.itemconfig(self.cancel_lbl, state="hidden")
        else:
            self.cv.itemconfig(self.tab_inicio_item, fill=TEXTO_CREMA)
            self.cv.itemconfig(self.tab_reinicios_item, fill="#FF8A1F")
            for item in self.restarts_items:
                self.cv.itemconfig(item, state="normal")
            if not self.avisos_reinicio:
                self.cv.itemconfig(self.chk_aviso_mark, state="hidden")
            if not self.entrar_tras_reinicio:
                self.cv.itemconfig(self.chk_autojoin_mark, state="hidden")
            if not self.esperando_reconexion:
                self.cv.itemconfig(self.cancel_rect, state="hidden")
                self.cv.itemconfig(self.cancel_lbl, state="hidden")

    def _toggle_avisos_reinicio(self, event=None):
        self.avisos_reinicio = not self.avisos_reinicio
        self._guardar_config()
        if self.avisos_reinicio:
            self.cv.itemconfig(self.chk_aviso_box, image=self.chk_aviso_on)
            self.cv.itemconfig(self.chk_aviso_mark, state="normal")
        else:
            self.cv.itemconfig(self.chk_aviso_box, image=self.chk_aviso_off)
            self.cv.itemconfig(self.chk_aviso_mark, state="hidden")

    def _toggle_autojoin_reinicio(self, event=None):
        self.entrar_tras_reinicio = not self.entrar_tras_reinicio
        if self.entrar_tras_reinicio:
            self.cancelar_autologin = False
            self.cv.itemconfig(self.chk_autojoin_box, image=self.chk_autojoin_on)
            self.cv.itemconfig(self.chk_autojoin_mark, state="normal")
            self.cv.itemconfig(self.autologin_status_item, text="Esperando al reinicio para entrar...", fill=AMBAR_WARN)
        else:
            self.esperando_reconexion = False
            self.cancelar_autologin = True
            self.cv.itemconfig(self.chk_autojoin_box, image=self.chk_autojoin_off)
            self.cv.itemconfig(self.chk_autojoin_mark, state="hidden")
            self.cv.itemconfig(self.autologin_status_item, text="")
            self.cv.itemconfig(self.cancel_rect, state="hidden")
            self.cv.itemconfig(self.cancel_lbl, state="hidden")

    def _cancelar_reconexion(self, event=None):
        self.cancelar_autologin = True
        self.entrar_tras_reinicio = False
        self.esperando_reconexion = False
        self.cv.itemconfig(self.chk_autojoin_box, image=self.chk_autojoin_off)
        self.cv.itemconfig(self.chk_autojoin_mark, state="hidden")
        self.cv.itemconfig(self.autologin_status_item, text="Entrada automática cancelada", fill="#94A3B8")
        self.cv.itemconfig(self.cancel_rect, state="hidden")
        self.cv.itemconfig(self.cancel_lbl, state="hidden")

    def _toggle_silencio(self):
        self.silenciado = not self.silenciado
        self._guardar_config()
        self.cv.itemconfig(self.mute_btn_lbl, text="Silenciado" if self.silenciado else "Silenciar")

    def _cambiar_volumen(self, delta):
        self.volumen = max(0, min(100, self.volumen + delta))
        if self.volumen > 0 and self.silenciado:
            self.silenciado = False
            self.cv.itemconfig(self.mute_btn_lbl, text="Silenciar")
        self._guardar_config()
        self.cv.itemconfig(self.vol_txt_item, text=f"{self.volumen}%")

    def _calcular_proximo_reinicio(self):
        tz_es = ZoneInfo("Europe/Madrid")
        ahora_es = datetime.now(tz_es)
        candidatos = []
        for dia_offset in (0, 1):
            fecha = ahora_es.date() + timedelta(days=dia_offset)
            for h in REINICIOS_HORAS_ES:
                dt_es = datetime(fecha.year, fecha.month, fecha.day, h, 0, 0, tzinfo=tz_es)
                if dt_es > ahora_es:
                    candidatos.append(dt_es)
        proximo_es = min(candidatos)
        restante = proximo_es - ahora_es
        proximo_local = proximo_es.astimezone()

        horarios_locales = []
        for h in REINICIOS_HORAS_ES:
            dt_ref = datetime(ahora_es.year, ahora_es.month, ahora_es.day, h, 0, 0, tzinfo=tz_es)
            horarios_locales.append(dt_ref.astimezone().strftime("%H:%M"))

        return proximo_es, proximo_local, restante, horarios_locales

    def _bucle_reinicios(self):
        try:
            proximo_es, proximo_local, restante, horarios_locales = self._calcular_proximo_reinicio()
            total_seg = int(restante.total_seconds())
            horas = total_seg // 3600
            minutos = (total_seg % 3600) // 60
            segundos = total_seg % 60

            self.cv.itemconfig(self.countdown_item, text=f"{horas:02d}:{minutos:02d}:{segundos:02d}")
            hora_local_str = proximo_local.strftime("%H:%M")
            self.cv.itemconfig(
                self.local_time_item,
                text=f"A LAS {hora_local_str}  •  HORA LOCAL DE {self.pais_local.upper()}"
            )
            self.cv.itemconfig(
                self.schedules_item,
                text="HORARIOS DIARIOS:  " + "  •  ".join(horarios_locales)
            )

            clave_base = proximo_es.strftime("%Y%m%d_%H")
            if self.avisos_reinicio:
                if total_seg == 0 and f"{clave_base}_0" not in self.avisos_disparados:
                    self.avisos_disparados.add(f"{clave_base}_0")
                    self._reproducir_sonido(SOUND_RESTART_PATH)
                    self.cv.itemconfig(self.status_item, text="¡Reinicio del servidor en curso!", fill=AMBAR_WARN)
                    if self.entrar_tras_reinicio:
                        self.esperando_reconexion = True
                        self.servidor_cayo = False
                        threading.Thread(target=self._vigilar_vuelta_reinicio, daemon=True).start()
                elif total_seg > 0 and total_seg % 60 == 0:
                    mins_exactos = total_seg // 60
                    if mins_exactos in AVISOS_MINUTOS:
                        clave = f"{clave_base}_{mins_exactos}"
                        if clave not in self.avisos_disparados:
                            self.avisos_disparados.add(clave)
                            self._reproducir_sonido(SOUND_BEFORE_PATH)
                            self.cv.itemconfig(self.status_item, text=f"Reinicio en {mins_exactos} min", fill=AMBAR_WARN)
        except Exception:
            pass
        self.root.after(1000, self._bucle_reinicios)

    def _vigilar_vuelta_reinicio(self):
        self._texto(self.autologin_status_item, text="Esperando a que el servidor reinicie...", fill=AMBAR_WARN)
        inicio = time.time()
        while self.esperando_reconexion and not self.cancelar_autologin and (time.time() - inicio < 900):
            datos = self._consultar_jugadores()
            if datos is None:
                self.servidor_cayo = True
                self._texto(self.autologin_status_item, text="Servidor reiniciando, esperando vuelta...", fill=AMBAR_WARN)
            elif self.servidor_cayo or (time.time() - inicio > 45):
                for s in range(10, 0, -1):
                    if self.cancelar_autologin:
                        return
                    self._texto(self.autologin_status_item, text=f"¡Servidor online! Entrando en {s}s...", fill=VERDE_ONLINE)
                    if self.tab_actual == "reinicios":
                        self._ui(lambda: self.cv.itemconfig(self.cancel_rect, state="normal"))
                        self._ui(lambda: self.cv.itemconfig(self.cancel_lbl, state="normal"))
                    time.sleep(1)

                if self.cancelar_autologin:
                    return

                self.esperando_reconexion = False
                self.entrar_tras_reinicio = False
                self._ui(lambda: self.cv.itemconfig(self.chk_autojoin_box, image=self.chk_autojoin_off))
                self._ui(lambda: self.cv.itemconfig(self.chk_autojoin_mark, state="hidden"))
                self._ui(lambda: self.cv.itemconfig(self.cancel_rect, state="hidden"))
                self._ui(lambda: self.cv.itemconfig(self.cancel_lbl, state="hidden"))

                if self._fivem_abierto():
                    self._texto(self.autologin_status_item, text="FiveM ya está abierto (no se relanza)", fill="#94A3B8")
                else:
                    self._texto(self.autologin_status_item, text="Conectando automáticamente...", fill=VERDE_ONLINE)
                    self._ui(self._iniciar_conexion)
                return
            time.sleep(8)

    def _construir_panel_ajustes(self):
        px, py, pw, ph = 465, 56, 370, 278
        self.panel_bg = crear_pildora_img((pw, ph), (13, 14, 18, 248), (255, 255, 255, 220), radius=18, border_px=2.4)
        bg = self.cv.create_image(px, py, image=self.panel_bg, anchor="nw", state="hidden")
        self.settings_items.append(bg)

        t1 = self.cv.create_text(px + 20, py + 22, text="AJUSTES DEL LAUNCHER", fill=TEXTO_CREMA, font=self.font_ui_bold, anchor="w", state="hidden")
        self.settings_items.append(t1)

        lbl_ruta = self.cv.create_text(px + 20, py + 48, text="Instalación de FiveM:", fill="#94A3B8", font=("Plus Jakarta Sans SemiBold", 8), anchor="w", state="hidden")
        self.ruta_val_item = self.cv.create_text(
            px + 20, py + 65, text=self._texto_ruta_corta(), fill=TEXTO_CREMA, font=("Plus Jakarta Sans", 8), anchor="w", state="hidden"
        )
        self.settings_items.extend([lbl_ruta, self.ruta_val_item])

        self._crear_boton_redondeado(px + 20, py + 82, 108, 28, "Elegir FiveM", self._elegir_fivem, self.settings_items)
        self._crear_boton_redondeado(px + 136, py + 82, 98, 28, "Automático", self._reset_fivem, self.settings_items)

        (
            self.chk_box,
            self.chk_mark,
            self.chk_on,
            self.chk_off,
        ) = self._crear_checkbox_redondeado(
            px + 20, py + 123, self.auto_close,
            "Cerrar launcher al abrir FiveM",
            self._toggle_autoclose, self.settings_items
        )

        self.diag_btn_lbl = self._crear_boton_redondeado(
            px + 20, py + 156, 162, 28, "Copiar diagnóstico", self._copiar_diagnostico, self.settings_items, accent=True
        )
        self._crear_boton_redondeado(px + 190, py + 156, 110, 28, "Abrir logs", self._abrir_logs, self.settings_items)
        self.cache_btn_lbl = self._crear_boton_redondeado(
            px + 20, py + 194, 280, 28, "Limpiar caché de FiveM", self._pedir_limpieza, self.settings_items
        )

        ver_txt = self.cv.create_text(
            px + 20, py + 250,
            text=f"FamilyRP Launcher  •  Versión {VERSION}",
            fill="#94A3B8", font=("Plus Jakarta Sans", 8), anchor="w", state="hidden"
        )
        self.settings_items.append(ver_txt)

    def _texto_ruta_corta(self):
        if self.fivem_exe == RUTA_AUTO:
            return r"Automático (%LocalAppData%\FiveM\FiveM.exe)"
        ruta = str(self.fivem_exe).replace(str(Path.home()), "~")
        return ruta if len(ruta) <= 48 else "..." + ruta[-45:]

    def _elegir_fivem(self):
        ruta = filedialog.askopenfilename(title="Seleccionar FiveM.exe", filetypes=[("FiveM", "*.exe")])
        if ruta:
            self.fivem_exe = Path(ruta)
            self._guardar_config()
            self.cv.itemconfig(self.ruta_val_item, text=self._texto_ruta_corta())

    def _reset_fivem(self):
        self.fivem_exe = RUTA_AUTO
        self._guardar_config()
        self.cv.itemconfig(self.ruta_val_item, text=self._texto_ruta_corta())

    def _abrir_logs(self):
        logs = self.fivem_exe.parent / "FiveM.app" / "logs"
        target = logs if logs.exists() else LOGS_DIR
        if target.exists():
            os.startfile(target)
        else:
            self.last_error = "Carpeta de logs no encontrada"
            self.cv.itemconfig(self.substatus_item, text="No se encontró la carpeta de logs de FiveM", fill=AMBAR_WARN)

    def _copiar_diagnostico(self):
        ruta = str(self.fivem_exe).replace(str(Path.home()), "~")
        error_txt = self.last_error if self.last_error else "ninguno"
        lineas = [
            f"FamilyRP Launcher {VERSION}",
            f"FiveM: {ruta}",
            f"Error: {error_txt}",
            f"Estado del servidor: {self.status_error or 'sin errores'}"
        ]
        texto = chr(10).join(lineas)
        self.root.clipboard_clear()
        self.root.clipboard_append(texto)
        self.cv.itemconfig(self.diag_btn_lbl, text="¡Diagnóstico copiado!")
        self.root.after(2000, lambda: self.cv.itemconfig(self.diag_btn_lbl, text="Copiar diagnóstico"))

    def _crear_link_superior(self, x, y, texto, comando, font_override=None, hover_color="#FF8A1F"):
        fnt = font_override if font_override else self.font_nav
        item = self.cv.create_text(x, y, text=texto, fill=TEXTO_CREMA, font=fnt, anchor="center")
        self.cv.tag_bind(item, "<Enter>", lambda e: (self.cv.itemconfig(item, fill=hover_color), self.cv.config(cursor="hand2")))
        def al_salir(e):
            if item == self.tab_inicio_item and self.tab_actual == "inicio":
                self.cv.itemconfig(item, fill="#FF8A1F")
            elif item == self.tab_reinicios_item and self.tab_actual == "reinicios":
                self.cv.itemconfig(item, fill="#FF8A1F")
            else:
                self.cv.itemconfig(item, fill=TEXTO_CREMA)
            self.cv.config(cursor="")
        self.cv.tag_bind(item, "<Leave>", al_salir)
        self.cv.tag_bind(item, "<Button-1>", lambda e: comando())
        return item

    def _toggle_settings(self):
        self.settings_visible = not self.settings_visible
        estado = "normal" if self.settings_visible else "hidden"
        for item in self.settings_items:
            self.cv.itemconfig(item, state=estado)
        if self.settings_visible and not self.auto_close:
            self.cv.itemconfig(self.chk_mark, state="hidden")

    def _toggle_hueco(self, event=None):
        self.avisar_hueco = not self.avisar_hueco
        texto = "✓ Te avisaré" if self.avisar_hueco else "Avisarme"
        self.cv.itemconfig(self.hueco_item, text=texto)

    def _mostrar_aviso(self, lleno):
        self.cv.itemconfig(self.hueco_item, state="normal" if lleno else "hidden")

    def _avisar(self):
        self.avisar_hueco = False
        self.cv.itemconfig(self.hueco_item, text="Avisarme")
        self.cv.itemconfig(self.status_item, text="¡Hay hueco en el servidor!", fill=VERDE_ONLINE)
        self._reproducir_sonido(SOUND_BEFORE_PATH)
        self.root.deiconify()
        self.root.lift()

    def _pedir_limpieza(self):
        if self._fivem_abierto():
            self.cv.itemconfig(self.cache_btn_lbl, text="Cierra FiveM antes de limpiar")
            self.confirmar_cache = False
        elif not self.confirmar_cache:
            self.confirmar_cache = True
            self.cv.itemconfig(self.cache_btn_lbl, text="Pulsa otra vez para confirmar")
        else:
            self.confirmar_cache = False
            self.cv.itemconfig(self.cache_btn_lbl, text="Limpiando...")
            threading.Thread(target=self._limpiar, args=(self.fivem_exe.parent,), daemon=True).start()
            return
        self.root.after(4000, self._restaurar_boton_cache)

    def _restaurar_boton_cache(self):
        self.confirmar_cache = False
        self.cv.itemconfig(self.cache_btn_lbl, text="Limpiar caché de FiveM")

    def _limpiar(self, carpeta):
        borrados, fallos = limpiar_cache(carpeta)
        if fallos:
            texto = f"Quedaron {fallos} elementos sin borrar"
        else:
            texto = "Caché limpia" if borrados else "No había caché que borrar"
        self._texto(self.cache_btn_lbl, text=texto)
        self._ui(lambda: self.root.after(4000, self._restaurar_boton_cache))

    def _toggle_autoclose(self, event=None):
        self.auto_close = not self.auto_close
        self._guardar_config()
        if self.auto_close:
            self.cv.itemconfig(self.chk_box, image=self.chk_on)
            self.cv.itemconfig(self.chk_mark, state="normal")
        else:
            self.cv.itemconfig(self.chk_box, image=self.chk_off)
            self.cv.itemconfig(self.chk_mark, state="hidden")

    def _on_btn_enter(self, event=None):
        if not self.is_launching:
            self.cv.itemconfig(self.btn_item, image=self.btn_hover)
            self.cv.config(cursor="hand2")

    def _on_btn_leave(self, event=None):
        if not self.is_launching:
            self.cv.itemconfig(self.btn_item, image=self.btn_normal)
            self.cv.config(cursor="")

    def _minimizar_bandeja(self):
        try:
            import pystray
            self.root.withdraw()
            if os.path.exists(LOGO_PATH):
                im = Image.open(LOGO_PATH).convert("RGBA").resize((128, 128), Image.Resampling.LANCZOS)
                mask = Image.new("L", (128, 128), 0)
                ImageDraw.Draw(mask).ellipse((2, 2, 125, 125), fill=255)
                icono_img = Image.new("RGBA", (128, 128), (0, 0, 0, 0))
                icono_img.paste(im, (0, 0), mask)
                icono_img = icono_img.resize((64, 64), Image.Resampling.LANCZOS)
            else:
                icono_img = Image.new("RGBA", (64, 64), (13, 14, 18, 255))

            def restaurar_desde_bandeja(icon, item=None):
                icon.stop()
                self._ui(self._restaurar_ventana)

            def salir_desde_bandeja(icon, item=None):
                icon.stop()
                self._salir()

            menu = pystray.Menu(
                pystray.MenuItem("Abrir FamilyRP Launcher", restaurar_desde_bandeja, default=True),
                pystray.MenuItem("Salir", salir_desde_bandeja)
            )
            self.tray_icon = pystray.Icon("FamilyRP", icono_img, "FamilyRP Launcher", menu)
            threading.Thread(target=self.tray_icon.run, daemon=True).start()
        except Exception:
            self.root.overrideredirect(False)
            self.root.iconify()
            self.root.bind("<Map>", self._restaurar_ventana)

    def _restaurar_ventana(self, event=None):
        self.root.deiconify()
        self.root.overrideredirect(True)
        self._configurar_ventana_windows()
        self.root.lift()
        try:
            self.root.unbind("<Map>")
        except Exception:
            pass

    def _pulsar_ventana(self, event):
        self._drag = (event.x, event.y) if event.y < 65 else None

    def _mover_ventana(self, event):
        if self._drag:
            self.root.geometry(f"+{event.x_root - self._drag[0]}+{event.y_root - self._drag[1]}")

    def _consultar_jugadores(self):
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            "Accept": "application/json"
        }

        def pedir(url):
            r = requests.get(url, headers=headers, timeout=5)
            r.raise_for_status()
            return r

        def via_cfx():
            base = pedir(f"https://cfx.re/join/{CFX_CODE}").headers["X-CitizenFX-Url"]
            d = pedir(base.rstrip("/") + "/dynamic.json").json()
            return int(d["clients"]), int(d["sv_maxclients"])

        def via_dominio():
            d = pedir(f"http://{SERVER_IP}:30120/dynamic.json").json()
            return int(d["clients"]), int(d["sv_maxclients"])

        def via_lista():
            d = pedir(f"https://servers-frontend.fivem.net/api/servers/single/{CFX_CODE}").json()["Data"]
            return int(d["clients"]), int(d["sv_maxclients"])

        errores = []
        for fuente in (via_cfx, via_dominio, via_lista):
            try:
                datos = fuente()
                self.status_error = None
                return datos
            except Exception as e:
                errores.append(f"{fuente.__name__}: {type(e).__name__}: {e}")
        self.status_error = " | ".join(errores)
        return None

    def _actualizar_estado_servidor(self):
        while True:
            datos = self._consultar_jugadores()
            if datos:
                lleno = datos[0] >= datos[1]
                if self.estaba_lleno and not lleno and self.avisar_hueco:
                    self._ui(self._avisar)
                self.estaba_lleno = lleno
                self._ui(lambda valor=lleno: self._mostrar_aviso(valor))
                self._texto(self.players_item, text=f"●  {datos[0]} / {datos[1]} EN LÍNEA", fill=VERDE_ONLINE)
            else:
                self._texto(self.players_item, text="●  Estado no disponible", fill=AMBAR_WARN)
            time.sleep(20)

    def _proceso_activo(self, nombre):
        for proc in psutil.process_iter(["name"]):
            try:
                if proc.info["name"] and nombre.lower() in proc.info["name"].lower():
                    return True
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
        return False

    def _iniciar_conexion(self, event=None):
        if self.is_launching:
            return
        if self.settings_visible:
            self._toggle_settings()
        self.is_launching = True
        self.cv.itemconfig(self.btn_item, image=self.btn_busy)
        self.cv.config(cursor="")
        threading.Thread(target=self._secuencia_lanzamiento, daemon=True).start()

    def _fivem_abierto(self):
        for proc in psutil.process_iter(["name"]):
            if (proc.info["name"] or "").lower().startswith("fivem"):
                return True
        return False

    def _fin_lanzamiento(self):
        self.is_launching = False
        self.cv.itemconfig(self.btn_item, image=self.btn_normal)

    def _secuencia_lanzamiento(self):
        try:
            self._texto(self.substatus_item, text=SERVER_IP, fill="#94A3B8")
            if not self._proceso_activo("steam.exe"):
                self._texto(self.status_item, text="Abriendo Steam...", fill="#FF8A1F")
                subprocess.Popen(["explorer.exe", "steam://open/main"])
                time.sleep(5)

            self._texto(self.status_item, text="Lanzando FiveM...", fill=VERDE_ONLINE)
            enlace = f"fivem://connect/{SERVER_IP}"
            if self.fivem_exe != RUTA_AUTO:
                subprocess.Popen([str(self.fivem_exe), enlace])
            else:
                subprocess.Popen(["explorer.exe", enlace])

            for _ in range(60):
                time.sleep(1)
                if self._fivem_abierto():
                    break
            else:
                raise RuntimeError("FiveM no se ha abierto en 60 segundos")

            self.last_error = None
            self._ui(self._fin_lanzamiento)
            self._texto(self.status_item, text="FiveM abierto", fill=TEXTO_CREMA)

            if self.auto_close:
                time.sleep(2)
                self._ui(self._salir)
        except Exception as e:
            self.last_error = str(e)
            self._ui(self._fin_lanzamiento)
            self._texto(self.status_item, text="Error al iniciar FiveM", fill=AMBAR_WARN)
            self._texto(self.substatus_item, text="Revisa ajustes (⚙) o copia el diagnóstico", fill=AMBAR_WARN)

    def _salir(self):
        try:
            if self.tray_icon:
                self.tray_icon.stop()
        except Exception:
            pass
        self.root.withdraw()
        sys.stdout and sys.stdout.flush()
        os._exit(0)

    def run(self):
        self.root.mainloop()

if __name__ == "__main__":
    if ya_abierto():
        sys.exit()
    app = FamilyRPLauncher()
    app.run()

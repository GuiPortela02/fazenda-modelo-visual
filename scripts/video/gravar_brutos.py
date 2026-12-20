"""Grava os 5 brutos da V3 (Power BI Desktop aberto, dados carregados, safra 2025/26).
Uso: python gravar_brutos.py [1 2 3 4 5]   -> v3-videos/brutos/pN-bruto.mp4 (1920x1080, 30 fps)
Mouse por SendInput (ctypes), captura por ffmpeg gdigrab so na area do relatorio."""
import ctypes, ctypes.wintypes, time, subprocess, sys, os, glob, shutil
u = ctypes.windll.user32
try: ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception: pass
X0, Y0, W, H = 58, 174, 2048, 1152          # area do relatorio na tela (16:9)
TAB = {1: 236, 2: 400, 3: 568, 4: 720, 5: 886}; TABY = 1350
SAFRA = (1920, 262); OPT = {"26/27": (1820, 310), "25/26": (1820, 358), "24/25": (1820, 405)}
OUT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "v3-videos", "brutos"))
FF = (glob.glob(os.path.expanduser("~/AppData/Local/Microsoft/WinGet/Packages/Gyan.FFmpeg*/ffmpeg*/bin/ffmpeg.exe")) or ["ffmpeg"])[0]

def S(px, py): return int(50 + px / 0.61538), int(172 + py / 0.61538)   # coords do recorte 1280 -> tela
def mv(x, y, d=0.6):
    p = ctypes.wintypes.POINT(); u.GetCursorPos(ctypes.byref(p)); n = max(2, int(d * 60))
    for i in range(1, n + 1):
        t = i / n; t = t * t * (3 - 2 * t)
        u.SetCursorPos(int(p.x + (x - p.x) * t), int(p.y + (y - p.y) * t)); time.sleep(d / n)
def clk(x, y, d=0.6):
    mv(x, y, d); time.sleep(0.15); u.mouse_event(2, 0, 0, 0, 0); time.sleep(0.06); u.mouse_event(4, 0, 0, 0, 0)
def drag(a, b, d=1.2):
    mv(*a, 0.6); time.sleep(0.2); u.mouse_event(2, 0, 0, 0, 0); time.sleep(0.15); mv(*b, d); time.sleep(0.2); u.mouse_event(4, 0, 0, 0, 0)
def troca(de, para):
    clk(*SAFRA); time.sleep(0.6); clk(*OPT[para], 0.5); time.sleep(1.4)

def hov(x, y, d=0.8, w=0.9): mv(x, y, d); time.sleep(w)       # passa o mouse e espera o tooltip

def p1():
    hov(1160, 700, 1.0)                                    # curva acumulada
    hov(1436, 880, 1.0); hov(1968, 1100, 1.0)              # cascata
    troca("25/26", "24/25"); mv(1000, 800, 0.6); time.sleep(1.2)
    troca("24/25", "25/26"); mv(1200, 1290, 0.8)
def p2():
    hov(1400, 394, 1.0, 0.8)
    clk(136, 474); time.sleep(1.4); hov(500, 520, 0.8, 0.5)
    hov(1040, 768, 1.0); hov(1900, 818, 1.2)
    clk(136, 474, 0.9); mv(1200, 1290, 0.8)
def p3():
    hov(*S(700, 275), 1.0)
    drag((1640, 1030), (1900, 1120), 1.4); time.sleep(0.9); hov(1690, 1053, 0.6, 1.3)
    hov(*S(700, 285), 1.0); clk(*S(1200, 625), 0.8); mv(1200, 1290, 0.8)
def p4():
    hov(*S(363, 380), 1.0); hov(*S(226, 594), 1.2)
    troca("25/26", "24/25"); hov(*S(600, 628), 0.8, 1.0)
    troca("24/25", "25/26"); mv(1200, 1290, 0.8)
def p5():
    hov(*S(155, 393), 1.0); hov(*S(327, 383), 0.9); hov(*S(499, 356), 0.9)
    hov(*S(1030, 634), 1.2); hov(*S(1100, 615), 0.8)
    hov(*S(518, 178), 1.2); mv(1200, 1290, 0.8)
ROT = {1: p1, 2: p2, 3: p3, 4: p4, 5: p5}

def gravar(n, dur=19):
    os.makedirs(OUT, exist_ok=True)
    clk(TAB[n], TABY, 0.5); mv(1200, 1290, 0.4); time.sleep(4.5)
    tmp = os.path.join(OUT, f"_p{n}.mkv")
    pr = subprocess.Popen([FF, "-y", "-loglevel", "error", "-f", "gdigrab", "-framerate", "30", "-offset_x", str(X0), "-offset_y", str(Y0),
        "-video_size", f"{W}x{H}", "-i", "desktop", "-t", str(dur), "-c:v", "libx264", "-preset", "ultrafast", "-crf", "14", "-pix_fmt", "yuv420p", tmp])
    time.sleep(1.5); ROT[n]()
    pr.wait()
    subprocess.run([FF, "-y", "-loglevel", "error", "-i", tmp, "-vf", "scale=1920:1080:flags=lanczos", "-c:v", "libx264", "-preset", "slow", "-crf", "19",
        "-pix_fmt", "yuv420p", "-r", "30", "-movflags", "+faststart", os.path.join(OUT, f"p{n}-bruto.mp4")]); os.remove(tmp)

if __name__ == "__main__":
    for n in ([int(a) for a in sys.argv[1:]] or [1, 2, 3, 4, 5]): gravar(n)

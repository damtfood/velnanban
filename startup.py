"""Settings (config.json) + Windows auto run."""
import datetime as dt
import json, os, subprocess, sys, threading
from pathlib import Path

FILE = Path(os.environ.get("APPDATA", Path.home())) / "VelNanban" / "config.json"
DEFAULTS = {"name": "டேய்", "name_en": "", "source": "yahoo", "autorun_app": False, "autorun_pet": False, "lock": None, "stocks": {},
            "first_install_date": None}       # license trial-ஐ track பண்ண; முதல் முறை load ஆகும்போது set ஆகும்
_saving = threading.Lock()
RUN_KEY, VALUE = r"Software\Microsoft\Windows\CurrentVersion\Run", "VelNanban"


def load():
    cfg = dict(DEFAULTS)
    corrupt = False
    try:
        cfg.update(json.loads(FILE.read_text(encoding="utf-8-sig")))
    except FileNotFoundError:
        cfg["first_install_date"] = dt.date.today().isoformat()
        save(cfg)
    except Exception:
        corrupt = True      # கெட்ட file: அழிக்காதே, default பயன்படுத்து (file-ஐ தொடாதே)
    cfg["name"] = str(cfg["name"])[:30]
    if cfg["name"] in ("மச்சான்", "மச்சா", ""):      # பழைய default பெயர்
        cfg["name"] = DEFAULTS["name"]
    if not corrupt and not cfg.get("first_install_date"):
        cfg["first_install_date"] = dt.date.today().isoformat()
        save(cfg)           # முதல் முறை run ஆகும் நாளை நிரந்தரமா பதிவு செய்
    return cfg


def trial_days_used(cfg):
    """முதல் install நாளில் இருந்து எத்தனை நாள் ஆச்சு."""
    try:
        start = dt.date.fromisoformat(cfg["first_install_date"])
    except Exception:
        return 0
    return max(0, (dt.date.today() - start).days)


def save(cfg):
    FILE.parent.mkdir(parents=True, exist_ok=True)
    with _saving:                       # பாதி எழுதும்போது மூடினாலும் config கெடாது
        tmp = FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps(cfg, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, FILE)


def command():
    exe = Path(sys.executable)
    if getattr(sys, "frozen", False):
        return subprocess.list2cmdline([str(exe), "--startup"])
    pyw = exe.with_name("pythonw.exe")
    return subprocess.list2cmdline([str(pyw if pyw.exists() else exe),
                                    str(Path(__file__).with_name("app.py")), "--startup"])


def apply(cfg):
    """ஏதாவது ஒரு switch on என்றால் Run entry; இரண்டும் off என்றால் நீக்கு."""
    if sys.platform != "win32":
        return
    if "WindowsApps" in sys.executable:      # Store app: registry Run வேலை செய்யாது
        return store_autorun(cfg["autorun_app"] or cfg["autorun_pet"])
    import winreg
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
        if cfg["autorun_app"] or cfg["autorun_pet"]:
            winreg.SetValueEx(key, VALUE, 0, winreg.REG_SZ, command())
        else:
            try:
                winreg.DeleteValue(key, VALUE)
            except FileNotFoundError:
                pass


def store_autorun(on):
    import asyncio

    async def change():
        from winsdk.windows.applicationmodel import StartupTask
        task = await StartupTask.get_async("VelNanbanStartup")
        if not on:
            task.disable()
        elif int(await task.request_enable_async()) not in (2, 4):     # Enabled, EnabledByPolicy
            raise OSError("Windows Settings > Apps > Startup-ல் Vel Nanban-ஐ on செய்")

    try:
        asyncio.run(change())
    except OSError:
        raise
    except Exception as ex:
        raise OSError(str(ex)) from None


def booted_now():
    """Store startup-ல் --startup வராது: Windows on ஆன 3 நிமிடத்துக்குள் என்றால் startup என கொள்."""
    if sys.platform != "win32" or "WindowsApps" not in sys.executable:
        return False
    import ctypes
    ctypes.windll.kernel32.GetTickCount64.restype = ctypes.c_uint64
    return ctypes.windll.kernel32.GetTickCount64() < 180_000


def windows(cfg, at_startup):
    """(main window காட்டவா, pet காட்டவா). இரண்டும் ஒரே நேரத்துல காட்டக்கூடாது."""
    if not at_startup:
        return True, False
    app_on, pet_on = bool(cfg["autorun_app"]), bool(cfg["autorun_pet"])
    if app_on and pet_on:
        return True, False       # இரண்டும் ON -> main window மட்டும், pet duplicate காட்டாதே
    return app_on or not pet_on, pet_on

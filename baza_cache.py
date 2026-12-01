import os, pickle, time, threading
from datetime import datetime

PLIK_CACHE = "cache_rynkow.pkl"
_LOCK = threading.Lock()
_W_TOKU = False

def wyczysc_cache():
    with _LOCK:
        for p in (PLIK_CACHE, PLIK_CACHE + ".tmp"):
            if os.path.exists(p):
                try:
                    os.remove(p)
                except Exception:
                    pass

def wczytaj_cache():
    if os.path.exists(PLIK_CACHE):
        try:
            with open(PLIK_CACHE, "rb") as f:
                dane = pickle.load(f)
                if isinstance(dane, dict) and "wyniki" in dane:
                    return dane
        except Exception:
            wyczysc_cache()
    return {"wyniki": {}, "czas": 0.0, "godzina": "--:--:--", "regime": 0.0}

def zapisz_cache(dane):
    with _LOCK:
        try:
            tmp = PLIK_CACHE + ".tmp"
            with open(tmp, "wb") as f:
                pickle.dump(dane, f)
            os.replace(tmp, PLIK_CACHE)
        except Exception:
            pass

def uruchom_w_tle(fn_odswiez, wymus=False):
    global _W_TOKU
    if _W_TOKU:
        return
    c = wczytaj_cache()
    if not wymus and (time.time() - c.get("czas", 0.0) < 120) and len(c.get("wyniki", {})) >= 100:
        return

    def _worker():
        global _W_TOKU
        _W_TOKU = True
        try:
            fn_odswiez()
        finally:
            _W_TOKU = False

    t = threading.Thread(target=_worker, daemon=True)
    t.start()

def status_cache(ile_wszystkich):
    c = wczytaj_cache()
    gotowe = len(c.get("wyniki", {}))
    godz = c.get("godzina", datetime.now().strftime("%H:%M:%S"))
    return gotowe, ile_wszystkich, godz, _W_TOKU

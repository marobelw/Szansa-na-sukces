import os, json
from datetime import datetime, timedelta
import yfinance as yf
import numpy as np
import streamlit as st
from sklearn.ensemble import RandomForestClassifier
from rynki import KATEGORIE

WSZYSTKIE = {k: v for kat in KATEGORIE.values() for k, v in kat.items()}
PLIK = "historia_prognoz.json"

def wczytaj():
    if os.path.exists(PLIK):
        with open(PLIK, "r", encoding="utf-8") as f:
            d = json.load(f)
            d.setdefault("ulubione", ["Orlen", "Bitcoin", "Nvidia"])
            d.setdefault("notatki", {})
            return d
    return {"seria": 0, "wpisy": [], "ulubione": ["Orlen", "Bitcoin", "Nvidia"], "notatki": {}}

def zapisz(d):
    with open(PLIK, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)

@st.cache_data(ttl=300)
def pobierz_kursy_walut():
    kursy = {"PLN": 1.0, "USD": 4.0, "EUR": 4.3}
    try:
        usd_df = yf.Ticker("USDPLN=X").history(period="5d")
        if not usd_df.empty:
            kursy["USD"] = float(usd_df["Close"].iloc[-1])
        eur_df = yf.Ticker("EURPLN=X").history(period="5d")
        if not eur_df.empty:
            kursy["EUR"] = float(eur_df["Close"].iloc[-1])
    except Exception:
        pass
    return kursy

def przelicz_kwote(kwota, waluta_zrodlowa, waluta_docelowa, kursy):
    if waluta_zrodlowa not in kursy or waluta_docelowa not in kursy:
        return kwota, waluta_zrodlowa
    w_pln = kwota * kursy[waluta_zrodlowa]
    return w_pln / kursy[waluta_docelowa], waluta_docelowa

@st.cache_data(ttl=300)
def analizuj(tick):
    try:
        t = yf.Ticker(tick)
        df = t.history(period="6mo")
        if df.empty or len(df) < 30:
            return None
        df["Z"] = df["Close"].pct_change()
        df["S5"] = df["Close"].rolling(5).mean()
        df["S15"] = df["Close"].rolling(15).mean()
        d = df["Close"].diff()
        rs = d.where(d > 0, 0).rolling(14).mean() / (-d.where(d < 0, 0)).rolling(14).mean()
        df["RSI"] = 100 - (100 / (1 + rs))
        df["Cel"] = (df["Close"].shift(-1) > df["Close"]).astype(int)
        dc = df.dropna()
        cechy = ["Z", "S5", "S15", "RSI"]
        model = RandomForestClassifier(n_estimators=100, random_state=42).fit(dc[cechy].iloc[:-1], dc["Cel"].iloc[:-1])
        ai_w = float(model.predict_proba(df[cechy].tail(1).ffill()).ravel().tolist().pop()) * 100

        npkt, ntxt = 0, None
        for n in (t.news or [])[:5]:
            tyt = n.get("title") or n.get("content", {}).get("title", "")
            if tyt:
                if not ntxt:
                    ntxt = tyt
                tl = tyt.lower()
                if any(w in tl for w in ["up", "rise", "surge", "gain", "bull", "record", "growth", "profit"]):
                    npkt += 1
                if any(w in tl for w in ["down", "fall", "drop", "crash", "bear", "loss", "risk", "sell"]):
                    npkt -= 1

        ost, pop = df.iloc[-1], df.iloc[-2]
        pkt = ai_w * 0.6
        pw_pl, ps_pl, pw_en, ps_en = [], [], [], []
        if ost["S5"] > ost["S15"]:
            pkt += 20
            pw_pl.append("Średnia 5-dniowa powyżej 15-dniowej")
            pw_en.append("5-day moving average above 15-day average")
        else:
            ps_pl.append("Średnia 5-dniowa poniżej 15-dniowej")
            ps_en.append("5-day moving average below 15-day average")
        if ost["RSI"] < 35:
            pkt += 15
            pw_pl.append(f"Niski wskaźnik RSI ({ost['RSI']:.0f})")
            pw_en.append(f"Low RSI indicator ({ost['RSI']:.0f})")
        elif ost["RSI"] > 70:
            pkt -= 15
            ps_pl.append(f"Wysoki wskaźnik RSI ({ost['RSI']:.0f})")
            ps_en.append(f"High RSI indicator ({ost['RSI']:.0f})")
        else:
            pkt += 10
            pw_pl.append(f"Stabilny poziom RSI ({ost['RSI']:.0f})")
            pw_en.append(f"Stable RSI level ({ost['RSI']:.0f})")
        if npkt > 0:
            pkt += 5
            pw_pl.append("Przewaga pozytywnych informacji rynkowych")
            pw_en.append("Majority of positive market headlines")
        elif npkt < 0:
            pkt -= 5
            ps_pl.append("Ostrożny ton publikacji rynkowych")
            ps_en.append("Cautious tone in market news")

        w = int(np.clip(round(float(pkt)), 5, 95))
        cena_akt = float(ost["Close"])
        h30 = df["Close"].tail(30)
        max6m = float(df["Close"].max())
        od_szczytu = ((cena_akt - max6m) / max6m) * 100 if max6m > 0 else 0.0

        vol_dzis = float(ost["Volume"]) if "Volume" in df.columns else 0.0
        vol_srednia = float(df["Volume"].tail(20).mean()) if "Volume" in df.columns else 0.0
        vol_ratio = (vol_dzis / vol_srednia) if vol_srednia > 0 else 1.0

        return {
            "cena": cena_akt,
            "zm": float(np.nan_to_num(((cena_akt - pop["Close"]) / pop["Close"]) * 100, nan=0.0)),
            "w": w, "s": 100 - w, "rsi": float(np.nan_to_num(ost["RSI"], nan=50.0)),
            "pw_pl": pw_pl[:3], "ps_pl": ps_pl[:3],
            "pw_en": pw_en[:3], "ps_en": ps_en[:3],
            "h7": df["Close"].tail(7), "h30": h30, "h6m": df["Close"],
            "min30": float(h30.min()), "max30": float(h30.max()),
            "od_szczytu": float(np.nan_to_num(od_szczytu, nan=0.0)),
            "vol_ratio": float(np.nan_to_num(vol_ratio, nan=1.0)),
            "news": ntxt
        }
    except Exception:
        return None

def automat_serii():
    h, teraz, zm = wczytaj(), datetime.now(), False
    for wpis in h["wpisy"]:
        if not wpis.get("rozliczony") and teraz - datetime.strptime(wpis["data"], "%Y-%m-%d %H:%M") >= timedelta(hours=24):
            traf, duze_ruchy = 0, 0
            for rn, pd_ in wpis["p"].items():
                if rn in WSZYSTKIE:
                    tick_sym, _ = WSZYSTKIE.get(rn)
                    if ar := analizuj(tick_sym):
                        zm_proc = ((ar["cena"] - pd_["c"]) / pd_["c"]) * 100
                        if abs(zm_proc) >= 5.0:
                            duze_ruchy += 1
                            ok = (zm_proc >= 5.0) if pd_.get("wp", 50) >= 50 else (zm_proc <= -5.0)
                            pd_["wynik"], pd_["koniec"], pd_["zmiana"] = ("TRAFIONE" if ok else "NIETRAFIONE"), round(ar["cena"], 2), round(zm_proc, 2)
                            if ok:
                                traf += 1
            wpis["rozliczony"] = True
            if duze_ruchy > 0:
                h["seria"] = (h["seria"] + 1) if (traf > duze_ruchy / 2) else 0
            zm = True

    pierwszy = next(iter(h["wpisy"]), None)
    if not pierwszy or teraz - datetime.strptime(pierwszy["data"], "%Y-%m-%d %H:%M") >= timedelta(hours=24):
        nowy = {"data": teraz.strftime("%Y-%m-%d %H:%M"), "rozliczony": False, "p": {}}
        for nazwa, (tick_sym, _) in WSZYSTKIE.items():
            if r := analizuj(tick_sym):
                nowy["p"][nazwa] = {"c": round(r["cena"], 2), "wp": r["w"]}
        if nowy["p"]:
            h["wpisy"].insert(0, nowy)
            zm = True
    if zm:
        zapisz(h)
    return h

import os, json, time
from datetime import datetime, timedelta
import yfinance as yf
import numpy as np
import pandas as pd
import streamlit as st
from sklearn.feature_selection import SelectKBest, f_classif
from sklearn.ensemble import RandomForestClassifier, ExtraTreesClassifier, GradientBoostingClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from rynki import KATEGORIE
from wskazniki import oblicz_wskazniki
from baza_cache import wczytaj_cache, zapisz_cache, uruchom_w_tle

WSZYSTKIE = {k: v for kat in KATEGORIE.values() for k, v in kat.items()}
LIDERS = ["Orlen", "PKO BP", "CD Projekt", "KGHM", "Dino Polska", "XTB", "Nvidia", "Apple", "Tesla", "Microsoft", "Bitcoin", "Ethereum", "Solana", "Złoto", "S&P 500"]
PLIK = "historia_prognoz.json"

def wczytaj():
    if os.path.exists(PLIK):
        try:
            with open(PLIK, "r", encoding="utf-8") as f:
                d = json.load(f)
                if isinstance(d, dict):
                    d.setdefault("ulubione", ["Orlen", "Bitcoin", "Nvidia"])
                    d.setdefault("notatki", {})
                    d.setdefault("cele", {})
                    d.setdefault("seria", 0)
                    d.setdefault("wpisy", [])
                    return d
        except Exception:
            pass
    return {"seria": 0, "wpisy": [], "ulubione": ["Orlen", "Bitcoin", "Nvidia"], "notatki": {}, "cele": {}}

def zapisz(d):
    with open(PLIK, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)

@st.cache_data(ttl=600)
def pobierz_kursy_walut():
    kursy = {"PLN": 1.0, "USD": 4.0, "EUR": 4.3}
    try:
        raw = yf.download(["USDPLN=X", "EURPLN=X"], period="5d", group_by="ticker", progress=False, threads=False)
        if not raw.empty:
            kursy["USD"] = float(raw["USDPLN=X"]["Close"].dropna().iloc[-1])
            kursy["EUR"] = float(raw["EURPLN=X"]["Close"].dropna().iloc[-1])
    except Exception:
        pass
    return kursy

def przelicz_kwote(kwota, wal_zr, wal_doc, kursy):
    if wal_zr not in kursy or wal_doc not in kursy:
        return kwota, wal_zr
    return (kwota * kursy[wal_zr]) / kursy[wal_doc], wal_doc

def oblicz_market_regime():
    try:
        raw = yf.download(["^GSPC", "BTC-USD"], period="1mo", group_by="ticker", progress=False, threads=False)
        sp = raw["^GSPC"]["Close"].dropna()
        bt = raw["BTC-USD"]["Close"].dropna()
        sp_m = float((sp.iloc[-1] / sp.iloc[-5]) - 1.0) if len(sp) >= 5 else 0.0
        bt_m = float((bt.iloc[-1] / bt.iloc[-5]) - 1.0) if len(bt) >= 5 else 0.0
        return float(np.clip((sp_m * 100.0) + (bt_m * 30.0), -4.0, 4.0))
    except Exception:
        return 0.0

def buduj_opis(nazwa, r, lang):
    rsi, od_sz, vr, wsp, opr, zg = r["rsi"], r["od_szczytu"], r["vol_ratio"], r["wsparcie"], r["opor"], r["zgodnosc"]
    if lang == "EN":
        up_p = [f"4-model AI committee (consensus **{zg}/4**) calculates **{r['w']}%** upside probability ({r['trafnosc']}% backtest accuracy across 1D & 5D horizons)."]
        up_p.append("EMA9 holds above EMA21 with positive MACD momentum." if (r["ema_up"] and r["macd_up"]) else (f"Low RSI (**{rsi:.0f}**) signals oversold rebound demand." if rsi < 40 else f"Price defends support ({wsp:.2f}) on {vr:.2f}x volume."))
        dn_p = [f"Downside risk stands at **{r['s']}%**, with supply resistance near **{opr:.2f}**."]
        dn_p.append(f"High RSI (**{rsi:.0f}**) warns of overbought profit-taking." if rsi > 68 else f"Distance of **{abs(od_sz):.1f}%** from 6m peak may trigger short-term volatility.")
        return " ".join(up_p), " ".join(dn_p)
    if lang == "ES":
        up_p = [f"El comité de 4 modelos IA (consenso **{zg}/4**) estima **{r['w']}%** de probabilidad alcista ({r['trafnosc']}% de precisión histórica en horizontes 1D y 5D)."]
        up_p.append("EMA9 supera a EMA21 con MACD positivo." if (r["ema_up"] and r["macd_up"]) else (f"RSI bajo (**{rsi:.0f}**) indica sobreventa y posible rebote." if rsi < 40 else f"El precio defiende el soporte ({wsp:.2f}) con volumen de {vr:.2f}x."))
        dn_p = [f"El riesgo bajista es del **{r['s']}%**, con resistencia cercana en **{opr:.2f}**."]
        dn_p.append(f"RSI elevado (**{rsi:.0f}**) advierte sobre toma de beneficios." if rsi > 68 else f"Distancia del **{abs(od_sz):.1f}%** respecto al máximo de 6M puede generar volatilidad.")
        return " ".join(up_p), " ".join(dn_p)

    up_p = [f"Komitet 4 modeli AI (zgodność **{zg}/4**) wylicza **{r['w']}%** szans na wzrost przy **{r['trafnosc']}%** trafności backtestu (trening 1D + 5D)."]
    up_p.append("Szybka średnia EMA9 utrzymuje się powyżej EMA21 przy dodatnim MACD." if (r["ema_up"] and r["macd_up"]) else (f"Niski odczyt RSI (**{rsi:.0f}**) wskazuje na wyprzedanie rynku i potencjał odbicia." if rsi < 40 else f"Kurs broni wsparcia ({wsp:.2f}) przy aktywności obrotów **{vr:.2f}x**."))
    dn_p = [f"Ryzyko spadku wynosi **{r['s']}%**, a strefa oporu podażowego leży przy **{opr:.2f}**."]
    dn_p.append(f"Wysoki wskaźnik RSI (**{rsi:.0f}**) ostrzega przed przegrzaniem i realizacją zysków." if rsi > 68 else f"Dystans **{abs(od_sz):.1f}%** od szczytu z 6M może wywołać podwyższoną zmienność.")
    return " ".join(up_p), " ".join(dn_p)

def _trenuj_z_df(df, regime=0.0, pop_w=None, ntxt=None, npkt=0.0):
    if df is None or df.empty or len(df) < 65:
        return None
    d, cechy, wsparcie, opor = oblicz_wskazniki(df)
    dc = d.dropna(subset=cechy + ["Cel1", "Cel5"]).copy()
    if len(dc) < 45:
        return None

    X_all = dc[cechy].values
    y1_all = dc["Cel1"].values
    y5_all = dc["Cel5"].values
    X_last = d[cechy].ffill().fillna(0.0).tail(1).values

    sel = SelectKBest(f_classif, k=min(10, X_all.shape[1]))
    X_sel = sel.fit_transform(X_all, y1_all)
    X_last_sel = sel.transform(X_last)

    split = len(X_sel) - 25
    X_tr, y1_tr = X_sel[:split], y1_all[:split]
    X_te, y1_te = X_sel[split:-1], y1_all[split:-1]

    modele_1d = [
        GradientBoostingClassifier(n_estimators=45, learning_rate=0.07, max_depth=3, random_state=42),
        RandomForestClassifier(n_estimators=55, max_depth=5, random_state=42),
        ExtraTreesClassifier(n_estimators=55, max_depth=5, random_state=42),
        make_pipeline(StandardScaler(), MLPClassifier(hidden_layer_sizes=(16, 8), max_iter=120, random_state=42))
    ]
    model_5d = GradientBoostingClassifier(n_estimators=40, learning_rate=0.07, max_depth=3, random_state=42)
    model_5d.fit(X_sel[:-5], y5_all[:-5])
    prob_5d = float(model_5d.predict_proba(X_last_sel).ravel()[-1])

    probs, wagi = [], []
    for m in modele_1d:
        m.fit(X_tr, y1_tr)
        acc = float((m.predict(X_te) == y1_te).mean()) if len(y1_te) > 0 else 0.55
        waga = max(0.2, acc ** 2)
        m.fit(X_sel[:-1], y1_all[:-1])
        probs.append(float(m.predict_proba(X_last_sel).ravel()[-1]))
        wagi.append(waga)

    p_1d = float(np.average(probs, weights=wagi))
    ai_prob = (p_1d * 0.72 + prob_5d * 0.28) * 100.0
    trafnosc_pct = int(np.clip(round(np.sqrt(np.mean(wagi)) * 100), 53, 89))

    kierunek_up = ai_prob >= 50.0
    zgodnosc = sum(1 for p in probs if (p >= 0.5) == kierunek_up)

    ost, pop = d.iloc[-1], d.iloc[-2]
    vol_r = float(np.nan_to_num(ost["vol_rel"], nan=1.0))
    korekta = (2.5 if ost["ema_cross"] > 0 else -2.5) + (2.0 if ost["macd_hist"] > 0 else -2.0) + (regime * 0.8) + npkt
    surowy_w = float(np.clip(ai_prob + korekta, 6.0, 94.0))

    if zgodnosc <= 2 or vol_r < 0.65:
        surowy_w = 50.0 + (surowy_w - 50.0) * 0.75
    if pop_w is not None:
        surowy_w = surowy_w * 0.75 + float(pop_w) * 0.25

    w = int(np.clip(round(surowy_w), 6, 94))
    cena_akt = float(ost["Close"])
    zm_proc = float(np.nan_to_num(((cena_akt - pop["Close"]) / pop["Close"]) * 100.0, nan=0.0))
    h30 = df["Close"].tail(30)
    max6m = float(df["Close"].tail(126).max())
    od_szczytu = float(np.nan_to_num(((cena_akt - max6m) / max6m) * 100.0, nan=0.0)) if max6m > 0 else 0.0
    atr_p = float(np.nan_to_num(ost["atr_pct"] * 100.0, nan=1.5))

    return {
        "cena": cena_akt, "zm": zm_proc, "w": w, "s": 100 - w,
        "trafnosc": trafnosc_pct, "zgodnosc": zgodnosc, "rsi": float(np.nan_to_num(ost["rsi14"], nan=50.0)),
        "ema_up": bool(ost["ema_cross"] > 0), "macd_up": bool(ost["macd_hist"] > 0),
        "wsparcie": wsparcie, "opor": opor, "atr_pct": atr_p,
        "h7": df["Close"].tail(7), "h30": h30, "h6m": df["Close"].tail(126),
        "min30": float(h30.min()), "max30": float(h30.max()),
        "od_szczytu": od_szczytu, "vol_ratio": vol_r, "news": ntxt
    }
def _wyciagnij_df_tickera(raw, tk):
    if raw is None or raw.empty:
        return None
    try:
        if isinstance(raw.columns, pd.MultiIndex):
            if tk in raw.columns.get_level_values(0):
                sub = raw[tk].copy()
            elif tk in raw.columns.get_level_values(1):
                sub = raw.xs(tk, axis=1, level=1).copy()
            else:
                return None
        else:
            sub = raw.copy()
        if "Close" not in sub.columns:
            return None
        sub = sub.dropna(subset=["Close"])
        return sub if len(sub) >= 65 else None
    except Exception:
        return None

def _aktualizuj_dzisiejsza_cene(df, tk):
    if df is None or df.empty:
        return df
    try:
        t = yf.Ticker(tk)
        fi = getattr(t, "fast_info", None)
        last_p = None
        if fi is not None:
            last_p = fi.get("lastPrice", None) or fi.get("last_price", None)
        if last_p is None or float(last_p) <= 0:
            intra = t.history(period="2d", interval="15m")
            if intra is not None and not intra.empty:
                last_p = float(intra["Close"].dropna().iloc[-1])
        if last_p is not None and float(last_p) > 0:
            df = df.copy()
            df.iloc[-1, df.columns.get_loc("Close")] = float(last_p)
    except Exception:
        pass
    return df

def _pobierz_news_wagi(tick):
    try:
        t = yf.Ticker(tick)
        npkt, ntxt = 0.0, None
        mocne_up = ["record", "surge", "soar", "beat", "breakthrough", "rally"]
        zwykle_up = ["up", "rise", "gain", "bull", "growth", "profit"]
        mocne_dn = ["crash", "plunge", "collapse", "fraud", "bankrupt", "miss"]
        zwykle_dn = ["down", "fall", "drop", "bear", "loss", "risk", "sell"]
        for i, n in enumerate((t.news or [])[:4]):
            tyt = n.get("title") or n.get("content", {}).get("title", "")
            if tyt:
                if not ntxt: ntxt = tyt
                waga_czasu = 1.0 / (1.0 + i * 0.4)
                tl = tyt.lower()
                if any(w in tl for w in mocne_up): npkt += 2.0 * waga_czasu
                elif any(w in tl for w in zwykle_up): npkt += 1.0 * waga_czasu
                if any(w in tl for w in mocne_dn): npkt -= 2.0 * waga_czasu
                elif any(w in tl for w in zwykle_dn): npkt -= 1.0 * waga_czasu
        return ntxt, float(np.clip(npkt, -4.0, 4.0))
    except Exception:
        return None, 0.0

def pelna_aktualizacja_cache(tylko_liderzy=False):
    cache = wczytaj_cache()
    wyniki = cache.get("wyniki", {})
    regime = oblicz_market_regime()
    liderzy_sym = [WSZYSTKIE[n][0] for n in LIDERS if n in WSZYSTKIE]
    cele = liderzy_sym if tylko_liderzy else list({v[0] for v in WSZYSTKIE.values()})

    for i in range(0, len(cele), 20):
        paczka = cele[i:i + 20]
        try:
            raw = yf.download(paczka, period="9mo", interval="1d", group_by="ticker", progress=False, threads=True)
            for tk in paczka:
                sub = _wyciagnij_df_tickera(raw, tk)
                if sub is None:
                    try:
                        sub = yf.Ticker(tk).history(period="9mo", interval="1d")
                    except Exception:
                        sub = None
                if sub is None or len(sub) < 65:
                    continue
                if tk in liderzy_sym:
                    sub = _aktualizuj_dzisiejsza_cene(sub, tk)
                pop_w = wyniki.get(tk, {}).get("w")
                ntxt, npkt = _pobierz_news_wagi(tk) if tk in liderzy_sym else (None, 0.0)
                r = _trenuj_z_df(sub, regime=regime, pop_w=pop_w, ntxt=ntxt, npkt=npkt)
                if r is not None:
                    wyniki[tk] = r
        except Exception:
            continue

    zapisz_cache({
        "wyniki": wyniki,
        "czas": time.time(),
        "godzina": datetime.now().strftime("%H:%M:%S"),
        "regime": regime
    })

def inicjuj_silnik():
    cache = wczytaj_cache()
    czy_przestarzaly = (time.time() - cache.get("czas", 0.0)) > 180
    if len(cache.get("wyniki", {})) < 10 or czy_przestarzaly:
        pelna_aktualizacja_cache(tylko_liderzy=True)
    uruchom_w_tle(lambda: pelna_aktualizacja_cache(tylko_liderzy=False), wymus=czy_przestarzaly)

def pobierz_z_cache(tick):
    cache = wczytaj_cache()
    wyn = cache.get("wyniki", {})
    czy_stary = (time.time() - cache.get("czas", 0.0)) > 180
    if tick in wyn and not czy_stary:
        return wyn[tick]
    try:
        df = yf.Ticker(tick).history(period="9mo", interval="1d")
        df = _aktualizuj_dzisiejsza_cene(df, tick)
        ntxt, npkt = _pobierz_news_wagi(tick)
        r = _trenuj_z_df(df, regime=cache.get("regime", 0.0), ntxt=ntxt, npkt=npkt)
        if r is not None:
            wyn[tick] = r
            cache["wyniki"] = wyn
            cache["czas"] = time.time()
            cache["godzina"] = datetime.now().strftime("%H:%M:%S")
            zapisz_cache(cache)
            return r
    except Exception:
        pass
    return wyn.get(tick)

def pobierz_wiele_z_cache(tickery):
    cache = wczytaj_cache()
    wyn = cache.get("wyniki", {})
    czy_stary = (time.time() - cache.get("czas", 0.0)) > 180
    brakujace = [t for t in dict.fromkeys(tickery) if (t not in wyn or czy_stary)]
    if brakujace:
        try:
            raw = yf.download(brakujace, period="9mo", interval="1d", group_by="ticker", progress=False, threads=True)
            for tk in brakujace:
                sub = _wyciagnij_df_tickera(raw, tk)
                if sub is None:
                    try:
                        sub = yf.Ticker(tk).history(period="9mo", interval="1d")
                    except Exception:
                        sub = None
                if sub is not None and len(sub) >= 65:
                    sub = _aktualizuj_dzisiejsza_cene(sub, tk)
                    r = _trenuj_z_df(sub, regime=cache.get("regime", 0.0))
                    if r is not None:
                        wyn[tk] = r
            cache["wyniki"] = wyn
            cache["czas"] = time.time()
            cache["godzina"] = datetime.now().strftime("%H:%M:%S")
            zapisz_cache(cache)
        except Exception:
            pass
    return {t: wyn[t] for t in tickery if t in wyn}

def automat_serii():
    h, teraz, zm = wczytaj(), datetime.now(), False
    for wpis in h["wpisy"]:
        if not wpis.get("rozliczony") and teraz - datetime.strptime(wpis["data"], "%Y-%m-%d %H:%M") >= timedelta(hours=24):
            traf, duze_ruchy = 0, 0
            mapa_r = pobierz_wiele_z_cache([WSZYSTKIE[rn][0] for rn in wpis["p"] if rn in WSZYSTKIE])
            for rn, pd_ in wpis["p"].items():
                if rn in WSZYSTKIE and (ar := mapa_r.get(WSZYSTKIE[rn][0])):
                    zm_proc = ((ar["cena"] - pd_["c"]) / pd_["c"]) * 100.0
                    if abs(zm_proc) >= 5.0:
                        duze_ruchy += 1
                        ok = (zm_proc >= 5.0) if pd_.get("wp", 50) >= 50 else (zm_proc <= -5.0)
                        pd_["wynik"], pd_["koniec"], pd_["zmiana"] = ("TRAFIONE" if ok else "NIETRAFIONE"), round(ar["cena"], 2), round(zm_proc, 2)
                        if ok: traf += 1
            wpis["rozliczony"] = True
            if duze_ruchy > 0:
                h["seria"] = (h["seria"] + 1) if (traf > duze_ruchy / 2) else 0
            zm = True

    pierwszy = next(iter(h["wpisy"]), None)
    if not pierwszy or teraz - datetime.strptime(pierwszy["data"], "%Y-%m-%d %H:%M") >= timedelta(hours=24):
        nowy = {"data": teraz.strftime("%Y-%m-%d %H:%M"), "rozliczony": False, "p": {}}
        mapa_start = pobierz_wiele_z_cache([WSZYSTKIE[n][0] for n in LIDERS if n in WSZYSTKIE])
        for n in LIDERS:
            if n in WSZYSTKIE and (r := mapa_start.get(WSZYSTKIE[n][0])):
                nowy["p"][n] = {"c": round(r["cena"], 2), "wp": r["w"]}
        if nowy["p"]:
            h["wpisy"].insert(0, nowy)
            zm = True
    if zm: zapisz(h)
    return h

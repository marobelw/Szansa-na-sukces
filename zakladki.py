import random
import pandas as pd
import streamlit as st
from rynki import KATEGORIE, tlumacz_nazwe
from ai_silnik import WSZYSTKIE, pobierz_wiele_z_cache, przelicz_kwote, buduj_opis

def _stan(h):
    if not isinstance(h, dict): h = {}
    for k, v in [("ulubione", ["Orlen", "Bitcoin", "Nvidia"]), ("notatki", {}), ("cele", {}), ("seria", 0), ("wpisy", [])]:
        h.setdefault(k, v)
    return h

def render_glowna(KAT_MAP, KAT_REV, card_bg, lang, h_auto, wal_wybr, kursy, kafelek_fn):
    h_auto = _stan(h_auto)
    probka = ["Orlen", "PKO BP", "CD Projekt", "KGHM", "Dino Polska", "XTB", "Nvidia", "Apple", "Tesla", "Microsoft", "Bitcoin", "Ethereum", "Solana", "Złoto"]
    pary_p = [(p, WSZYSTKIE[p][0], WSZYSTKIE[p][1]) for p in probka if p in WSZYSTKIE]
    mapa_p = pobierz_wiele_z_cache([sym for _, sym, _ in pary_p])
    dp = [(p, sym, wal, mapa_p[sym]) for p, sym, wal in pary_p if sym in mapa_p]

    if dp:
        st.subheader({"PL": "Najbardziej opłacalne spółki", "EN": "Most Profitable Opportunities", "ES": "Mejores Oportunidades"}[lang])
        def w_top(it): _, _, _, dr = it; return dr["w"] - dr["od_szczytu"] * 0.2
        def w_zm(it): _, _, _, dr = it; return dr["zm"]
        top3 = sorted(dp, key=w_top, reverse=True)[:3]
        if len(top3) == 3:
            p1, p2, p3 = top3
            for col_p, (tyt, (no, to, wo, ro), kol, wys, marg) in zip(st.columns(3), [("2.", p2, "#848E9C", "115px", "25px"), ("1.", p1, "#FCD535", "145px", "0px"), ("3.", p3, "#B45309", "100px", "40px")]):
                co, walo = przelicz_kwote(ro["cena"], wo, wal_wybr, kursy)
                col_p.markdown(f"<div style='margin-top:{marg}; height:{wys}; background:{card_bg}; border:1px solid {kol}; border-top:4px solid {kol}; border-radius:8px; padding:6px; text-align:center; display:flex; flex-direction:column; justify-content:center;'><b style='color:{kol}'>{tyt}</b><b>{tlumacz_nazwe(no, lang)}</b><small>{co:.2f} {walo}</small><b style='color:#0ECB81'>{ro['w']}%</b></div>", unsafe_allow_html=True)

        pz = int((sum(1 for _, _, _, r in dp if r["zm"] >= 0) / len(dp)) * 100)
        lbl_sk = {"PL": "Skaner rynku", "EN": "Market Breadth", "ES": "Amplitud de Mercado"}[lang]
        st.write(f"**{lbl_sk}:** ▲ **{pz}%** | ▼ **{100-pz}%**")
        st.progress(pz / 100)
        pzm = sorted(dp, key=w_zm, reverse=True)
        top_up = "  •  ".join(f"{tlumacz_nazwe(no, lang)} ({ro['zm']:+.2f}%)" for no, _, _, ro in pzm[:2])
        top_dn = "  •  ".join(f"{tlumacz_nazwe(no, lang)} ({ro['zm']:+.2f}%)" for no, _, _, ro in pzm[-2:])
        st.markdown(f"<div style='background:{card_bg}; border:1px solid #2B3139; border-radius:8px; padding:10px 14px; margin-bottom:12px; font-size:13px;'><div><span style='color:#0ECB81; font-weight:700;'>▲ Top 24h +:</span> {top_up}</div><div><span style='color:#F6465D; font-weight:700;'>▼ Top 24h -:</span> {top_dn}</div></div>", unsafe_allow_html=True)

    f1, f2, f3 = st.columns(3)
    szukaj = f1.text_input({"PL": "Szukaj:", "EN": "Search:", "ES": "Buscar:"}[lang])
    f_opts = {"PL": ["Wszystkie", "Pewniaki 70%+", "Na zielono dziś", "Promocja >15%", "Niskie ryzyko"], "EN": ["All", "Strong 70%+", "Green today", "Discount >15%", "Low risk"], "ES": ["Todos", "Fuertes 70%+", "En verde hoy", "Descuento >15%", "Bajo riesgo"]}[lang]
    filtr_szybki = f2.selectbox({"PL": "Filtr:", "EN": "Filter:", "ES": "Filtro:"}[lang], f_opts)
    if f3.button({"PL": "Losuj spółkę", "EN": "Random", "ES": "Aleatorio"}[lang]):
        st.session_state["los"] = random.choice(list(WSZYSTKIE.keys()))
    if "los" in st.session_state and not szukaj:
        wl = st.session_state["los"]
        kafelek_fn(wl, WSZYSTKIE[wl][0], WSZYSTKIE[wl][1], h_auto, "los")

    s_opts = {"PL": ["Domyślnie", "Pewność AI", "Szansa wzrostu", "Wzrost 24h", "Alfabetycznie"], "EN": ["Default", "AI Confidence", "Rise %", "24h Gain", "A-Z"], "ES": ["Por defecto", "Confianza IA", "Prob. Subida", "Cambio 24h", "A-Z"]}[lang]
    srt = st.selectbox({"PL": "Sortuj:", "EN": "Sort:", "ES": "Ordenar:"}[lang], s_opts)
    kat_l = list(KAT_MAP.values())
    wyb_l = st.multiselect({"PL": "Kategorie:", "EN": "Categories:", "ES": "Categorías:"}[lang], kat_l, default=kat_l[:1])
    wyb_k = [KAT_REV[l] for l in wyb_l] if wyb_l else list(KATEGORIE.keys())

    if szukaj:
        f = szukaj.strip().lower()
        lp = [(k, v) for k, v in WSZYSTKIE.items() if f in k.lower() or f in tlumacz_nazwe(k, "EN").lower() or f in tlumacz_nazwe(k, "ES").lower() or f in v[0].lower()]
    else:
        pol = {}
        for k in wyb_k: pol.update(KATEGORIE.get(k, {}))
        lp = list(pol.items())

    limit_poz = st.slider({"PL": "Liczba pozycji:", "EN": "Count:", "ES": "Cantidad:"}[lang], 1, max(2, len(lp)), min(10, len(lp))) if len(lp) > 1 else 1
    mapa_lp = pobierz_wiele_z_cache([t for _, (t, _) in lp])

    def s_key(it):
        naz, (sym, _) = it
        if srt in ["A-Z", "Alfabetycznie"]: return tlumacz_nazwe(naz, lang)
        d = mapa_lp.get(sym)
        if not d: return (-999, -999) if srt in ["AI Confidence", "Pewność AI", "Confianza IA"] else -999
        if srt in ["AI Confidence", "Pewność AI", "Confianza IA"]: return (max(d["w"], d["s"]), d["trafnosc"])
        return d["w"] if srt in ["Rise %", "Szansa wzrostu", "Prob. Subida"] else d["zm"]

    if srt not in ["Default", "Domyślnie", "Por defecto"]:
        lp = sorted(lp, key=s_key, reverse=(srt not in ["A-Z", "Alfabetycznie"]))

    for n, (t, w) in lp[:limit_poz]:
        rc = mapa_lp.get(t)
        if not rc: continue
        if filtr_szybki == f_opts[1] and max(rc["w"], rc["s"]) < 70: continue
        if filtr_szybki == f_opts[2] and rc["zm"] <= 0: continue
        if filtr_szybki == f_opts[3] and rc["od_szczytu"] > -15.0: continue
        if filtr_szybki == f_opts[4] and rc["atr_pct"] >= 1.8: continue
        kafelek_fn(n, t, w, h_auto, "rynki")
def render_pozostale(tn, tc, tkalk, t2, t3, t4, lang, wal_wybr, kursy, h_auto, kafelek_fn, widok_porownaj_fn):
    h_auto = _stan(h_auto)
    with tn:
        st.subheader({"PL": "Najgorętsze newsy i prognozy dnia", "EN": "Hottest News & AI Outlook", "ES": "Noticias Destacadas y Pronóstico IA"}[lang])
        kand = ["Orlen", "PKO BP", "CD Projekt", "KGHM", "Dino Polska", "XTB", "Nvidia", "Apple", "Tesla", "Microsoft", "Bitcoin", "Ethereum", "Solana", "Złoto"]
        pary_n = [(k, WSZYSTKIE[k][0], WSZYSTKIE[k][1]) for k in kand if k in WSZYSTKIE]
        mapa_n = pobierz_wiele_z_cache([sym for _, sym, _ in pary_n])
        wyn = [(k, sym, wal, mapa_n[sym]) for k, sym, wal in pary_n if sym in mapa_n]
        for idx, (nazwa, sym, wal, r) in enumerate(sorted(wyn, key=lambda x: x[3]["w"], reverse=True)[:5], 1):
            cw, ww = przelicz_kwote(r["cena"], wal, wal_wybr, kursy)
            up_t, dn_t = buduj_opis(nazwa, r, lang)
            est_p = r["atr_pct"] * (0.45 + (r["w"] / 100.0) * 0.55)
            est_k = cw * (est_p / 100.0)
            with st.container(border=True):
                st.markdown(f"### #{idx} {tlumacz_nazwe(nazwa, lang)} — **{r['w']}%** (`{r['zgodnosc']}/4`)")
                st.write(f"**{cw:.2f} {ww}** ({r['zm']:+.2f}%) | {'Prognoza' if lang=='PL' else ('Target move' if lang=='EN' else 'Mov. est.')}: **+{est_p:.2f}% (+{est_k:.2f} {ww})** | RSI: {r['rsi']:.0f}")
                st.markdown(f"<div style='border-left:3px solid #0ECB81; padding-left:10px; margin:6px 0;'>▲ {up_t}</div>", unsafe_allow_html=True)
                st.markdown(f"<div style='border-left:3px solid #F6465D; padding-left:10px; margin:6px 0;'>▼ {dn_t}</div>", unsafe_allow_html=True)
                if r["news"]: st.caption(f"Headline: {r['news']}")

    with tc:
        widok_porownaj_fn(lang)

    with tkalk:
        st.subheader({"PL": "Kalkulator Zysku Składanego", "EN": "Compound Interest Calculator", "ES": "Calculadora de Interés Compuesto"}[lang])
        c1, c2 = st.columns(2)
        start_k = c1.number_input({"PL": "Kapitał startowy:", "EN": "Initial capital:", "ES": "Capital inicial:"}[lang], 0, 1000000, 1000, 100)
        mies_k = c2.number_input({"PL": "Dopłata miesięczna:", "EN": "Monthly deposit:", "ES": "Aporte mensual:"}[lang], 0, 100000, 500, 50)
        c3, c4 = st.columns(2)
        lata = c3.slider({"PL": "Okres (lata):", "EN": "Years:", "ES": "Años:"}[lang], 1, 30, 5)
        proc = c4.slider({"PL": "Roczny zwrot (%):", "EN": "Annual return (%):", "ES": "Retorno anual (%):"}[lang], 1, 25, 8)
        historia_kap, wplaty = [], []
        kap, wpl = float(start_k), float(start_k)
        for m in range(1, lata * 12 + 1):
            kap = kap * (1 + (proc / 100.0) / 12.0) + mies_k
            wpl += mies_k
            if m % 12 == 0:
                historia_kap.append(round(kap, 2))
                wplaty.append(round(wpl, 2))
        st.metric({"PL": "Kapitał końcowy", "EN": "Final balance", "ES": "Capital final"}[lang], f"{kap:,.2f} {wal_wybr}", f"+{(kap - wpl):,.2f} {wal_wybr}")
        st.area_chart(pd.DataFrame({"Kapitał / Capital": historia_kap, "Wpłaty / Deposits": wplaty}, index=[f"{i}Y" for i in range(1, lata + 1)]), height=210)

    with t2:
        ul = [u for u in h_auto["ulubione"] if u in WSZYSTKIE]
        if not ul:
            st.info({"PL": "Przypnij rynki gwiazdką ☆", "EN": "Pin markets with ☆", "ES": "Fija mercados con ☆"}[lang])
        else:
            for u in ul:
                kafelek_fn(u, WSZYSTKIE[u][0], WSZYSTKIE[u][1], h_auto, "ulub")

    with t3:
        st.metric("Streak", f"{h_auto['seria']} {'dni' if lang=='PL' else ('days' if lang=='EN' else 'días')}")
        st.caption({"PL": "System automatycznie rozlicza prognozy co 24h (ruchy >= 5%) i pokazuje poniżej, co AI trafiło, a czego nie zgadło.", "EN": "System evaluates forecasts every 24h (moves >= 5%) and lists hits vs misses below.", "ES": "El sistema evalúa pronósticos cada 24h (movimientos >= 5%) y muestra aciertos y fallos abajo."}[lang])
        for w in h_auto["wpisy"]:
            status_lbl = ("ROZLICZONY" if lang=="PL" else ("DONE" if lang=="EN" else "EVALUADO")) if w.get("rozliczony") else ("W TOKU (24H)" if lang=="PL" else ("PENDING (24H)" if lang=="EN" else "EN CURSO (24H)"))
            with st.expander(f"📅 {w['data']} — {status_lbl}", expanded=True):
                if w.get("rozliczony"):
                    trafione = {k: v for k, v in w["p"].items() if v.get("wynik") == "TRAFIONE"}
                    nietrafione = {k: v for k, v in w["p"].items() if v.get("wynik") == "NIETRAFIONE"}
                    if trafione:
                        st.markdown(f"**✅ {'Co AI trafiło' if lang=='PL' else ('AI Hits' if lang=='EN' else 'Aciertos IA')} ({len(trafione)}):**")
                        for rn, pd_ in trafione.items():
                            kier = ("WZROST" if pd_.get("wp", 50) >= 50 else "SPADEK") if lang=="PL" else ("RISE" if pd_.get("wp", 50) >= 50 else "DROP")
                            st.write(f"- **{tlumacz_nazwe(rn, lang)}**: AI prognozowało {kier} ({pd_.get('wp')}%) → realny ruch **{pd_.get('zmiana'):+.2f}%**")
                    if nietrafione:
                        st.markdown(f"**❌ {'Czego AI nie zgadło' if lang=='PL' else ('AI Misses' if lang=='EN' else 'Fallos IA')} ({len(nietrafione)}):**")
                        for rn, pd_ in nietrafione.items():
                            kier = ("WZROST" if pd_.get("wp", 50) >= 50 else "SPADEK") if lang=="PL" else ("RISE" if pd_.get("wp", 50) >= 50 else "DROP")
                            st.write(f"- **{tlumacz_nazwe(rn, lang)}**: AI prognozowało {kier} ({pd_.get('wp')}%) → realny ruch **{pd_.get('zmiana'):+.2f}%**")
                    if not trafione and not nietrafione:
                        st.info({"PL": "Brak ruchów >= 5% w tym oknie 24h (neutralna sesja).", "EN": "No moves >= 5% in this 24h window.", "ES": "Sin movimientos >= 5% en estas 24h."}[lang])
                else:
                    st.write(f"**⏳ {'Obserwowane aktywa (oczekiwanie na 24h)' if lang=='PL' else ('Monitored assets (waiting 24h)' if lang=='EN' else 'Activos monitoreados (esperando 24h)')}:**")
                    for rn, pd_ in list(w["p"].items())[:8]:
                        kier = ("WZROST" if pd_.get("wp", 50) >= 50 else "SPADEK") if lang=="PL" else ("RISE" if pd_.get("wp", 50) >= 50 else "DROP")
                        st.write(f"- {tlumacz_nazwe(rn, lang)}: start `{pd_.get('c')}` | prognoza AI: **{kier} {pd_.get('wp')}%**")

      with t4:
        st.subheader({"PL": "O aplikacji Szansa na sukces v1.5", "EN": "About Szansa na sukces v1.5", "ES": "Acerca de Szansa na sukces v1.5"}[lang])
        with st.container(border=True):
            if lang == "PL":
                st.markdown("""### Co nowego w v1.5?
* **Natychmiastowy dyskowy cache (`baza_cache.py`) + praca w tle:** Otwieranie w 0.1s i odświeżanie 145 rynków w tle.
* **Ulepszone AI v1.5:** Selekcja 10 najlepszych cech dla każdej spółki, kontekst całego rynku (*Market Regime*), trening 1D + 5D, wskaźnik zgodności modeli (`4/4`) oraz wygładzanie skoków.
* **3 Języki (PL / EN / ES):** Pełne tłumaczenie interfejsu i nazw aktywów na polski, angielski i hiszpański.
* **Korelacja rynków, Kalkulator Zysku Składanego i Raport Trafień AI:** Pełna weryfikacja prognoz 24h.""")
            elif lang == "EN":
                st.markdown("""### What's New in v1.5?
* **Instant Disk Cache (`baza_cache.py`) + Background Sync:** 0.1s startup and background refresh for all 145 markets.
* **Upgraded AI v1.5:** Top-10 feature selection per asset, global Market Regime context, 1D+5D training, model consensus (`4/4`), and EMA smoothing.
* **3 Languages (PL / EN / ES):** Full interface and asset translation.
* **Market Correlation, Compound Calculator & AI Hit/Miss Log:** Full 24h verification.""")
            else:
                st.markdown("""### Novedades en v1.5
* **Caché instantánea en disco (`baza_cache.py`) + Segundo plano:** Inicio en 0.1s y actualización automática de 145 mercados.
* **IA Mejorada v1.5:** Selección de las 10 mejores características, contexto global del mercado, entrenamiento 1D+5D, consenso de modelos (`4/4`) y suavizado EMA.
* **3 Idiomas (PL / EN / ES):** Traducción completa de la interfaz y activos.
* **Correlación, Calculadora y Registro de Aciertos IA.**""")

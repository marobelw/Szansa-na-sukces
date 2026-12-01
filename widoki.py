import pandas as pd
import streamlit as st
from rynki import KATEGORIE, tlumacz_nazwe
from silnik import WSZYSTKIE, analizuj, przelicz_kwote

def widok_gora_i_lista(wybrane_kat, szukaj, pewn, srt, en, h_auto, wal_wybr, kursy, kafelek_fn):
    probka = ["Orlen", "PKO BP", "CD Projekt", "KGHM", "Dino Polska", "XTB", "Nvidia", "Apple", "Tesla", "Microsoft", "Bitcoin", "Ethereum", "Solana", "Złoto"]
    dp = []
    for p in probka:
        t_p, w_p = WSZYSTKIE.get(p)
        if r := analizuj(t_p):
            dp.append((p, t_p, w_p, r))

    if dp:
        st.subheader("🏆 Most Profitable Opportunities" if en else "🏆 Najbardziej opłacalne spółki")
        def w_top(it):
            _, _, _, dr = it
            od_sz = 0.0 if (dr["od_szczytu"] != dr["od_szczytu"]) else dr["od_szczytu"]
            return dr["w"] - od_sz * 0.2
        def w_zm(it):
            _, _, _, dr = it
            return 0.0 if (dr["zm"] != dr["zm"]) else dr["zm"]

        top3 = sorted(dp, key=w_top, reverse=True)[:3]
        if len(top3) == 3:
            p1, p2, p3 = top3
            podium = [("🥈 2", p2, "#94A3B8", "130px", "26px"), ("🥇 1", p1, "#F59E0B", "165px", "0px"), ("🥉 3", p3, "#B45309", "115px", "41px")]
            for col_p, (tyt, (no, to, wo, ro), kol, wys, marg) in zip(st.columns(3), podium):
                co, walo = przelicz_kwote(ro["cena"], wo, wal_wybr, kursy)
                c_html = f"<div style='font-size:13px; opacity:0.85; margin:3px 0;'>{co:.2f} {walo}</div>" if (co == co and co > 0) else ""
                col_p.markdown(f"<div style='margin-top:{marg}; height:{wys}; background:#0F172A; border:2px solid {kol}; border-radius:14px 14px 6px 6px; padding:8px; text-align:center; display:flex; flex-direction:column; justify-content:center;'><div style='font-weight:800; color:{kol};'>{tyt}</div><div style='font-weight:800; color:#fff;'>{tlumacz_nazwe(no, en)}</div>{c_html}<div style='color:#10B981; font-weight:800;'>{ro['w']}%</div></div>", unsafe_allow_html=True)
            st.write("")

        pz = int((sum(1 for _, _, _, r in dp if r["zm"] >= 0) / len(dp)) * 100)
        st.write(f"**{'Scanner' if en else 'Skaner'}:** 🟢 **{pz}%** | 🔴 **{100-pz}%**")
        st.progress(pz / 100)
        pzm = sorted(dp, key=w_zm, reverse=True)
        m1, m2 = st.columns(2)
        m1.write("**Top 24h +:** " + ", ".join(f"{tlumacz_nazwe(no, en)} ({(0.0 if ro['zm']!=ro['zm'] else ro['zm']):+.2f}%)" for no, _, _, ro in pzm[:2]))
        m2.write("**Top 24h -:** " + ", ".join(f"{tlumacz_nazwe(no, en)} ({(0.0 if ro['zm']!=ro['zm'] else ro['zm']):+.2f}%)" for no, _, _, ro in pzm[-2:]))
        st.divider()

    if "los" in st.session_state and not szukaj:
        wl = st.session_state["los"]
        t_wl, w_wl = WSZYSTKIE.get(wl)
        kafelek_fn(wl, t_wl, w_wl, h_auto, "los")

    if szukaj:
        f = szukaj.strip().lower()
        zn = {k: v for k, v in WSZYSTKIE.items() if f in k.lower() or f in tlumacz_nazwe(k, True).lower() or f in next(iter(v)).lower()}
        lp = list(zn.items()) if zn else [(szukaj.upper(), (szukaj.strip().upper(), ""))]
    else:
        pol = {}
        for k in wybrane_kat:
            pol.update(KATEGORIE.get(k, {}))
        lp = list(pol.items())
        if len(lp) > 1:
            lp = lp[:st.slider("Count:" if en else "Liczba pozycji:", 1, len(lp), min(12, len(lp)))]

    def klucz(item):
        nazwa, para = item
        if srt in ["A-Z", "Alfabetycznie"]: return tlumacz_nazwe(nazwa, en)
        sym, _ = para
        d = analizuj(sym)
        if not d: return -999
        return d["w"] if srt in ["Rise %", "Szansa wzrostu"] else (0.0 if d["zm"] != d["zm"] else d["zm"])

    if srt not in ["Default", "Domyślnie"]:
        lp = sorted(lp, key=klucz, reverse=(srt not in ["A-Z", "Alfabetycznie"]))

    for n, (t, w) in lp:
        if pewn and (not analizuj(t) or max(analizuj(t)["w"], analizuj(t)["s"]) < 70): continue
        kafelek_fn(n, t, w, h_auto, "rynki")

def widok_newsy(en, wal_wybr, kursy):
    st.subheader("🔥 Hottest News & Market Outlook" if en else "🔥 Najgorętsze newsy i prognozy dnia")
    kand = ["Orlen", "PKO BP", "CD Projekt", "KGHM", "Dino Polska", "XTB", "Nvidia", "Apple", "Tesla", "Microsoft", "Bitcoin", "Ethereum", "Solana", "Złoto"]
    wyn = []
    for k in kand:
        if k in WSZYSTKIE:
            sym_k, wal_k = WSZYSTKIE.get(k)
            if r := analizuj(sym_k):
                wyn.append((k, sym_k, wal_k, r))

    def szansa_sort(item):
        _, _, _, dane_r = item
        return dane_r["w"]

    top5 = sorted(wyn, key=szansa_sort, reverse=True)[:5]
    for idx, (nazwa, sym, wal, r) in enumerate(top5, 1):
        wysw = tlumacz_nazwe(nazwa, en)
        cw, ww = przelicz_kwote(r["cena"], wal, wal_wybr, kursy)
        zm_v = 0.0 if (r["zm"] != r["zm"]) else r["zm"]
        od_sz = 0.0 if (r["od_szczytu"] != r["od_szczytu"]) else r["od_szczytu"]
        with st.container(border=True):
            st.markdown(f"### #{idx} {wysw} — **{r['w']}%** {'rise chance' if en else 'szansy na wzrost'}")
            st.write(f"**{'Price' if en else 'Kurs'}:** {cw:.2f} {ww} ({zm_v:+.2f}%) | **RSI:** {r['rsi']:.0f} | **{'Volume' if en else 'Obroty'}:** {r['vol_ratio']:.2f}x")
            if en:
                st.write(f"**Why {wysw} can rise today:** Model shows **{r['w']}%** upside chance. Trading **{abs(od_sz):.1f}%** {'below' if od_sz < 0 else 'above'} 6m high. Drivers: _{', '.join(r['pw_en']) or 'stable momentum'}_.")
            else:
                st.write(f"**Dlaczego {wysw} ma dziś największe szanse pójść w górę:** Model wylicza **{r['w']}%** szans na wzrost w 24h. Kurs jest **{abs(od_sz):.1f}%** {'poniżej' if od_sz < 0 else 'powyżej'} szczytu z 6M. Główne sygnały: _{', '.join(r['pw_pl']) or 'stabilny impet'}_.")
            if r["news"]:
                st.info(f"📰 {r['news']}")

def widok_porownaj(en):
    st.subheader("Compare 2 markets (30d %)" if en else "Porównaj 2 rynki (zmiana % z 30 dni)")
    nw = list(WSZYSTKIE.keys())
    c1, c2 = st.columns(2)
    wa = c1.selectbox("A:", nw, 0, format_func=lambda x: tlumacz_nazwe(x, en))
    wb = c2.selectbox("B:", nw, 1, format_func=lambda x: tlumacz_nazwe(x, en))
    ra, rb = analizuj(next(iter(WSZYSTKIE[wa]))), analizuj(next(iter(WSZYSTKIE[wb])))
    if ra and rb:
        sa, sb = ra["h30"], rb["h30"]
        na, nb = tlumacz_nazwe(wa, en), tlumacz_nazwe(wb, en)
        st.line_chart(pd.DataFrame({na: ((sa / float(next(iter(sa)))) - 1) * 100, nb: ((sb / float(next(iter(sb)))) - 1) * 100}), height=210)
        p1, p2 = st.columns(2)
        p1.metric(na, f"{ra['w']}%", f"{(0.0 if ra['zm']!=ra['zm'] else ra['zm']):+.2f}%")
        p2.metric(nb, f"{rb['w']}%", f"{(0.0 if rb['zm']!=rb['zm'] else rb['zm']):+.2f}%")

def widok_reszta(t2, t3, t4, h_auto, en, kafelek_fn):
    with t2:
        ul = [u for u in h_auto["ulubione"] if u in WSZYSTKIE]
        if not ul:
            st.info("Pin markets with ☆" if en else "Przypnij rynki gwiazdką ☆")
        else:
            wu = [r for u in ul if (r := analizuj(next(iter(WSZYSTKIE[u]))))]
            if wu:
                st.metric("Avg rise chance" if en else "Średnia szansa wzrostu", f"{int(sum(x['w'] for x in wu) / len(wu))}%")
            for u in ul:
                su, wu_wal = WSZYSTKIE[u]
                kafelek_fn(u, su, wu_wal, h_auto, "ulub")

    with t3:
        st.metric("Streak", f"{h_auto['seria']} {'days' if en else 'dni'}")
        st.caption("Evaluates all 145 markets every 24h (moves >= 5%)." if en else "Automat rozlicza 145 rynków co 24h (ruchy >= 5%).")
        for w in h_auto["wpisy"]:
            st.write(f"**{w['data']}** — `{'DONE' if (en and w.get('rozliczony')) else ('ROZLICZONY' if w.get('rozliczony') else '24H')}`")
            if w.get("rozliczony"):
                r5 = {k: v for k, v in w["p"].items() if "wynik" in v}
                for rn, pd_ in r5.items():
                    st.write(f"- {tlumacz_nazwe(rn, en)}: {pd_.get('wp')}% -> {pd_.get('zmiana')}% ({pd_.get('wynik')})")
                if not r5:
                    st.write("- No moves >= 5%." if en else "- Brak ruchów >= 5%.")
            else:
                st.write(f"- {'Monitored assets' if en else 'Monitorowane rynki'}: {len(w['p'])} ({'waiting 24h' if en else 'oczekiwanie na 24h'})")

    with t4:
        if en:
            st.subheader("About Szansa na sukces")
            st.write("**Szansa na sukces** is a personal market analytics simulator covering **145 global and Polish assets** across 5 categories: Polish Market (70), US Giants (30), Cryptocurrencies (15), Commodities & Indices (15), and Currencies (15).")
            with st.container(border=True):
                st.markdown("### 🚀 What's New in the Latest Update")
                st.markdown("* **145 Markets:** Added 35 new assets (10 Polish stocks, 10 US giants, 10 commodities/indices, 5 currencies).\n* **Winners Podium & Scanner:** 3-step podium, live green/red market scanner, and Lucky Pick button.\n* **Hottest News Tab:** Detailed 24h upside explanations and market headlines.\n* **Comparison, Sorting & Notes:** Compare 2 markets on a 30d % chart, sort lists, and save personal notes.\n* **Flexible Calculator & 6m Peak:** Profit/loss simulator (-20% to +50%), exact unit counter, 6m peak distance, and volume indicator.\n* **3 Currencies & PL/EN:** Instant PLN / USD / EUR conversion and full language toggle.")
            st.markdown("**How the engine works:**\n* **Machine Learning (Random Forest):** Trains on 6 months of historical returns.\n* **Technical Indicators:** Evaluates 5d/15d averages, RSI, and news sentiment.\n* **24h Automated Streak:** Tracks moves >= 5% across all 145 markets.")
            st.warning("Disclaimer: Educational simulator only. Not financial advice.")
        else:
            st.subheader("O aplikacji Szansa na sukces")
            st.write("**Szansa na sukces** to osobisty symulator analityczny monitorujący **145 rynków** w 5 kategoriach: Polski rynek (70), Amerykańskie giganty (30), Kryptowaluty (15), Surowce i indeksy (15) oraz Waluty (15).")
            with st.container(border=True):
                st.markdown("### 🚀 Co nowego w najnowszej aktualizacji?")
                st.markdown("* **Baza powiększona do 145 rynków:** Dodano 35 nowych pozycji (10 polskich spółek, 10 gigantów z USA, 10 surowców i indeksów oraz 5 nowych walut).\n* **Podium okazji i Skaner rynku:** Schodkowe podium 3 najbardziej opłacalnych spółek, skaner nastrojów (zielone vs czerwone) oraz przycisk losowania (🎲 Losuj).\n* **Zakładka „🔥 Najgorętsze newsy”:** Szczegółowe omówienie rynków z największą szansą wzrostu.\n* **Porównywarka, sortowanie i notatki:** Zestawianie 2 spółek na wykresie 30 dni, sortowanie po szansie/wzroście/A-Z oraz własne notatki.\n* **Rozbudowany kalkulator i szczyt 6M:** Suwak od -20% do +50%, przelicznik sztuk, odległość od szczytu 6M oraz wskaźnik obrotów.\n* **3 waluty i pełny tryb PL / EN:** Przeliczanie na PLN / USD / EUR oraz wielokrotny wybór kategorii.")
            st.markdown("**Jak działa silnik analityczny:**\n* **Uczenie maszynowe (Random Forest):** Analizuje 6 miesięcy historii notowań.\n* **Wskaźniki techniczne i newsy:** Bada średnie 5d/15d, wskaźnik RSI oraz sentyment nagłówków.\n* **Automatyczny Streak 24h:** Rozlicza ruchy >= 5% na wszystkich 145 rynkach.")
            st.warning("Uwaga: Narzędzie ma charakter wyłącznie edukacyjny i nie stanowi porady inwestycyjnej.")

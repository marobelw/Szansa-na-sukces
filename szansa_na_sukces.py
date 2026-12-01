import os, shutil, certifi
from datetime import datetime
os.makedirs("C:/Temp", exist_ok=True)
shutil.copyfile(certifi.where(), "C:/Temp/cacert.pem")
os.environ["CURL_CA_BUNDLE"] = "C:/Temp/cacert.pem"
os.environ["SSL_CERT_FILE"] = "C:/Temp/cacert.pem"

import streamlit as st
from rynki import KATEGORIE, tlumacz_nazwe, tlumacz_kat
from baza_cache import status_cache, uruchom_w_tle
from ai_silnik import WSZYSTKIE, inicjuj_silnik, pelna_aktualizacja_cache, pobierz_z_cache, automat_serii, zapisz, pobierz_kursy_walut, przelicz_kwote, buduj_opis
from wykresy import wykres_warstwowy, widok_heatmapa, widok_porownaj
from zakladki import render_glowna, render_pozostale

st.set_page_config(page_title="Szansa na sukces", page_icon="📈", layout="centered")
st.markdown("<div id='top_anchor'></div>", unsafe_allow_html=True)

inicjuj_silnik()

c1, c2, c3, c4 = st.columns(4)
c1.markdown("### Szansa na sukces")
if c2.button("🔄 Sync"):
    uruchom_w_tle(lambda: pelna_aktualizacja_cache(tylko_liderzy=False), wymus=True)
    st.rerun()
jasny = c3.toggle("☀️", value=False)
lang = c4.selectbox("Lang", ["PL", "EN", "ES"], label_visibility="collapsed")

KAT_MAP = {k: f"{tlumacz_kat(k, lang)} ({len(v)})" for k, v in KATEGORIE.items()}
KAT_REV = {v: k for k, v in KAT_MAP.items()}

waluta_wybrana = st.radio({"PL": "Waluta:", "EN": "Currency:", "ES": "Moneda:"}[lang], ["PLN", "USD", "EUR"], horizontal=True)
kursy = pobierz_kursy_walut()

bg, fg, card_bg, brd = ("#F3F4F6", "#111827", "#FFFFFF", "#D1D5DB") if jasny else ("#0B0E11", "#EAECEF", "#181A20", "#2B3139")
st.markdown(f"""<style>
.stApp{{background:{bg};color:{fg};font-variant-numeric:tabular-nums}}
.status-bar{{background:{card_bg};border:1px solid {brd};border-radius:8px;padding:10px 14px;margin-bottom:10px;display:flex;justify-content:space-between;align-items:center;font-size:13px}}
.tbar{{background:{card_bg};padding:8px 12px;border-radius:8px;border:1px solid {brd};margin-bottom:12px;overflow:hidden;white-space:nowrap;font-size:13px}}
.tmove{{display:inline-block;animation:mq 24s linear infinite}}
@keyframes mq{{0%{{transform:translateX(60%)}}100%{{transform:translateX(-100%)}}}}
.cup{{background:{card_bg};border:1px solid {brd};border-left:4px solid #0ECB81;border-radius:10px;padding:14px;margin-bottom:12px}}
.cdn{{background:{card_bg};border:1px solid {brd};border-left:4px solid #F6465D;border-radius:10px;padding:14px;margin-bottom:12px}}
.bnum{{font-size:24px;font-weight:700}}
.pup{{background:rgba(14,203,129,.14);color:#0ECB81;padding:2px 8px;border-radius:4px;font-weight:700;font-size:13px}}
.pdn{{background:rgba(246,70,93,.14);color:#F6465D;padding:2px 8px;border-radius:4px;font-weight:700;font-size:13px}}
.top-btn{{position:fixed;bottom:18px;right:18px;background:#FCD535;color:#0B0E11;padding:8px 13px;border-radius:8px;font-weight:800;text-decoration:none;z-index:999;box-shadow:0 4px 12px rgba(0,0,0,0.4)}}
</style><a href='#top_anchor' class='top-btn'>↑ TOP</a>""", unsafe_allow_html=True)

got, wsz, godz_c, w_toku = status_cache(len(WSZYSTKIE))
stan_txt = ("SYNCING..." if w_toku else "READY")
st.markdown(f"<div class='status-bar'><span><b>CACHE: {got}/{wsz} {stan_txt}</b> • {godz_c}</span><span>🕒 <b>{datetime.now().strftime('%H:%M:%S')}</b></span></div>", unsafe_allow_html=True)

pasek = []
for nb in ["Bitcoin", "Orlen", "Nvidia", "Złoto"]:
    tb, wb = WSZYSTKIE[nb]
    if rb := pobierz_z_cache(tb):
        cp, wd = przelicz_kwote(rb["cena"], wb, waluta_wybrana, kursy)
        pasek.append(f"{tlumacz_nazwe(nb, lang)}: {cp:.2f} {wd} ({rb['zm']:+.2f}%)")
if pasek:
    st.markdown(f"<div class='tbar'><div class='tmove'>{'  |  '.join(pasek)}</div></div>", unsafe_allow_html=True)

baner = st.container()
h_auto = automat_serii()

def ryzyko_etykieta(atr_p):
    if atr_p >= 3.5: return {"PL": "Wysokie ryzyko", "EN": "High Risk", "ES": "Riesgo Alto"}[lang]
    if atr_p >= 1.8: return {"PL": "Średnie ryzyko", "EN": "Medium Risk", "ES": "Riesgo Medio"}[lang]
    return {"PL": "Niskie ryzyko", "EN": "Low Risk", "ES": "Riesgo Bajo"}[lang]
def kafelek(nazwa, tick, wal, stan_h, sek):
    if not (res := pobierz_z_cache(tick)): return
    uid, wysw = f"{sek}_{tick}", tlumacz_nazwe(nazwa, lang)
    cw, ww = przelicz_kwote(res["cena"], wal, waluta_wybrana, kursy)
    wsp_w, _ = przelicz_kwote(res["wsparcie"], wal, waluta_wybrana, kursy)
    opr_w, _ = przelicz_kwote(res["opor"], wal, waluta_wybrana, kursy)
    mn = (cw / res["cena"]) if res["cena"] else 1.0

    cel_akt = stan_h.get("cele", {}).get(nazwa, 0.0)
    if cel_akt > 0 and cw >= cel_akt:
        baner.success(f"TARGET HIT: {wysw} ({cw:.2f} >= {cel_akt:.2f} {ww})")

    st.markdown(f"<div class='{'cup' if res['w']>=50 else 'cdn'}'>", unsafe_allow_html=True)
    c1, c2, c3 = st.columns(3)
    c1.markdown(f"### {wysw}\n<span class='bnum'>{cw:.2f} {ww}</span> <span class='{'pup' if res['zm']>=0 else 'pdn'}'>{res['zm']:+.2f}%</span>", unsafe_allow_html=True)
    lbl_sig = {"PL": "Prognoza 24h", "EN": "24h Signal", "ES": "Señal 24h"}[lang]
    dir_sig = ({"PL": "WZROST", "EN": "RISE", "ES": "SUBIDA"} if res["w"]>=50 else {"PL": "SPADEK", "EN": "DROP", "ES": "BAJADA"})[lang]
    c2.metric(lbl_sig, dir_sig, f"{max(res['w'],res['s'])}% • {ryzyko_etykieta(res['atr_pct'])}")
    jest_u = nazwa in stan_h.get("ulubione", [])
    if c3.button("⭐" if jest_u else "☆", key=f"fav_{uid}"):
        stan_h["ulubione"].remove(nazwa) if jest_u else stan_h["ulubione"].append(nazwa)
        zapisz(stan_h); st.rerun()

    st.progress(res["w"] / 100)
    kierunek = 1.0 if res["w"] >= 50 else -1.0
    sila_ruchu = max(res["w"], res["s"]) / 100.0
    est_proc = kierunek * res["atr_pct"] * (0.45 + sila_ruchu * 0.55)
    est_kwota = cw * (est_proc / 100.0)
    lbl_ruch = {"PL": "Prognozowany ruch", "EN": "Est. move", "ES": "Mov. est."}[lang]
    kol_r = "#0ECB81" if est_proc >= 0 else "#F6465D"
    st.markdown(
        f"{'Wzrost' if lang=='PL' else ('Rise' if lang=='EN' else 'Subida')}: **{res['w']}%** | "
        f"{'Spadek' if lang=='PL' else ('Drop' if lang=='EN' else 'Bajada')}: **{res['s']}%** | "
        f"{lbl_ruch}: <span style='color:{kol_r}; font-weight:700;'>{est_proc:+.2f}% ({est_kwota:+.2f} {ww})</span> | "
        f"AI: **{res['trafnosc']}%** (`{res.get('zgodnosc', 3)}/4`)",
        unsafe_allow_html=True
    )
    if stan_h.get("notatki", {}).get(nazwa): st.caption(f"📝 {stan_h['notatki'][nazwa]}")

    with st.expander({"PL": "Wykres, raport AI, wsparcie/opór i kalkulator", "EN": "Chart, AI report, levels & calculator", "ES": "Gráfico, informe IA, niveles y calculadora"}[lang]):
        zak = st.radio("Range:", ["7D", "30D", "6M"], horizontal=True, key=f"z_{uid}", label_visibility="collapsed")
        seria_w = (res["h7"] if zak == "7D" else (res["h30"] if zak == "30D" else res["h6m"])) * mn
        wykres_warstwowy(seria_w, ww, res["w"] >= 50)
        st.caption(f"Support: {wsp_w:.2f} {ww} | Resistance: {opr_w:.2f} {ww} | 6M: {res['od_szczytu']:+.1f}% | Vol: {res['vol_ratio']:.2f}x")
        up_t, dn_t = buduj_opis(nazwa, res, lang)
        st.markdown(f"<div style='border-left:3px solid #0ECB81; padding-left:10px; margin:6px 0;'>▲ {up_t}</div>", unsafe_allow_html=True)
        st.markdown(f"<div style='border-left:3px solid #F6465D; padding-left:10px; margin:6px 0;'>▼ {dn_t}</div>", unsafe_allow_html=True)
        if res["news"]: st.caption(f"Headline: {res['news']}")

        kc1, kc2 = st.columns(2)
        kw = kc1.number_input(f"Amount ({ww}):", 10, 1000000, 500, 50, key=f"kw_{uid}")
        ps = kc2.slider("Change %:", -20, 50, 5, key=f"ps_{uid}")
        wyn_k = kw * (1 + ps / 100)
        st.write(f"Units: **{(kw/cw if cw>0 else 0):.4f}** • Result: **{wyn_k:.2f} {ww}** ({wyn_k-kw:+.2f} {ww})")

        tc1, tc2 = st.columns(2)
        n_akt = stan_h.get("notatki", {}).get(nazwa, "")
        n_now = tc1.text_input("Note:", value=n_akt, key=f"not_{uid}")
        if n_now != n_akt: stan_h["notatki"][nazwa] = n_now; zapisz(stan_h)
        cel_now = tc2.number_input(f"Target ({ww}):", 0.0, 10000000.0, float(cel_akt), step=1.0, key=f"cel_{uid}")
        if cel_now != cel_akt: stan_h["cele"][nazwa] = cel_now; zapisz(stan_h)
    st.markdown("</div>", unsafe_allow_html=True)

tabs_map = {
    "PL": ["Rynki", "Heatmapa", "Najgorętsze newsy", "Porównaj", "Kalkulator", "Ulubione ⭐", "Seria trafień", "O aplikacji"],
    "EN": ["Markets", "Heatmap", "Hottest News", "Compare", "Calculator", "Favorites ⭐", "Streak", "About"],
    "ES": ["Mercados", "Mapa de Calor", "Noticias", "Comparar", "Calculadora", "Favoritos ⭐", "Racha", "Acerca de"]
}
t1, thm, tn, tc, tkalk, t2, t3, t4 = st.tabs(tabs_map[lang])
with t1: render_glowna(KAT_MAP, KAT_REV, card_bg, lang, h_auto, waluta_wybrana, kursy, kafelek)
with thm: widok_heatmapa(lang)
render_pozostale(tn, tc, tkalk, t2, t3, t4, lang, waluta_wybrana, kursy, h_auto, kafelek, widok_porownaj)

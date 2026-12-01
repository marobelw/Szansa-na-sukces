import pandas as pd
import altair as alt
import streamlit as st
from rynki import KATEGORIE, tlumacz_nazwe, tlumacz_kat
from ai_silnik import WSZYSTKIE, pobierz_z_cache, pobierz_wiele_z_cache

def wykres_warstwowy(seria_cen, wal_txt, wzrasta):
    df_w = pd.DataFrame({"Data": seria_cen.index, "Cena": seria_cen.values})
    kolor = "#0ECB81" if wzrasta else "#F6465D"
    min_y = float(df_w["Cena"].min()) * 0.995
    max_y = float(df_w["Cena"].max()) * 1.005
    chart = alt.Chart(df_w).mark_area(
        line={"color": kolor, "width": 2},
        color=alt.Gradient(gradient="linear", stops=[alt.GradientStop(color=kolor, offset=0), alt.GradientStop(color="rgba(0,0,0,0)", offset=1)], x1=1, x2=1, y1=0, y2=1)
    ).encode(
        x=alt.X("Data:T", title=None, axis=alt.Axis(grid=False, labelColor="#848E9C")),
        y=alt.Y("Cena:Q", title=None, scale=alt.Scale(domain=[min_y, max_y]), axis=alt.Axis(gridColor="#2B3139", labelColor="#848E9C")),
        tooltip=[alt.Tooltip("Data:T", title="Data"), alt.Tooltip("Cena:Q", title=wal_txt, format=".2f")]
    ).properties(height=180).interactive()
    st.altair_chart(chart, use_container_width=True)

def widok_heatmapa(lang):
    tyt = {"PL": "Mapa rynku — Heatmapa (zmiana 24h)", "EN": "Market Heatmap (24h Change)", "ES": "Mapa de Mercado — Mapa de Calor (24h)"}
    st.subheader(tyt[lang])
    kat_wyb = st.selectbox("Sektor:" if lang=="PL" else ("Sector:" if lang=="EN" else "Sector:"), list(KATEGORIE.keys()), format_func=lambda k: tlumacz_kat(k, lang))
    items = list(KATEGORIE.get(kat_wyb, {}).items())[:24]
    mapa = pobierz_wiele_z_cache([sym for _, (sym, _) in items])
    dane_hm = [(tlumacz_nazwe(n, lang), mapa[sym]["zm"], mapa[sym]["w"]) for n, (sym, _) in items if sym in mapa]
    cols = st.columns(3)
    for idx, (wysw, zm, szansa) in enumerate(dane_hm):
        bg = "#065F46" if zm >= 2.0 else ("#047857" if zm >= 0.0 else ("#991B1B" if zm > -2.0 else "#7F1D1D"))
        cols[idx % 3].markdown(
            f"<div style='background:{bg}; border:1px solid #2B3139; border-radius:8px; padding:10px 6px; margin-bottom:8px; text-align:center; color:#EAECEF;'>"
            f"<div style='font-weight:700; font-size:13px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;'>{wysw}</div>"
            f"<div style='font-size:15px; font-weight:800;'>{zm:+.2f}%</div>"
            f"<div style='font-size:11px; opacity:0.85;'>AI: {szansa}%</div></div>",
            unsafe_allow_html=True
        )
def widok_porownaj(lang):
    tyt = {"PL": "Porównaj 2 rynki i Korelację (30 dni)", "EN": "Compare 2 Assets & Correlation (30d)", "ES": "Comparar 2 Activos y Correlación (30d)"}
    st.subheader(tyt[lang])
    nw = list(WSZYSTKIE.keys())
    c1, c2 = st.columns(2)
    wa = c1.selectbox("A:", nw, 0, format_func=lambda x: tlumacz_nazwe(x, lang))
    wb = c2.selectbox("B:", nw, 1, format_func=lambda x: tlumacz_nazwe(x, lang))
    sym_a, _ = WSZYSTKIE[wa]
    sym_b, _ = WSZYSTKIE[wb]
    ra, rb = pobierz_z_cache(sym_a), pobierz_z_cache(sym_b)
    if ra and rb:
        sa, sb = ra["h30"], rb["h30"]
        na, nb = tlumacz_nazwe(wa, lang), tlumacz_nazwe(wb, lang)
        start_a = float(next(iter(sa)))
        start_b = float(next(iter(sb)))
        df_p = pd.DataFrame({
            na: ((sa / start_a) - 1.0) * 100.0,
            nb: ((sb / start_b) - 1.0) * 100.0
        }).dropna()
        st.line_chart(df_p, height=210)
        kor = float(sa.pct_change().corr(sb.pct_change())) if len(sa) > 5 else 0.0
        if kor != kor:
            kor = 0.0
        kor_opis = ("Silna wspólna zależność" if kor > 0.5 else ("Odwrotny ruch" if kor < -0.4 else "Niezależne ruchy")) if lang=="PL" else (("Strong positive correlation" if kor > 0.5 else ("Inverse correlation" if kor < -0.4 else "Low correlation")) if lang=="EN" else ("Fuerte correlación positiva" if kor > 0.5 else ("Correlación inversa" if kor < -0.4 else "Baja correlación")))
        st.info(f"**{'Korelacja' if lang=='PL' else ('Correlation' if lang=='EN' else 'Correlación')}:** `{kor:+.2f}` ({kor_opis})")
        p1, p2 = st.columns(2)
        p1.metric(na, f"{ra['w']}%", f"{ra['zm']:+.2f}%")
        p2.metric(nb, f"{rb['w']}%", f"{rb['zm']:+.2f}%")

import numpy as np
import pandas as pd

def oblicz_wskazniki(df):
    d = df.copy()
    c = d["Close"]
    h = d["High"] if "High" in d.columns else c
    l = d["Low"] if "Low" in d.columns else c
    v = d["Volume"] if "Volume" in d.columns else pd.Series(1.0, index=d.index)

    d["r1"] = c.pct_change(1)
    d["r2"] = c.pct_change(2)
    d["r3"] = c.pct_change(3)
    d["r5"] = c.pct_change(5)
    d["r10"] = c.pct_change(10)
    d["r21"] = c.pct_change(21)
    d["acc"] = d["r3"] - d["r10"] / 3.0

    ema9 = c.ewm(span=9, adjust=False).mean()
    ema21 = c.ewm(span=21, adjust=False).mean()
    sma50 = c.rolling(50).mean()
    d["d_ema9"] = (c - ema9) / ema9
    d["d_ema21"] = (c - ema21) / ema21
    d["d_sma50"] = (c - sma50) / sma50
    d["ema_cross"] = (ema9 - ema21) / ema21

    ema12 = c.ewm(span=12, adjust=False).mean()
    ema26 = c.ewm(span=26, adjust=False).mean()
    macd = ema12 - ema26
    sig = macd.ewm(span=9, adjust=False).mean()
    d["macd_hist"] = (macd - sig) / c

    diff = c.diff()
    up = diff.where(diff > 0, 0.0)
    dn = -diff.where(diff < 0, 0.0)
    d["rsi7"] = 100.0 - (100.0 / (1.0 + (up.rolling(7).mean() / dn.rolling(7).mean().replace(0, np.nan))))
    d["rsi14"] = 100.0 - (100.0 / (1.0 + (up.rolling(14).mean() / dn.rolling(14).mean().replace(0, np.nan))))

    low14 = l.rolling(14).min()
    high14 = h.rolling(14).max()
    rng14 = (high14 - low14).replace(0, np.nan)
    d["stoch_k"] = ((c - low14) / rng14) * 100.0
    d["stoch_d"] = d["stoch_k"].rolling(3).mean()

    sma20 = c.rolling(20).mean()
    std20 = c.rolling(20).std().replace(0, np.nan)
    upper = sma20 + 2.0 * std20
    lower = sma20 - 2.0 * std20
    d["bb_pos"] = (c - lower) / (upper - lower).replace(0, np.nan)
    d["bb_width"] = (upper - lower) / sma20

    tr = pd.concat([(h - l), (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(axis=1)
    d["atr_pct"] = tr.rolling(14).mean() / c

    obv = (np.sign(c.diff()).fillna(0) * v).cumsum()
    d["obv_slope"] = obv.pct_change(5).replace([np.inf, -np.inf], 0.0).fillna(0.0)
    v_mean = v.rolling(20).mean().replace(0, np.nan)
    d["vol_rel"] = (v / v_mean).fillna(1.0)

    wsparcie = float(l.tail(20).min())
    opor = float(h.tail(20).max())

    d["Cel1"] = (c.shift(-1) > c).astype(int)
    d["Cel5"] = (c.shift(-5) > c).astype(int)
    cechy = [
        "r1", "r2", "r3", "r5", "r10", "r21", "acc",
        "d_ema9", "d_ema21", "d_sma50", "ema_cross", "macd_hist",
        "rsi7", "rsi14", "stoch_k", "stoch_d",
        "bb_pos", "bb_width", "atr_pct", "obv_slope", "vol_rel"
    ]
    return d, cechy, wsparcie, opor

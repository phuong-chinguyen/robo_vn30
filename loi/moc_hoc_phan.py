"""Mốc nghiệm thu theo slide Buổi 5 (đề cương mục 4.5): RS, giá so với đỉnh, công tắc M, CASI."""
from __future__ import annotations

import os

import numpy as np
import pandas as pd


def rs_demo(R: pd.DataFrame, t) -> pd.Series:
    """RS theo biến thể lợi suất gộp của demo: H = 2 R3 + R6 + R9 + R12, xếp hạng mọi mã đủ 12 tháng."""
    t = pd.Period(t, "M")
    Rk = lambda k: (1 + R.loc[:t].tail(k)).prod(skipna=False) - 1
    H = (2 * Rk(3) + Rk(6) + Rk(9) + Rk(12)).dropna()
    hang = H.rank(method="first") - 1
    return np.floor(hang / (len(H) - 1) * 98 + 0.5) + 1


def gia_tren_dinh(R: pd.DataFrame, t) -> pd.Series:
    t = pd.Period(t, "M")
    P = 100 * (1 + R.fillna(0)).cumprod()
    return P.loc[t] / P.loc[:t].tail(12).max()


def ma10(V: pd.Series, t) -> float:
    return float(V.loc[:pd.Period(t, "M")].tail(10).mean())


def so_thang_M_tat(V: pd.Series, tu="2016-12", den="2020-12") -> int:
    return sum(1 for t in pd.period_range(tu, den, freq="M") if not V.loc[t] > ma10(V, t))


def cham_casi(path: str, cot: dict, ma: str = "ACB") -> dict | None:
    """Bốn tiêu chí C, A, S, I trên tệp mô phỏng của học phần (nếu có tệp)."""
    if not os.path.exists(path):
        return None
    d = pd.read_csv(path, encoding="utf-8")
    d = d.set_index(d.columns[0]) if "Ma" not in d.columns else d.set_index("Ma")
    r = d.loc[ma]
    eps_q = r[cot["eps_moi"]] / r[cot["eps_cu"]] - 1
    dt_q = r[cot["dt_moi"]] / r[cot["dt_cu"]] - 1 if cot["dt_moi"] in r and cot["dt_cu"] in r else np.nan
    cagr = (r[cot["eps_nam_cuoi"]] / r[cot["eps_nam_dau"]]) ** (1 / 3) - 1
    return {"C_EPS": eps_q, "C_DT": dt_q, "A_CAGR": cagr, "ROE": r.get("ROE"),
            "S": r.get("KL_so_TB50"), "I_ThayDoi": r.get("ToChuc_ThayDoi")}

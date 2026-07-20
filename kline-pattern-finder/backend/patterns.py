"""K 線蠟燭圖型態辨識引擎 (Candlestick pattern detection).

輸入為一個依日期排序的 pandas.DataFrame,需含欄位:
    Open, High, Low, Close  (float)

每個型態偵測函式接收 (df, i) —— 目前要檢查的列索引 i,
回傳 True/False。`detect_patterns` 會逐列套用所有型態,
回傳每一列命中的型態清單。

型態盡量完整,涵蓋單根、兩根、三根 K 棒的經典型態。
判斷用相對比例(避免因股價高低造成門檻失真),而非固定點數。
"""

from __future__ import annotations

# 每個型態的中文名稱與方向(bullish 看漲 / bearish 看跌 / neutral 中性)。
PATTERN_META = {
    "doji": ("十字星", "neutral"),
    "dragonfly_doji": ("蜻蜓十字", "bullish"),
    "gravestone_doji": ("墓碑十字", "bearish"),
    "long_legged_doji": ("長腳十字", "neutral"),
    "hammer": ("錘子線", "bullish"),
    "inverted_hammer": ("倒錘線", "bullish"),
    "hanging_man": ("吊人線", "bearish"),
    "shooting_star": ("射擊之星", "bearish"),
    "spinning_top": ("紡錘線", "neutral"),
    "marubozu_bull": ("光頭光腳陽線", "bullish"),
    "marubozu_bear": ("光頭光腳陰線", "bearish"),
    "bullish_engulfing": ("看漲吞噬", "bullish"),
    "bearish_engulfing": ("看跌吞噬", "bearish"),
    "bullish_harami": ("看漲孕線", "bullish"),
    "bearish_harami": ("看跌孕線", "bearish"),
    "piercing_line": ("穿刺線", "bullish"),
    "dark_cloud_cover": ("烏雲蓋頂", "bearish"),
    "tweezer_bottom": ("鑷底", "bullish"),
    "tweezer_top": ("鑷頂", "bearish"),
    "morning_star": ("晨星", "bullish"),
    "evening_star": ("夜星", "bearish"),
    "three_white_soldiers": ("紅三兵", "bullish"),
    "three_black_crows": ("三隻烏鴉", "bearish"),
    "three_inside_up": ("三內升", "bullish"),
    "three_inside_down": ("三內降", "bearish"),
    "three_outside_up": ("三外升", "bullish"),
    "three_outside_down": ("三外降", "bearish"),
    "bullish_kicker": ("看漲跳空", "bullish"),
    "bearish_kicker": ("看跌跳空", "bearish"),
}


# ---------------------------------------------------------------------------
# 幾何輔助:單根 K 棒的實體、影線等度量。
# ---------------------------------------------------------------------------
def _o(df, i): return float(df["Open"].iloc[i])
def _h(df, i): return float(df["High"].iloc[i])
def _l(df, i): return float(df["Low"].iloc[i])
def _c(df, i): return float(df["Close"].iloc[i])


def _body(df, i):
    """實體大小(絕對值)。"""
    return abs(_c(df, i) - _o(df, i))


def _range(df, i):
    """全距(最高-最低),避免除以 0。"""
    return max(_h(df, i) - _l(df, i), 1e-9)


def _upper_shadow(df, i):
    return _h(df, i) - max(_o(df, i), _c(df, i))


def _lower_shadow(df, i):
    return min(_o(df, i), _c(df, i)) - _l(df, i)


def _is_bull(df, i):
    return _c(df, i) > _o(df, i)


def _is_bear(df, i):
    return _c(df, i) < _o(df, i)


def _mid(df, i):
    return (_o(df, i) + _c(df, i)) / 2.0


# ---------------------------------------------------------------------------
# 單根型態
# ---------------------------------------------------------------------------
def doji(df, i):
    return _body(df, i) <= 0.1 * _range(df, i)


def dragonfly_doji(df, i):
    return (doji(df, i)
            and _lower_shadow(df, i) >= 0.6 * _range(df, i)
            and _upper_shadow(df, i) <= 0.1 * _range(df, i))


def gravestone_doji(df, i):
    return (doji(df, i)
            and _upper_shadow(df, i) >= 0.6 * _range(df, i)
            and _lower_shadow(df, i) <= 0.1 * _range(df, i))


def long_legged_doji(df, i):
    return (doji(df, i)
            and _upper_shadow(df, i) >= 0.3 * _range(df, i)
            and _lower_shadow(df, i) >= 0.3 * _range(df, i))


def _hammer_shape(df, i):
    """長下影、短上影、實體偏上 —— 錘子/吊人共用外形。"""
    body = _body(df, i)
    return (_lower_shadow(df, i) >= 2 * body
            and _upper_shadow(df, i) <= body
            and body > 0.05 * _range(df, i))


def _star_shape(df, i):
    """長上影、短下影、實體偏下 —— 倒錘/射擊之星共用外形。"""
    body = _body(df, i)
    return (_upper_shadow(df, i) >= 2 * body
            and _lower_shadow(df, i) <= body
            and body > 0.05 * _range(df, i))


def _downtrend(df, i, look=3):
    """i 之前是否為下降趨勢(收盤走低)。"""
    if i < look:
        return False
    return _c(df, i - look) > _c(df, i - 1)


def _uptrend(df, i, look=3):
    if i < look:
        return False
    return _c(df, i - look) < _c(df, i - 1)


def hammer(df, i):
    return _hammer_shape(df, i) and _downtrend(df, i)


def hanging_man(df, i):
    return _hammer_shape(df, i) and _uptrend(df, i)


def inverted_hammer(df, i):
    return _star_shape(df, i) and _downtrend(df, i)


def shooting_star(df, i):
    return _star_shape(df, i) and _uptrend(df, i)


def spinning_top(df, i):
    body = _body(df, i)
    return (0.1 * _range(df, i) < body <= 0.35 * _range(df, i)
            and _upper_shadow(df, i) >= body
            and _lower_shadow(df, i) >= body)


def marubozu_bull(df, i):
    return (_is_bull(df, i)
            and _body(df, i) >= 0.9 * _range(df, i))


def marubozu_bear(df, i):
    return (_is_bear(df, i)
            and _body(df, i) >= 0.9 * _range(df, i))


# ---------------------------------------------------------------------------
# 兩根型態
# ---------------------------------------------------------------------------
def bullish_engulfing(df, i):
    if i < 1:
        return False
    return (_is_bear(df, i - 1) and _is_bull(df, i)
            and _c(df, i) >= _o(df, i - 1)
            and _o(df, i) <= _c(df, i - 1)
            and _body(df, i) > _body(df, i - 1))


def bearish_engulfing(df, i):
    if i < 1:
        return False
    return (_is_bull(df, i - 1) and _is_bear(df, i)
            and _o(df, i) >= _c(df, i - 1)
            and _c(df, i) <= _o(df, i - 1)
            and _body(df, i) > _body(df, i - 1))


def bullish_harami(df, i):
    if i < 1:
        return False
    return (_is_bear(df, i - 1) and _is_bull(df, i)
            and _body(df, i - 1) > 2 * _body(df, i)
            and max(_o(df, i), _c(df, i)) <= _o(df, i - 1)
            and min(_o(df, i), _c(df, i)) >= _c(df, i - 1))


def bearish_harami(df, i):
    if i < 1:
        return False
    return (_is_bull(df, i - 1) and _is_bear(df, i)
            and _body(df, i - 1) > 2 * _body(df, i)
            and max(_o(df, i), _c(df, i)) <= _c(df, i - 1)
            and min(_o(df, i), _c(df, i)) >= _o(df, i - 1))


def piercing_line(df, i):
    if i < 1:
        return False
    return (_is_bear(df, i - 1) and _is_bull(df, i)
            and _o(df, i) < _l(df, i - 1)
            and _mid(df, i - 1) < _c(df, i) < _o(df, i - 1))


def dark_cloud_cover(df, i):
    if i < 1:
        return False
    return (_is_bull(df, i - 1) and _is_bear(df, i)
            and _o(df, i) > _h(df, i - 1)
            and _o(df, i - 1) < _c(df, i) < _mid(df, i - 1))


def _close_price(a, b, tol_ratio=0.001):
    return abs(a - b) <= tol_ratio * max(abs(a), abs(b), 1e-9)


def tweezer_bottom(df, i):
    if i < 1:
        return False
    return (_is_bear(df, i - 1) and _is_bull(df, i)
            and _close_price(_l(df, i - 1), _l(df, i))
            and _downtrend(df, i))


def tweezer_top(df, i):
    if i < 1:
        return False
    return (_is_bull(df, i - 1) and _is_bear(df, i)
            and _close_price(_h(df, i - 1), _h(df, i))
            and _uptrend(df, i))


def bullish_kicker(df, i):
    if i < 1:
        return False
    return (_is_bear(df, i - 1) and _is_bull(df, i)
            and _o(df, i) > _o(df, i - 1))


def bearish_kicker(df, i):
    if i < 1:
        return False
    return (_is_bull(df, i - 1) and _is_bear(df, i)
            and _o(df, i) < _o(df, i - 1))


# ---------------------------------------------------------------------------
# 三根型態
# ---------------------------------------------------------------------------
def morning_star(df, i):
    if i < 2:
        return False
    small = _body(df, i - 1) < 0.5 * _body(df, i - 2)
    return (_is_bear(df, i - 2) and small and _is_bull(df, i)
            and _c(df, i) > _mid(df, i - 2))


def evening_star(df, i):
    if i < 2:
        return False
    small = _body(df, i - 1) < 0.5 * _body(df, i - 2)
    return (_is_bull(df, i - 2) and small and _is_bear(df, i)
            and _c(df, i) < _mid(df, i - 2))


def three_white_soldiers(df, i):
    if i < 2:
        return False
    return (all(_is_bull(df, j) for j in (i - 2, i - 1, i))
            and _c(df, i) > _c(df, i - 1) > _c(df, i - 2)
            and _o(df, i - 1) > _o(df, i - 2) and _o(df, i) > _o(df, i - 1)
            and all(_body(df, j) > 0.4 * _range(df, j) for j in (i - 2, i - 1, i)))


def three_black_crows(df, i):
    if i < 2:
        return False
    return (all(_is_bear(df, j) for j in (i - 2, i - 1, i))
            and _c(df, i) < _c(df, i - 1) < _c(df, i - 2)
            and _o(df, i - 1) < _o(df, i - 2) and _o(df, i) < _o(df, i - 1)
            and all(_body(df, j) > 0.4 * _range(df, j) for j in (i - 2, i - 1, i)))


def three_inside_up(df, i):
    return i >= 2 and bullish_harami(df, i - 1) and _is_bull(df, i) and _c(df, i) > _c(df, i - 1)


def three_inside_down(df, i):
    return i >= 2 and bearish_harami(df, i - 1) and _is_bear(df, i) and _c(df, i) < _c(df, i - 1)


def three_outside_up(df, i):
    return i >= 2 and bullish_engulfing(df, i - 1) and _is_bull(df, i) and _c(df, i) > _c(df, i - 1)


def three_outside_down(df, i):
    return i >= 2 and bearish_engulfing(df, i - 1) and _is_bear(df, i) and _c(df, i) < _c(df, i - 1)


# 型態鍵 -> 偵測函式。
DETECTORS = {
    "doji": doji,
    "dragonfly_doji": dragonfly_doji,
    "gravestone_doji": gravestone_doji,
    "long_legged_doji": long_legged_doji,
    "hammer": hammer,
    "inverted_hammer": inverted_hammer,
    "hanging_man": hanging_man,
    "shooting_star": shooting_star,
    "spinning_top": spinning_top,
    "marubozu_bull": marubozu_bull,
    "marubozu_bear": marubozu_bear,
    "bullish_engulfing": bullish_engulfing,
    "bearish_engulfing": bearish_engulfing,
    "bullish_harami": bullish_harami,
    "bearish_harami": bearish_harami,
    "piercing_line": piercing_line,
    "dark_cloud_cover": dark_cloud_cover,
    "tweezer_bottom": tweezer_bottom,
    "tweezer_top": tweezer_top,
    "morning_star": morning_star,
    "evening_star": evening_star,
    "three_white_soldiers": three_white_soldiers,
    "three_black_crows": three_black_crows,
    "three_inside_up": three_inside_up,
    "three_inside_down": three_inside_down,
    "three_outside_up": three_outside_up,
    "three_outside_down": three_outside_down,
    "bullish_kicker": bullish_kicker,
    "bearish_kicker": bearish_kicker,
}


def detect_row(df, i):
    """回傳第 i 列命中的型態鍵清單。"""
    hits = []
    for key, fn in DETECTORS.items():
        try:
            if fn(df, i):
                hits.append(key)
        except (IndexError, ValueError):
            continue
    return hits


def detect_patterns(df):
    """對整個 DataFrame 逐列偵測。

    回傳 list[dict],每筆對應一列且至少命中一個型態:
        {"index": i, "patterns": ["hammer", ...]}
    """
    results = []
    for i in range(len(df)):
        hits = detect_row(df, i)
        if hits:
            results.append({"index": i, "patterns": hits})
    return results


def pattern_label(key):
    """型態鍵轉中文名稱。"""
    return PATTERN_META.get(key, (key, "neutral"))[0]


def pattern_direction(key):
    return PATTERN_META.get(key, (key, "neutral"))[1]

# pip install requests pandas python-dateutil
import requests, time, math
import pandas as pd
from datetime import datetime, timedelta
from dateutil.parser import isoparse

API_KEY = "rSrGyRGoESHwyrRogyaNFYWW8u4SSOlq"

# 1) 입력 심볼 (예시 50개 — 필요시 수정 가능)
symbols = [
"LTM","TSM","BSAC","NVDA","MSFT","AAPL","BCH","TM","GOOG","GOOGL",
"VSMPX","AMZN","BABA","META","TLK","VFIAX","VOO","AVGO","VITSX","VTSAX",
"AMX","HSBC","TSLA","BRK-B","BRK-A","WMT","JPM","ORCL","FXAIX","IVV",
"VTI","V","PDD","LLY","SPY","HDB","NFLX","MA","VTIAX","VTPSX",
"VXUS","XOM","COST","PLTR","SHEL","NTES","JNJ","ONC","HD","PG"
]

# ---- 도우미 함수들 ----
def chunks(lst, n):
    """리스트를 n개씩 잘라서 배치로 반환"""
    for i in range(0, len(lst), n):
        yield lst[i:i+n]

def get_quotes(batch):
    url = f"https://financialmodelingprep.com/api/v3/quote/{','.join(batch)}?apikey={API_KEY}"
    r = requests.get(url, timeout=30)
    r.raise_for_status()
    return r.json()

def get_history(symbol, start, end):
    url = f"https://financialmodelingprep.com/api/v3/historical-price-full/{symbol}?from={start}&to={end}&apikey={API_KEY}"
    r = requests.get(url, timeout=30)
    r.raise_for_status()
    data = r.json()
    return data.get("historical", [])  # [{date, close, ...}, ...]

def get_dividends(symbol, start, end):
    url = f"https://financialmodelingprep.com/api/v3/historical-price-full/stock_dividend/{symbol}?from={start}&to={end}&apikey={API_KEY}"
    r = requests.get(url, timeout=30)
    r.raise_for_status()
    data = r.json()
    # 응답 형태가 심볼 하나일 때와 여러개일 때가 다를 수 있어서 통일 처리
    # 보통 단일 심볼 호출이면 {"symbol": "...", "historical": [...]}
    if isinstance(data, dict) and "historical" in data:
        return data["historical"]  # [{date, dividend, ...}]
    # 혹시 배열로 오면 심볼 매칭
    if isinstance(data, list):
        for item in data:
            if item.get("symbol") == symbol:
                return item.get("historical", [])
    return []

def nearest_close_1y_ago(his, target_date):
    """
    his: 내림차순/오름차순 상관 없이 처리 (date, close)
    target_date: 최근일 기준 -365일
    가장 가까운 'target_date 이전(<=)' 거래일 close 사용
    """
    if not his:
        return None
    # 문자열 날짜 -> datetime, 내림차순 정렬(최신 먼저)
    rows = sorted(his, key=lambda x: x["date"], reverse=True)
    for row in rows:
        try:
            d = isoparse(row["date"]).date()
        except:
            continue
        if d <= target_date:
            return row.get("close")
    # 못 찾으면 가장 오래된 것이라도 반환(보수적으로)
    return rows[-1].get("close")

# ---- 2) 기간 설정: 최근일~최근일-365일 ----
# 최신일은 quote로 잡고, 1년 전은 365일 전 날짜 기준
# (심플하게 모든 심볼에 동일 기간 사용)
today = datetime.utcnow().date()
start_date = (today - timedelta(days=365)).isoformat()
end_date = today.isoformat()

# ---- 3) 최신가(quote) 배치로 수집 ----
quote_rows = []
for batch in chunks(symbols, 10):  # 10개씩 나눠 호출
    try:
        q = get_quotes(batch)
        for row in q:
            quote_rows.append({
                "symbol": row.get("symbol"),
                "recentClose": row.get("price") or row.get("previousClose") or row.get("dayHigh") or None
            })
    except Exception as e:
        # 오류가 나면 해당 배치는 스킵 (심플)
        print("Quote batch error:", e)
    time.sleep(0.25)  # 속도 제한 배려

quotes_df = pd.DataFrame(quote_rows).drop_duplicates(subset=["symbol"])
# 혹시 못 가져온 심볼 채우기
for s in symbols:
    if s not in set(quotes_df["symbol"]):
        quotes_df = pd.concat([quotes_df, pd.DataFrame([{"symbol": s, "recentClose": None}])], ignore_index=True)

# ---- 4) 각 심볼별 1년치 가격 & 배당 가져와서 지표 계산 ----
records = []
for s in symbols:
    # 가격 히스토리
    try:
        hist = get_history(s, start_date, end_date)
    except Exception as e:
        print(f"History error {s}:", e)
        hist = []

    # 최근 종가 보정: 히스토리 가장 최신 close로 대체 가능
    recent_close_hist = None
    if hist:
        hist_sorted = sorted(hist, key=lambda x: x["date"], reverse=True)
        recent_close_hist = hist_sorted[0].get("close")

    # quotes 우선, 없으면 hist 사용
    recent_close_quote = quotes_df.loc[quotes_df["symbol"]==s, "recentClose"]
    recent_close = float(recent_close_quote.values[0]) if len(recent_close_quote)>0 and pd.notnull(recent_close_quote.values[0]) else None
    if recent_close is None and recent_close_hist is not None:
        recent_close = float(recent_close_hist)

    # 1년 전 가격 찾기
    close1yAgo = None
    if hist and recent_close is not None:
        target = (today - timedelta(days=365))
        c1 = nearest_close_1y_ago(hist, target)
        close1yAgo = float(c1) if c1 is not None else None

    # 배당(지난 12개월 합)
    sumDividend12m = 0.0
    try:
        divs = get_dividends(s, start_date, end_date)
        for d in divs:
            amt = d.get("dividend")
            if amt is not None:
                try:
                    sumDividend12m += float(amt)
                except:
                    pass
    except Exception as e:
        print(f"Dividend error {s}:", e)

    # 지표 계산
    if recent_close and close1yAgo and close1yAgo>0:
        return1y = ((recent_close / close1yAgo) - 1.0) * 100.0
    else:
        return1y = None

    if recent_close and recent_close>0:
        dividendYield = (sumDividend12m / recent_close) * 100.0
    else:
        dividendYield = None

    records.append({
        "symbol": s,
        "recentClose": recent_close,
        "close1yAgo": close1yAgo,
        "return1y(%)": None if return1y is None else round(return1y, 2),
        "sumDividend12m": round(sumDividend12m, 4),  # 원금액은 4자리
        "dividendYield(%)": None if dividendYield is None else round(dividendYield, 2)
    })
    time.sleep(0.15)

# ---- 5) 표 만들기 + 정렬 + 포맷 ----
df = pd.DataFrame(records)

# 보기 좋게: 소수 2자리 포맷(가격은 2자리, 배당합계는 4자리 유지)
def fmt2(x):
    return "" if pd.isna(x) else f"{x:.2f}"

out = df.copy()
out["recentClose"] = out["recentClose"].apply(lambda x: None if pd.isna(x) else round(float(x), 2))
out["close1yAgo"] = out["close1yAgo"].apply(lambda x: None if pd.isna(x) else round(float(x), 2))

# 기본은 배당수익률 내림차순 정렬(원하면 return1y로 바꿔도 됨)
out = out.sort_values(["dividendYield(%)","return1y(%)"], ascending=[False, False])

# 표시 컬럼 순서
out = out[["symbol","recentClose","close1yAgo","return1y(%)","sumDividend12m","dividendYield(%)"]]

print(out.to_string(index=False))

# CSV 저장(원하면 사용)
out.to_csv("screening_result.csv", index=False, encoding="utf-8")
print("\nSaved: screening_result.csv")

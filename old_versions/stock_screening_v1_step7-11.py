import numpy as np
import pandas as pd

# CSV 파일에서 데이터 읽기
df = pd.read_csv('screening_result.csv')

# ---- (필요시) 6단계 계산 복습/보강 ----
# df: 앞 단계에서 만든 전체 종목 데이터프레임
# 컬럼이 없다면 안전하게 다시 계산
# CSV 파일에서 컬럼명 확인 및 매핑
if 'return1y(%)' in df.columns:
    df['return1y'] = df['return1y(%)']
elif 'return1y' not in df.columns:
    df['return1y'] = ((df['recentClose'] / df['close1yAgo']) - 1) * 100

if 'dividendYield(%)' in df.columns:
    df['dividendYield'] = df['dividendYield(%)']
elif 'dividendYield' not in df.columns:
    df['dividendYield'] = (df['sumDividend12m'] / df['recentClose']) * 100

# 시가총액 랭킹 만들기 (내림차순: 큰 시총이 1위)
if 'marketCap' in df.columns:
    df = df.copy()
    df['marketCapRank'] = df['marketCap'].rank(method='first', ascending=False).astype(int)
else:
    # 시총 정보가 없다면 큰 숫자로 채워서 필터에 걸리지 않게 하거나(임시),
    # 또는 marketCap 조건을 건너뛸 수 있습니다. 여기선 건너뜀.
    df['marketCapRank'] = np.nan

# ---- 7) Filter_Screen ----
# 조건: 1년수익률>=5, 배당수익률>=4, (시총랭크<=200이면 적용 / 없으면 무시)
cond_base = (df['return1y'] >= 5) & (df['dividendYield'] >= 4)

if df['marketCapRank'].notna().any():
    cond = cond_base & (df['marketCapRank'] <= 200)
else:
    cond = cond_base  # 시총 데이터가 없으면 시총 조건은 패스

df_f = df.loc[cond].copy()

# ---- 8) Score_and_Rank ----
def minmax(series):
    s_min, s_max = series.min(), series.max()
    if pd.isna(s_min) or pd.isna(s_max) or s_max == s_min:
        return pd.Series(0, index=series.index)  # 모두 같은 값이면 0으로
    return (series - s_min) / (s_max - s_min)

df_f['ret_norm'] = minmax(df_f['return1y'])
df_f['div_norm'] = minmax(df_f['dividendYield'])

# 가중치 (원하면 바꿀 수 있음)
w_ret, w_div = 0.6, 0.4
df_f['score'] = w_ret * df_f['ret_norm'] + w_div * df_f['div_norm']

# 상위 10개
top10 = df_f.sort_values('score', ascending=False).head(10).copy()

# 보기 좋은 포맷
def pct2(x): 
    return np.where(pd.isna(x), np.nan, np.round(x, 2))

top10['return1y'] = pct2(top10['return1y'])
top10['dividendYield'] = pct2(top10['dividendYield'])
top10['score'] = pct2(top10['score'])

# marketCap 보기 좋게 (억 단위/조 단위 등 원하는 포맷으로)
def fmt_mc(x):
    if pd.isna(x):
        return ''
    # 억 단위 표시 예: (원화/달러 기반은 사용 환경에 맞게 조정)
    # 여기서는 단순히 1e9(십억) 단위로 축약
    if x >= 1e12:
        return f"{x/1e12:.2f}T"
    elif x >= 1e9:
        return f"{x/1e9:.2f}B"
    elif x >= 1e6:
        return f"{x/1e6:.2f}M"
    else:
        return f"{x:.0f}"

if 'marketCap' in top10.columns:
    top10['marketCap_fmt'] = top10['marketCap'].apply(fmt_mc)
else:
    top10['marketCap_fmt'] = ''

# 최종 출력 컬럼(없는 컬럼은 제외)
cols = [c for c in ['symbol','companyName','return1y','dividendYield','marketCap_fmt','score'] if c in top10.columns]
# marketCap_fmt가 빈 문자열만 있으면 제외
if 'marketCap_fmt' in cols and (top10['marketCap_fmt'] == '').all():
    cols.remove('marketCap_fmt')
final_table = top10[cols].reset_index(drop=True)

print("=== Top 10 (고배당·고수익 스크리닝) ===")
print(final_table.to_string(index=False))

# ---- 9) 간단 AI 코멘트 ----
if not final_table.empty:
    best = final_table.iloc[0]
    comment = (
        f"이번 스크린에서는 1년 수익률과 배당수익률을 함께 고려해 상위 10개를 선정했어요. "
        f"가중치는 수익률 60%, 배당 40%를 사용했습니다. "
        f"1위는 {best.get('companyName', best['symbol'])}로, "
        f"1년 수익률 {best['return1y']}%, 배당수익률 {best['dividendYield']}%로 점수가 가장 높았습니다. "
        f"상위 종목들은 전반적으로 최근 1년 상승폭이 크면서, 배당 흐름도 꾸준한 특징이 있습니다."
    )
else:
    comment = "현재 조건(return1y≥5%, dividendYield≥4% 등)에 맞는 종목이 없습니다. 기준을 완화해 보세요."
print("\n[AI 코멘트]\n" + comment)

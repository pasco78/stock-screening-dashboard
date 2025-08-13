# pip install requests pandas python-dateutil schedule python-dotenv
import requests, time, math
import pandas as pd
from datetime import datetime, timedelta
from dateutil.parser import isoparse
import schedule
import logging
import threading
import os
import sys
from dotenv import load_dotenv

# 환경변수 로드
load_dotenv()

# API 키 환경변수에서 가져오기
API_KEY = os.getenv('API_KEY')
if not API_KEY:
    raise ValueError("API_KEY 환경변수가 설정되지 않았습니다. .env 파일을 확인하세요.")

# 설정값들
SCHEDULE_TIME = os.getenv('SCHEDULE_TIME', '09:00')
LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')

# 로깅 설정
logging.basicConfig(
    level=getattr(logging, LOG_LEVEL.upper()),
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('../logs/stock_screening.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)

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

def run_stock_screening():
    """주식 스크리닝 메인 함수"""
    try:
        logging.info("=" * 50)
        logging.info("주식 스크리닝 시작")
        
        # ---- 2) 기간 설정: 최근일~최근일-365일 ----
        today = datetime.utcnow().date()
        start_date = (today - timedelta(days=365)).isoformat()
        end_date = today.isoformat()
        
        logging.info(f"데이터 수집 기간: {start_date} ~ {end_date}")
        logging.info(f"대상 종목 수: {len(symbols)}개")
        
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
                logging.info(f"Quote 수집 완료: {', '.join(batch)}")
            except Exception as e:
                logging.error(f"Quote batch error: {e}")
            time.sleep(0.25)  # 속도 제한 배려
        
        quotes_df = pd.DataFrame(quote_rows).drop_duplicates(subset=["symbol"])
        # 혹시 못 가져온 심볼 채우기
        for s in symbols:
            if s not in set(quotes_df["symbol"]):
                quotes_df = pd.concat([quotes_df, pd.DataFrame([{"symbol": s, "recentClose": None}])], ignore_index=True)
        
        # ---- 4) 각 심볼별 1년치 가격 & 배당 가져와서 지표 계산 ----
        records = []
        success_count = 0
        error_count = 0
        
        for idx, s in enumerate(symbols, 1):
            logging.info(f"[{idx}/{len(symbols)}] {s} 처리 중...")
            
            # 가격 히스토리
            try:
                hist = get_history(s, start_date, end_date)
            except Exception as e:
                logging.error(f"History error {s}: {e}")
                hist = []
                error_count += 1
            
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
                logging.error(f"Dividend error {s}: {e}")
            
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
                "sumDividend12m": round(sumDividend12m, 4),
                "dividendYield(%)": None if dividendYield is None else round(dividendYield, 2)
            })
            success_count += 1
            time.sleep(0.15)
        
        # ---- 5) 표 만들기 + 정렬 + 포맷 ----
        df = pd.DataFrame(records)
        
        # 보기 좋게: 소수 2자리 포맷
        out = df.copy()
        out["recentClose"] = out["recentClose"].apply(lambda x: None if pd.isna(x) else round(float(x), 2))
        out["close1yAgo"] = out["close1yAgo"].apply(lambda x: None if pd.isna(x) else round(float(x), 2))
        
        # 기본은 배당수익률 내림차순 정렬
        out = out.sort_values(["dividendYield(%)","return1y(%)"], ascending=[False, False])
        
        # 표시 컬럼 순서
        out = out[["symbol","recentClose","close1yAgo","return1y(%)","sumDividend12m","dividendYield(%)"]]
        
        # 백업 파일 생성 (날짜별)
        backup_filename = f"screening_result_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        out.to_csv(backup_filename, index=False, encoding="utf-8")
        logging.info(f"백업 파일 저장: {backup_filename}")
        
        # 메인 파일 저장
        out.to_csv("screening_result.csv", index=False, encoding="utf-8")
        logging.info("메인 파일 저장: screening_result.csv")
        
        # 결과 요약
        logging.info(f"스크리닝 완료: 성공 {success_count}개, 오류 {error_count}개")
        logging.info(f"상위 5개 고배당 종목:")
        top5 = out.head(5)
        for _, row in top5.iterrows():
            logging.info(f"  {row['symbol']}: 배당수익률 {row['dividendYield(%)']}%, 1년수익률 {row['return1y(%)']}")
        
        logging.info("=" * 50)
        return True
        
    except Exception as e:
        logging.error(f"스크리닝 실행 중 오류 발생: {e}")
        return False

def run_threaded(job_func):
    """백그라운드 스레드에서 작업 실행"""
    job_thread = threading.Thread(target=job_func)
    job_thread.daemon = True
    job_thread.start()

def main():
    """메인 실행 함수"""
    print("""
    ========================================
      주식 스크리닝 자동화 스케줄러 v1.0
    ========================================
      매일 지정된 시간에 자동으로 실행됩니다
    ========================================
    """)
    
    # 설정 옵션
    print("실행 모드를 선택하세요:")
    print("1. 지금 즉시 실행")
    print("2. 매일 오전 9시에 실행")
    print("3. 매일 오후 6시에 실행")
    print("4. 사용자 지정 시간")
    print("5. 테스트 모드 (1분마다 실행)")
    
    choice = input("\n선택 (1-5): ").strip()
    
    if choice == "1":
        # 즉시 실행
        logging.info("즉시 실행 모드")
        run_stock_screening()
        
    elif choice == "2":
        # 매일 오전 9시
        schedule_time = "09:00"
        schedule.every().day.at(schedule_time).do(run_threaded, run_stock_screening)
        logging.info(f"스케줄 설정: 매일 {schedule_time}에 실행")
        
    elif choice == "3":
        # 매일 오후 6시
        schedule_time = "18:00"
        schedule.every().day.at(schedule_time).do(run_threaded, run_stock_screening)
        logging.info(f"스케줄 설정: 매일 {schedule_time}에 실행")
        
    elif choice == "4":
        # 사용자 지정
        schedule_time = input("실행 시간 입력 (HH:MM 형식, 예: 14:30): ").strip()
        try:
            schedule.every().day.at(schedule_time).do(run_threaded, run_stock_screening)
            logging.info(f"스케줄 설정: 매일 {schedule_time}에 실행")
        except:
            logging.error("잘못된 시간 형식입니다. HH:MM 형식으로 입력하세요.")
            return
            
    elif choice == "5":
        # 테스트 모드
        logging.info("테스트 모드: 1분마다 실행")
        schedule.every(1).minutes.do(run_threaded, run_stock_screening)
        
    else:
        print("잘못된 선택입니다.")
        return
    
    # 스케줄 실행 (2번 이상 선택한 경우)
    if choice != "1":
        print("\n스케줄러가 실행 중입니다. 종료하려면 Ctrl+C를 누르세요.")
        print(f"다음 실행 예정: {schedule.next_run()}")
        
        try:
            while True:
                schedule.run_pending()
                time.sleep(30)  # 30초마다 스케줄 체크
                
        except KeyboardInterrupt:
            logging.info("스케줄러 종료")
            print("\n프로그램을 종료합니다.")

if __name__ == "__main__":
    main()
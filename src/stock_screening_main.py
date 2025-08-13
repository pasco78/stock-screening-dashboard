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
STOCK_LIMIT = int(os.getenv('STOCK_LIMIT', 100))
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

# ---- 도우미 함수들 ----
def chunks(lst, n):
    """리스트를 n개씩 잘라서 배치로 반환"""
    for i in range(0, len(lst), n):
        yield lst[i:i+n]

def get_top_market_cap_stocks(limit=100):
    """시가총액 상위 종목 가져오기"""
    try:
        logging.info(f"시가총액 상위 {limit}개 종목 조회 중...")
        
        # FMP API로 시가총액 상위 종목 가져오기
        url = f"https://financialmodelingprep.com/api/v3/stock-screener?marketCapMoreThan=1000000000&limit={limit}&apikey={API_KEY}"
        r = requests.get(url, timeout=30)
        r.raise_for_status()
        data = r.json()
        
        if not data:
            logging.warning("시가총액 데이터를 가져올 수 없습니다. 기본 종목 리스트 사용")
            # 백업용 기본 종목 리스트
            return [
                "AAPL","MSFT","NVDA","GOOGL","GOOG","AMZN","META","BRK-B","LLY","AVGO",
                "TSLA","JPM","V","WMT","UNH","XOM","MA","JNJ","PG","HD",
                "ORCL","CVX","MRK","COST","ABBV","ADBE","CRM","KO","BAC","PEP",
                "NFLX","AMD","TMO","ACN","CSCO","MCD","LIN","WFC","INTC","IBM",
                "DHR","ABT","INTU","AMGN","CMCSA","VZ","NKE","TXN","DIS","PFE",
                "PM","COP","NOW","QCOM","UNP","NEE","HON","RTX","MS","BMY",
                "SPGI","BA","CAT","GE","LOW","BLK","ISRG","SYK","UBER","AMAT",
                "SBUX","DE","UPS","ELV","MDLZ","MDT","PLD","AXP","BKNG","GS",
                "GILD","TJX","T","MMC","VRTX","ADP","LRCX","PGR","C","REGN",
                "SLB","SCHW","ETN","CI","MO","CB","SO","ADI","ZTS","BSX"
            ]
        
        # 시가총액 기준으로 정렬하고 심볼만 추출
        symbols = []
        for stock in data[:limit]:
            symbol = stock.get('symbol', '')
            if symbol and symbol not in symbols:  # 중복 제거
                symbols.append(symbol)
        
        logging.info(f"시가총액 상위 {len(symbols)}개 종목 조회 완료")
        return symbols[:limit]
        
    except Exception as e:
        logging.error(f"시가총액 조회 오류: {e}")
        # 오류 시 기본 종목 리스트 반환
        return [
            "AAPL","MSFT","NVDA","GOOGL","GOOG","AMZN","META","BRK-B","LLY","AVGO",
            "TSLA","JPM","V","WMT","UNH","XOM","MA","JNJ","PG","HD"
        ]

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
    return data.get("historical", [])

def get_dividends(symbol, start, end):
    url = f"https://financialmodelingprep.com/api/v3/historical-price-full/stock_dividend/{symbol}?from={start}&to={end}&apikey={API_KEY}"
    r = requests.get(url, timeout=30)
    r.raise_for_status()
    data = r.json()
    if isinstance(data, dict) and "historical" in data:
        return data["historical"]
    if isinstance(data, list):
        for item in data:
            if item.get("symbol") == symbol:
                return item.get("historical", [])
    return []

def get_company_profile(symbol):
    """회사 정보 가져오기 (시가총액 포함)"""
    try:
        url = f"https://financialmodelingprep.com/api/v3/profile/{symbol}?apikey={API_KEY}"
        r = requests.get(url, timeout=30)
        r.raise_for_status()
        data = r.json()
        if data and len(data) > 0:
            return {
                'companyName': data[0].get('companyName', symbol),
                'marketCap': data[0].get('mktCap', 0),
                'sector': data[0].get('sector', ''),
                'industry': data[0].get('industry', '')
            }
    except:
        pass
    return {'companyName': symbol, 'marketCap': 0, 'sector': '', 'industry': ''}

def nearest_close_1y_ago(his, target_date):
    """1년 전 가격 찾기"""
    if not his:
        return None
    rows = sorted(his, key=lambda x: x["date"], reverse=True)
    for row in rows:
        try:
            d = isoparse(row["date"]).date()
        except:
            continue
        if d <= target_date:
            return row.get("close")
    return rows[-1].get("close") if rows else None

def run_stock_screening():
    """주식 스크리닝 메인 함수"""
    try:
        logging.info("=" * 50)
        logging.info("주식 스크리닝 시작 (시가총액 상위 100개)")
        
        # 1) 시가총액 상위 종목 가져오기
        symbols = get_top_market_cap_stocks(STOCK_LIMIT)
        
        # 2) 기간 설정
        today = datetime.utcnow().date()
        start_date = (today - timedelta(days=365)).isoformat()
        end_date = today.isoformat()
        
        logging.info(f"데이터 수집 기간: {start_date} ~ {end_date}")
        logging.info(f"대상 종목 수: {len(symbols)}개")
        
        # 3) 최신가(quote) 배치로 수집
        quote_rows = []
        for batch in chunks(symbols, 10):
            try:
                q = get_quotes(batch)
                for row in q:
                    quote_rows.append({
                        "symbol": row.get("symbol"),
                        "recentClose": row.get("price") or row.get("previousClose") or row.get("dayHigh") or None,
                        "marketCap": row.get("marketCap", 0)
                    })
                logging.info(f"Quote 수집 완료: {', '.join(batch)}")
            except Exception as e:
                logging.error(f"Quote batch error: {e}")
            time.sleep(1.0)  # API 제한 회피를 위해 지연 시간 증가
        
        quotes_df = pd.DataFrame(quote_rows).drop_duplicates(subset=["symbol"])
        
        # 4) 각 종목별 상세 데이터 수집
        records = []
        success_count = 0
        error_count = 0
        
        for idx, s in enumerate(symbols, 1):
            logging.info(f"[{idx}/{len(symbols)}] {s} 처리 중...")
            
            # 회사 정보 가져오기
            profile = get_company_profile(s)
            
            # 가격 히스토리
            try:
                hist = get_history(s, start_date, end_date)
            except Exception as e:
                logging.error(f"History error {s}: {e}")
                hist = []
                error_count += 1
            
            # 최근 종가
            recent_close_hist = None
            if hist:
                hist_sorted = sorted(hist, key=lambda x: x["date"], reverse=True)
                recent_close_hist = hist_sorted[0].get("close")
            
            recent_close_quote = quotes_df.loc[quotes_df["symbol"]==s, "recentClose"]
            recent_close = float(recent_close_quote.values[0]) if len(recent_close_quote)>0 and pd.notnull(recent_close_quote.values[0]) else None
            if recent_close is None and recent_close_hist is not None:
                recent_close = float(recent_close_hist)
            
            # 시가총액
            market_cap_quote = quotes_df.loc[quotes_df["symbol"]==s, "marketCap"]
            market_cap = float(market_cap_quote.values[0]) if len(market_cap_quote)>0 and pd.notnull(market_cap_quote.values[0]) else profile['marketCap']
            
            # 1년 전 가격
            close1yAgo = None
            if hist and recent_close is not None:
                target = (today - timedelta(days=365))
                c1 = nearest_close_1y_ago(hist, target)
                close1yAgo = float(c1) if c1 is not None else None
            
            # 배당 합계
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
                "companyName": profile['companyName'],
                "sector": profile['sector'],
                "marketCap": market_cap,
                "recentClose": recent_close,
                "close1yAgo": close1yAgo,
                "return1y(%)": None if return1y is None else round(return1y, 2),
                "sumDividend12m": round(sumDividend12m, 4),
                "dividendYield(%)": None if dividendYield is None else round(dividendYield, 2)
            })
            success_count += 1
            time.sleep(1.5)  # API 제한 회피를 위해 지연 시간 증가
        
        # 5) 데이터프레임 생성 및 정렬
        df = pd.DataFrame(records)
        
        # 시가총액 순으로 정렬
        df = df.sort_values('marketCap', ascending=False)
        
        # 시가총액 랭킹 추가
        df['marketCapRank'] = range(1, len(df) + 1)
        
        # 포맷팅
        out = df.copy()
        out["recentClose"] = out["recentClose"].apply(lambda x: None if pd.isna(x) else round(float(x), 2))
        out["close1yAgo"] = out["close1yAgo"].apply(lambda x: None if pd.isna(x) else round(float(x), 2))
        
        # 시가총액 포맷팅 (억 단위)
        def format_market_cap(x):
            if pd.isna(x) or x == 0:
                return ""
            if x >= 1e12:
                return f"${x/1e12:.2f}T"
            elif x >= 1e9:
                return f"${x/1e9:.2f}B"
            elif x >= 1e6:
                return f"${x/1e6:.2f}M"
            else:
                return f"${x:,.0f}"
        
        out["marketCapFormatted"] = out["marketCap"].apply(format_market_cap)
        
        # 컬럼 순서 정리
        out = out[["marketCapRank", "symbol", "companyName", "sector", "marketCapFormatted", "marketCap",
                   "recentClose", "close1yAgo", "return1y(%)", "sumDividend12m", "dividendYield(%)"]]
        
        # 백업 파일 생성
        backup_filename = f"screening_result_top100_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        out.to_csv(backup_filename, index=False, encoding="utf-8")
        logging.info(f"백업 파일 저장: {backup_filename}")
        
        # 메인 파일 저장
        out.to_csv("screening_result.csv", index=False, encoding="utf-8")
        logging.info("메인 파일 저장: screening_result.csv")
        
        # 결과 요약
        logging.info(f"스크리닝 완료: 성공 {success_count}개, 오류 {error_count}개")
        logging.info(f"시가총액 상위 10개 종목:")
        top10 = out.head(10)
        for _, row in top10.iterrows():
            logging.info(f"  #{row['marketCapRank']} {row['symbol']} ({row['companyName']}): {row['marketCapFormatted']}")
        
        # 고배당 상위 5개
        high_dividend = out.nlargest(5, 'dividendYield(%)', keep='first')
        logging.info(f"배당수익률 상위 5개 종목:")
        for _, row in high_dividend.iterrows():
            logging.info(f"  {row['symbol']}: 배당수익률 {row['dividendYield(%)']}%")
        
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
      시가총액 상위 100개 종목 스크리닝 v2.0
    ========================================
      자동으로 시가총액 상위 종목을 분석합니다
    ========================================
    """)
    
    # 설정 옵션
    print("실행 모드를 선택하세요:")
    print("1. 지금 즉시 실행")
    print("2. 매일 오전 9시에 실행")
    print("3. 매일 오후 6시에 실행")
    print("4. 사용자 지정 시간")
    print("5. 테스트 모드 (5분마다 실행)")
    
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
        logging.info("테스트 모드: 5분마다 실행")
        schedule.every(5).minutes.do(run_threaded, run_stock_screening)
        
    else:
        print("잘못된 선택입니다.")
        return
    
    # 스케줄 실행
    if choice != "1":
        print("\n스케줄러가 실행 중입니다. 종료하려면 Ctrl+C를 누르세요.")
        print(f"다음 실행 예정: {schedule.next_run()}")
        
        try:
            while True:
                schedule.run_pending()
                time.sleep(30)
                
        except KeyboardInterrupt:
            logging.info("스케줄러 종료")
            print("\n프로그램을 종료합니다.")

if __name__ == "__main__":
    main()
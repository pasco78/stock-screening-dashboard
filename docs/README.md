# 주식 스크리닝 자동화 스케줄러

## 📋 설치된 파일들

1. **stock_screening_scheduler.py** - 메인 스케줄러 프로그램
2. **run_scheduler.bat** - 스케줄러 실행용 배치 파일
3. **setup_windows_task.bat** - Windows 작업 스케줄러 등록용
4. **requirements.txt** - 필요한 Python 라이브러리 목록

## 🚀 사용 방법

### 1. 필요한 라이브러리 설치
```bash
pip install -r requirements.txt
```

### 2. 스케줄러 실행 옵션

#### 옵션 A: Python으로 직접 실행
```bash
python stock_screening_scheduler.py
```
실행 후 다음 중 선택:
- **1**: 지금 즉시 실행
- **2**: 매일 오전 9시에 실행
- **3**: 매일 오후 6시에 실행
- **4**: 사용자 지정 시간
- **5**: 테스트 모드 (1분마다 실행)

#### 옵션 B: 배치 파일로 실행
```bash
run_scheduler.bat
```

#### 옵션 C: Windows 작업 스케줄러에 등록 (자동 실행)
1. `setup_windows_task.bat`를 **관리자 권한**으로 실행
2. 매일 오전 9시에 자동으로 실행되도록 등록됨

## 📊 주요 기능

### 자동화 기능
- ✅ **매일 자동 실행**: 지정된 시간에 자동으로 데이터 수집
- ✅ **로깅**: 모든 활동을 `stock_screening.log` 파일에 기록
- ✅ **백업**: 실행할 때마다 날짜별 백업 파일 생성
- ✅ **오류 처리**: API 오류 시 자동 재시도 및 로깅

### 수집 데이터
- 50개 주요 종목의 실시간 가격
- 1년 전 가격 대비 수익률
- 최근 12개월 배당 합계
- 배당수익률 계산

### 생성 파일
- **screening_result.csv**: 최신 스크리닝 결과
- **screening_result_YYYYMMDD_HHMMSS.csv**: 백업 파일
- **stock_screening.log**: 실행 로그

## 🔧 설정 변경

### 종목 리스트 변경
`stock_screening_scheduler.py` 파일의 22번째 줄에서 `symbols` 리스트 수정

### API 키 변경
`stock_screening_scheduler.py` 파일의 20번째 줄에서 `API_KEY` 수정

### 실행 시간 변경
Windows 작업 스케줄러에서:
1. Win + R → `taskschd.msc` 실행
2. "StockScreeningDaily" 작업 찾기
3. 속성 → 트리거 → 편집

## 📝 로그 확인

실행 로그는 `stock_screening.log` 파일에서 확인:
```
2025-08-13 19:53:26,619 - INFO - 주식 스크리닝 시작
2025-08-13 19:53:26,620 - INFO - 데이터 수집 기간: 2024-08-13 ~ 2025-08-13
...
```

## 🌐 웹 대시보드 연동

생성된 `screening_result.csv` 파일은 자동으로 웹 대시보드(`index.html`)에서 읽어와 표시됩니다.

## ⚠️ 주의사항

1. **API 제한**: Financial Modeling Prep API는 분당 호출 제한이 있음
2. **네트워크 연결**: 실행 시 인터넷 연결 필요
3. **Python 경로**: Windows 작업 스케줄러 사용 시 Python이 PATH에 등록되어 있어야 함
4. **관리자 권한**: Windows 작업 스케줄러 등록 시 필요

## 🔍 문제 해결

### 한글 깨짐 문제
Windows 명령 프롬프트에서 한글이 깨지는 경우:
```bash
chcp 65001
```

### 스케줄러가 실행되지 않을 때
1. Python이 PATH에 있는지 확인
2. 필요한 라이브러리가 설치되었는지 확인
3. `stock_screening.log` 파일에서 오류 확인

### API 오류
- API 키가 유효한지 확인
- API 호출 제한에 걸렸는지 확인
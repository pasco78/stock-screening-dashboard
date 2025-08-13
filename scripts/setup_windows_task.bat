@echo off
echo ========================================
echo Windows 작업 스케줄러 등록
echo ========================================
echo.

REM 관리자 권한 확인
net session >nul 2>&1
if %errorLevel% NEQ 0 (
    echo 이 스크립트는 관리자 권한으로 실행해야 합니다!
    echo 파일을 우클릭하고 "관리자 권한으로 실행"을 선택하세요.
    pause
    exit /b 1
)

echo 작업 스케줄러에 주식 스크리닝 작업을 등록합니다.
echo.

REM 작업 이름
set TASK_NAME="StockScreeningDaily"

REM Python 실행 파일 경로 (시스템에 맞게 수정 필요)
set PYTHON_PATH=python

REM 스크립트 경로
set SCRIPT_PATH=C:\project46\stock_screening_scheduler.py

REM 기존 작업이 있으면 삭제
schtasks /delete /tn %TASK_NAME% /f >nul 2>&1

REM 새 작업 생성 (매일 오전 9시 실행)
schtasks /create /tn %TASK_NAME% /tr "%PYTHON_PATH% %SCRIPT_PATH%" /sc daily /st 09:00 /f

if %errorLevel% EQU 0 (
    echo.
    echo ✓ 작업이 성공적으로 등록되었습니다!
    echo   작업 이름: %TASK_NAME%
    echo   실행 시간: 매일 오전 9시
    echo.
    echo 작업 스케줄러에서 확인하려면:
    echo 1. Win + R 키를 누르고 taskschd.msc 입력
    echo 2. 작업 스케줄러 라이브러리에서 %TASK_NAME% 확인
) else (
    echo.
    echo ✗ 작업 등록에 실패했습니다.
    echo   오류 코드: %errorLevel%
)

echo.
pause
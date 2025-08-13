# GitHub 업로드 가이드

## 🚀 GitHub에 프로젝트 올리기

### 1. GitHub 저장소 생성
1. [GitHub.com](https://github.com) 로그인
2. 우측 상단 `+` 버튼 → `New repository` 클릭
3. Repository 설정:
   - **Repository name**: `stock-screening-dashboard` (또는 원하는 이름)
   - **Description**: "Automated stock screening system with web dashboard for top 100 market cap stocks"
   - **Public** 또는 **Private** 선택
   - ⚠️ **중요**: `Add a README file` 체크하지 않기 (이미 있음)
   - `Create repository` 클릭

### 2. 로컬 저장소를 GitHub에 연결

GitHub에서 생성한 저장소 URL을 복사한 후:

```bash
# HTTPS 방식 (추천)
git remote add origin https://github.com/YOUR_USERNAME/stock-screening-dashboard.git

# 또는 SSH 방식 (SSH 키 설정 필요)
git remote add origin git@github.com:YOUR_USERNAME/stock-screening-dashboard.git
```

### 3. 코드 푸시

```bash
# 첫 번째 푸시 (main 브랜치로)
git branch -M main
git push -u origin main
```

### 4. API 키 보안 설정 ⚠️

**중요**: API 키가 코드에 하드코딩되어 있습니다. GitHub에 올리기 전에:

#### 옵션 1: 환경 변수 사용 (추천)
1. `.env` 파일 생성:
```
API_KEY=rSrGyRGoESHwyrRogyaNFYWW8u4SSOlq
```

2. 코드 수정 (src/stock_screening_main.py):
```python
import os
from dotenv import load_dotenv

load_dotenv()
API_KEY = os.getenv("API_KEY")
```

3. requirements.txt에 추가:
```
python-dotenv>=1.0.0
```

#### 옵션 2: GitHub Secrets 사용 (GitHub Actions용)
1. GitHub 저장소 → Settings → Secrets and variables → Actions
2. `New repository secret` 클릭
3. Name: `FMP_API_KEY`
4. Value: API 키 입력

### 5. 추가 명령어

```bash
# 상태 확인
git status

# 변경사항 확인
git log --oneline

# 브랜치 확인
git branch

# 원격 저장소 확인
git remote -v

# 새로운 변경사항 커밋
git add .
git commit -m "커밋 메시지"
git push
```

### 6. GitHub Pages로 웹 대시보드 호스팅 (선택사항)

1. GitHub 저장소 → Settings → Pages
2. Source: `Deploy from a branch`
3. Branch: `main` → `/web` 폴더 선택
4. Save 클릭
5. 몇 분 후 `https://YOUR_USERNAME.github.io/stock-screening-dashboard/` 에서 확인

### 7. README 뱃지 추가 (선택사항)

README.md 상단에 추가:

```markdown
![Python](https://img.shields.io/badge/python-3.11+-blue.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)
![Last Commit](https://img.shields.io/github/last-commit/YOUR_USERNAME/stock-screening-dashboard)
```

## 📝 체크리스트

- [ ] GitHub 계정 생성/로그인
- [ ] 새 저장소 생성
- [ ] API 키 보안 처리
- [ ] git remote add 실행
- [ ] git push 실행
- [ ] 저장소 공개/비공개 설정 확인

## ⚠️ 주의사항

1. **API 키 노출 금지**: 절대 API 키를 그대로 GitHub에 올리지 마세요
2. **개인정보 제거**: 로그 파일에 개인정보가 없는지 확인
3. **라이선스 추가**: 필요시 LICENSE 파일 추가
4. **.gitignore 확인**: 민감한 파일이 제외되었는지 확인

## 🔗 유용한 링크

- [GitHub Docs](https://docs.github.com)
- [Git 기본 명령어](https://git-scm.com/docs)
- [GitHub Desktop](https://desktop.github.com/) - GUI 도구
<div align="center">

<img src="assets/banner.png" alt="시험감독 배정" width="560">

# 시험감독 배정

**감독표 짜느라 야근하던 날은 이제 끝**<br>
버튼 한 번으로 공평하게 나누는 학교 시험감독 자동 배정 프로그램

[![최신 버전](https://img.shields.io/github/v/release/cordmin/examproctor?label=%EC%B5%9C%EC%8B%A0%20%EB%B2%84%EC%A0%84&style=flat-square&color=1f2328&labelColor=1f2328)](https://github.com/cordmin/examproctor/releases/latest) [![다운로드](https://img.shields.io/github/downloads/cordmin/examproctor/total?label=%EB%8B%A4%EC%9A%B4%EB%A1%9C%EB%93%9C&style=flat-square&color=1f2328&labelColor=1f2328)](https://github.com/cordmin/examproctor/releases) ![Windows](https://img.shields.io/badge/Windows-1f2328?style=flat-square&logo=windows&logoColor=white) [![MIT License](https://img.shields.io/badge/MIT_License-1f2328?style=flat-square)](LICENSE)

### [최신 버전 내려받기 &rarr;](https://github.com/cordmin/examproctor/releases/latest)

</div>

<br>

<p align="center">
  <img src="assets/screenshot-result.png" alt="시험감독 배정 결과 화면 (예시 명단)" width="100%">
</p>

## 주요 기능

- **버튼 한 번으로 배정** — 정감독·부감독·복도감독·수업감독까지 규칙에 맞춰 자동 배정
- **피할 시간 자동 제외** — 본인 과목 시험 시간, 담임 학급 시험 시간 배정 금지
- **공평한 분배** — 감독 종류별 피로도 점수로 누적 부담을 고르게
- **시간표 불러오기** — 압핀·컴시간 주간 시간표로 배정 제외 자동 입력
- **드래그 교체** — 드래그로 맞교환, 우클릭으로 대신 들어갈 교사 선택
- **검증과 엑셀 출력** — 빈자리·중복 배정 재검사, 교사별·학년별 표 내려받기
- **명단은 내 PC에만** — 서버·로그인 없음, 교사 명단 외부 전송 없음

## 시작하기

1. [**Releases**](https://github.com/cordmin/examproctor/releases/latest)에서 `ExamProctorSetup.exe` 내려받아 설치
2. **기초 설정**에 시험 일정, 시험 과목, 학년별 학급 수 입력
3. **감독 명단**에서 **감독명단 양식** 작성 후 **명단 불러오기**
4. **배정 제외**에 감독 불가 시간 표시. **불러오기**로 주간 시간표에서 자동 입력 가능
5. **배정 실행** 후 **배정 결과** 확인, **배정 결과 내려받기**로 엑셀 저장

> 설치 중 'Windows의 PC 보호' 창이 뜨면 **추가 정보** → **실행** · 경고 창 없는 설치는 [Microsoft Store](https://apps.microsoft.com/detail/9MVZN3HKWFGN)

## 문제 신고

언제, 어느 화면에서 생겼는지 화면 캡처와 함께 [이슈](https://github.com/cordmin/examproctor/issues)에 기록. 다음 버전에 반영.

## 사용한 오픈소스

- 화면 · [Tailwind CSS](https://tailwindcss.com) (MIT), [flatpickr](https://github.com/flatpickr/flatpickr) (MIT), [Lucide](https://lucide.dev) 아이콘 (ISC)
- 창·엑셀 · [pywebview](https://github.com/r0x0r/pywebview) (BSD-3-Clause), [openpyxl](https://openpyxl.readthedocs.io) (MIT)
- 글꼴 · [Noto Serif KR](https://fonts.google.com/noto/specimen/Noto+Serif+KR), [Pretendard](https://github.com/orioncactus/pretendard) (SIL OFL 1.1)
- 그 밖의 구성 요소 라이선스는 [THIRD-PARTY-NOTICES](src/THIRD-PARTY-NOTICES.txt) 참고

<details>
<summary><b>소스 실행과 빌드</b></summary>

<br>

작업 전 [AGENTS.md](AGENTS.md) 확인. 설치판은 `main`, 스토어판은 `store` 분기에서 관리.

Python 3.12 이상, Microsoft Edge WebView2 필요. 버전은 `src/main.py`의 `APP_VERSION`.

```powershell
python -m pip install -r requirements.txt
python src/main.py
```

`프로그램 실행.bat`으로도 실행 가능. 자동 저장·창 설정은 소스 실행 시 `.local/`, 설치판은 `%APPDATA%/시험감독배정/`에 보관.

- `src/` — 실행 소스, 화면 라이브러리, 아이콘·글꼴
- `tests/unit/` — 배정 규칙, 입출력, 업데이트, 자산 검사
- `tests/browser/` — Edge에서 조작·레이아웃을 확인하는 회귀 검사
- `tests/desktop/` — Windows 창·설치 파일 검사
- `tests/fixtures/` — 검사 전용 가상 데이터. 앱·공유소스에는 미포함
- `scripts/` — 검사 실행, 개인정보처리방침 생성, 공유소스 내보내기
- `docs/privacy/` — 공개 개인정보처리방침 페이지
- `.local/` — 개인 자료·백업·테스트 도구. Git·공유 대상 제외

화면은 기본 설정(`tab-setup.js`), 감독 명단(`tab-teachers.js`), 배정 제외(`tab-absences.js`), 결과 표(`tab-result.js`), 드래그·교체(`result-interactions.js`), 검증(`tab-validate.js`)으로 구분. `state.js`는 공통 상태, `ui.js`·`shell.js`는 공통 UI·창. 스크립트 순서는 `index.html`에서 관리.

**검사** — 브라우저 검사는 Node.js·Microsoft Edge 필요. 실제 창 검사는 `tests/desktop/`에서 별도 실행.

```powershell
python scripts/test.py --unit
npm install --prefix .local/test-tools playwright@1.65.0 pngjs@7.0.0
python scripts/test.py --ui
```

**빌드** — Inno Setup 6 필요. 실행 파일은 `src/dist/`, 설치 파일은 `src/Output/`에 생성.

```powershell
python -m pip install -r requirements-build.txt
cd src
python -m PyInstaller 시험감독배정시스템.spec
ISCC /DMyAppVersion=1.7.6 installer.iss
```

**배포** — 버전과 `RELEASE_NOTES.md` 수정 후 `main`에 푸시하면 GitHub Actions가 검사·빌드·릴리스. 기존 태그는 덮어쓰지 않음. `scripts/build_privacy.py`는 개인정보처리방침을 앱·설치 사용권·공개 페이지에 반영. 공유소스는 커밋 후 `python scripts/export_source.py --output "공유소스 폴더의 전체 경로"`로 내보내기(기존 폴더는 `.local/share-backups/`에 먼저 백업).

</details>

<br>

<div align="center">
<sub>MIT License · 화면 사진 속 이름은 모두 예시용 가짜 명단</sub>
</div>

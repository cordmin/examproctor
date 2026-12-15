"""시험감독 배정 프로그램 — 진입점과 JS 브리지.

이 파일은 창을 띄우고 프론트엔드(index.html)의 호출을 받는 역할만 한다.
실제 일은 도메인 모듈이 한다:

    labels.py     배정 라벨 해석, 규칙 판정
    scheduler.py  자동 배정 알고리즘
    validator.py  사후 검증, 통계 집계
    excel.py      엑셀 양식/명단/결과 파일

파일 대화상자만 여기서 처리하고 경로를 모듈에 넘긴다.
그래서 도메인 모듈은 webview 없이도 단독 실행·검증이 가능하다.
"""
import ctypes
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import traceback
from threading import Thread
import urllib.request

import webview

import excel
from labels import check_label
from scheduler import run_algorithm
from validator import summarize

EMPTY_DATA = {
    "config": {"examName": "", "grades": [], "classes": {}, "special": {}, "separated": {}, "hallways": {},
               "subjects": [], "examDates": [], "rules": {}, "invigCounts": {}},
    "teachers": [], "periods": [], "classSubjects": {}, "assignments": {}, "validation": {},
}

# 배포했던 기본 예시의 지문만 보관한다. 실제 더미 자료를 실행 파일에 포함하지 않는다.
LEGACY_SAMPLE_DIGESTS = {
    '9904f8dfe7587782b3f5777647808b3f96ce447fecd302e76b18d7a339df985e',
    '11e9e005eb5a28a8774ac98471271cfc87d737110f916434bfd269dd2ccdfe91',
}


def legacy_sample_digest(data):
    normalized = json.loads(json.dumps(data))
    for counts in normalized.get('config', {}).get('invigCounts', {}).values():
        # 이전 화면에서 강제로 적용하던 1인 감독 값의 차이만 정규화한다.
        counts['special'] = counts['separated'] = 1
    content = json.dumps(normalized, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    return hashlib.sha256(content.encode('utf-8')).hexdigest()


# 화면은 자료 글자를 HTML 로 그린다. 파일에서 온 글자가 명령이 되지 않도록 모양이 비슷한 글자로 바꾼다.
SAFE_CHARS = str.maketrans({'<': '＜', '>': '＞', '"': '”', "'": '’', '`': '’', '&': '＆'})


def clean_text(value):
    if isinstance(value, str):
        return value.translate(SAFE_CHARS)
    if isinstance(value, list):
        return [clean_text(item) for item in value]
    if isinstance(value, dict):
        return {clean_text(key): clean_text(item) for key, item in value.items()}
    return value


XLSX_TYPES = ('Excel 파일 (*.xlsx)', '모든 파일 (*.*)')
# 창 아래 파일 종류 칸에 무엇을 고르는 창인지 보이게 한다
TEACHER_TYPES = ('감독명단 양식 (*.xlsx)', '모든 파일 (*.*)')
TIMETABLE_TYPES = ('주간시간표 (*.xlsx)', '모든 파일 (*.*)')
JSON_TYPES = ('JSON 파일 (*.json)', '모든 파일 (*.*)')

# 변경 성격에 맞춰 전체 버전을 지정한다. release.yml이 이 값으로 배포한다.
APP_VERSION = '1.7.4'
# 업데이트를 받을 GitHub 공개 저장소 'owner/repo'. 비어 있으면 업데이트 확인을 건너뛴다 (켤 때 최신 릴리스와 비교).
UPDATE_REPO = 'cordmin/examproctor'
# 릴리스에 올리는 설치 파일 이름. installer.iss 의 OutputBaseFilename 과 같아야 한다.
SETUP_ASSET = 'ExamProctorSetup.exe'
# 업데이트 주소에 들어가는 버전 이름에는 경로를 바꾸는 글자(/, \, % 등)를 쓸 수 없다.
SAFE_TAG = re.compile(r'[A-Za-z0-9][A-Za-z0-9._-]*')


def version_tuple(v):
    return tuple(int(x) for x in v.lstrip('v').split('.'))


class Api:
    def __init__(self):
        # 설치판은 프로그램 폴더 대신 사용자 폴더에 자동 저장한다 (업데이트·재설치에도 유지).
        if getattr(sys, 'frozen', False):
            data_dir = os.path.join(os.environ.get('APPDATA', '.'), '시험감독배정')
            os.makedirs(data_dir, exist_ok=True)
            self.data_file = os.path.join(data_dir, 'timetable_data.json')
        else:
            data_dir = os.path.abspath(os.environ.get('EXAMPROCTOR_DATA_DIR') or os.path.join(os.path.dirname(__file__), '..', '.local'))
            os.makedirs(data_dir, exist_ok=True)
            self.data_file = os.path.join(data_dir, 'timetable_data.json')
        self.data = self.load_data()
        # 마지막 창 위치·크기. 자동 저장 파일과 같은 폴더에 둔다.
        self.window_file = os.path.join(os.path.dirname(os.path.abspath(self.data_file)), 'window.json')
        # 화면 설정(가이드 투어 다시 보지 않기 등). 웹뷰 저장소는 창을 닫으면 지워지므로 파일에 둔다.
        self.settings_file = os.path.join(os.path.dirname(os.path.abspath(self.data_file)), 'settings.json')
        self._win = None        # webview.create_window() 결과. 창 제어에 쓴다.
        self._maximized = False
        self._allow_close = False
        self._close_pending = False
        self._normal_bounds = None   # 최대화 직전 위치·크기. 복원할 때 쓴다.

    # ── 프레임리스 창 제어 ────────────────────────────────────────────
    # frameless=True 라 OS 타이틀바가 없다. index.html 의 커스텀 타이틀바와
    # 가장자리 리사이즈 핸들이 아래 메서드들을 호출한다.

    def minimize_window(self):
        if self._win:
            self._win.minimize()

    def toggle_maximize(self):
        if not self._win:
            return
        if self._maximized:
            self._apply_bounds(*self._normal_bounds)
            self._maximized = False
        else:
            self._normal_bounds = (self._win.x, self._win.y, self._win.width, self._win.height)
            self._apply_bounds(*self._work_area())
            self._maximized = True

        self._sync_maximize_button()
        return self._maximized

    def _sync_maximize_button(self):
        if self._win:
            self._win.evaluate_js(f"window.setMaximized && window.setMaximized({json.dumps(self._maximized)})")

    def is_maximized(self):
        return self._maximized

    # 테두리 없는 창은 OS 최대화(WindowState)를 쓰면 창이 화면 모서리에서 밀려 열리고
    # 작업 표시줄까지 덮는다. 그래서 작업 영역(작업 표시줄 뺀 화면) 크기로 직접 맞춘다.
    def _work_area(self):
        class MONITORINFO(ctypes.Structure):
            _fields_ = [('cbSize', ctypes.c_ulong), ('rcMonitor', ctypes.c_long * 4),
                        ('rcWork', ctypes.c_long * 4), ('dwFlags', ctypes.c_ulong)]
        user32 = ctypes.windll.user32
        hwnd = self._win.native.Handle.ToInt32()
        mi = MONITORINFO(cbSize=ctypes.sizeof(MONITORINFO))
        user32.GetMonitorInfoW(user32.MonitorFromWindow(hwnd, 2), ctypes.byref(mi))
        scale = user32.GetDpiForWindow(hwnd) / 96   # 물리 픽셀 -> pywebview 논리 픽셀
        left, top, right, bottom = mi.rcWork
        return left / scale, top / scale, (right - left) / scale, (bottom - top) / scale

    def _apply_bounds(self, x, y, w, h):
        self._win.move(int(x), int(y))
        self._win.resize(int(w), int(h))

    def close_window(self):
        if self._win:
            self.save_window_state()
            self._win.destroy()

    def on_closing(self):
        if self._allow_close:
            self.save_window_state()
            return
        # Windows 닫기 이벤트에서 JS 응답을 기다리면 UI 스레드가 멈춘다.
        if not self._close_pending:
            self._close_pending = True
            Thread(target=self._confirm_close, daemon=True).start()
        return False

    def _confirm_close(self):
        try:
            # 닫기 여부는 앱 테마의 모달에서 선택한다. UI 스레드는 기다리지 않는다.
            handled = self._win.evaluate_js('window.requestClose ? window.requestClose() : false')
            if handled is False:  # 화면이 아직 로드되기 전에는 편집한 데이터가 없다.
                self.finish_close(False)
        except Exception as e:
            self._close_pending = False
            print(f"종료 전 저장 확인 실패: {e}")

    def cancel_close(self):
        self._close_pending = False

    def finish_close(self, save=False, data=None):
        if save:
            result = self.save_data_dialog(data, '시험감독_배정결과.json')
            if not result['success']:
                return result
        self._allow_close = True
        self.close_window()
        return {"success": True}

    def load_window_state(self):
        try:
            with open(self.window_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (OSError, ValueError):
            return None

    def save_window_state(self):
        try:
            x, y, w, h = self._normal_bounds if self._maximized else                 (self._win.x, self._win.y, self._win.width, self._win.height)
            if x < -10000:   # 최소화된 채로 닫으면 좌표가 -32000 이 된다
                return
            self._write_json(self.window_file, {'x': x, 'y': y, 'w': w, 'h': h, 'maximized': self._maximized})
        except Exception as e:
            print(f"창 크기 저장 실패: {e}")

    def get_bounds(self):
        if not self._win:
            return {'x': 0, 'y': 0, 'w': 0, 'h': 0}
        return {'x': self._win.x, 'y': self._win.y,
                'w': self._win.width, 'h': self._win.height}

    def set_bounds(self, x, y, w, h):
        if not self._win:
            return
        safe_x = max(-50, int(x))
        safe_y = max(0, int(y))
        self._win.move(safe_x, safe_y)
        self._win.resize(int(w), int(h))
        # 직접 크기를 바꿨으면 최대화 상태가 아니다 (더블클릭 토글 동기화)
        self._maximized = False
        self._sync_maximize_button()

    # ── 파일 대화상자 ────────────────────────────────────────────────

    def _ask_save(self, filename, file_types, directory=""):
        return webview.windows[0].create_file_dialog(
            webview.SAVE_DIALOG, directory=directory, save_filename=filename, file_types=file_types)

    def _ask_open(self, file_types, directory=""):
        return webview.windows[0].create_file_dialog(
            webview.OPEN_DIALOG, directory=directory, allow_multiple=False, file_types=file_types)

    # ── 데이터 저장 / 불러오기 ───────────────────────────────────────

    def load_data(self):
        data = json.loads(json.dumps(EMPTY_DATA))
        if os.path.exists(self.data_file):
            with open(self.data_file, 'r', encoding='utf-8-sig') as f:
                data = json.load(f)
        migration_file = self.data_file + '.sample-migration.json'
        if not os.path.exists(migration_file):
            if legacy_sample_digest(data) in LEGACY_SAMPLE_DIGESTS:
                backup = self.data_file + '.legacy-example.bak'
                if not os.path.exists(backup):
                    shutil.copy2(self.data_file, backup)
                data = json.loads(json.dumps(EMPTY_DATA))
                self._write_json(self.data_file, data)
            # 한 번만 검사한다. 이후 사용자가 직접 연 예시는 자동 삭제하지 않는다.
            self._write_json(migration_file, {'completed': True})
        return clean_text(data)

    def _write_json(self, path, data):
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def get_initial_data(self):
        return self.data

    def get_settings(self):
        try:
            with open(self.settings_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (OSError, ValueError):
            return {}

    def set_setting(self, key, value):
        settings = self.get_settings()
        settings[key] = value
        try:
            self._write_json(self.settings_file, settings)
            return {"success": True}
        except OSError as e:
            print(f"설정 저장 실패: {e}")
            return {"success": False, "error": str(e)}

    def save_data_dialog(self, data, default_filename):
        result = self._ask_save(default_filename, JSON_TYPES)
        if not result:
            return {"success": False, "canceled": True}
        try:
            self.data = data
            # 사용자가 고른 경로와 자동 복구용 파일 양쪽에 쓴다.
            self._write_json(result[0], self.data)
            self._write_json(self.data_file, self.data)
            return {"success": True, "path": result[0]}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def _example_dir(self):
        # 예시 파일이 있는 곳: 설치판은 프로그램 폴더, 작업 중에는 src 폴더
        return os.path.dirname(sys.executable) if getattr(sys, 'frozen', False) else os.path.dirname(os.path.abspath(__file__))

    def load_data_dialog(self):
        result = self._ask_open(JSON_TYPES, self._example_dir())
        if not result:
            return {"success": False, "canceled": True}
        try:
            with open(result[0], 'r', encoding='utf-8') as f:
                self.data = clean_text(json.load(f))
            self._write_json(self.data_file, self.data)
            return {"success": True, "data": self.data}
        except Exception as e:
            return {"success": False, "error": str(e)}

    # ── 엑셀 ─────────────────────────────────────────────────────────

    def download_template(self):
        result = self._ask_save('감독명단_일괄등록양식.xlsx', TEACHER_TYPES, self._template_dir())
        if not result:
            return {"success": False, "canceled": True}
        try:
            # 지금 명단과 상관없이 늘 같은 양식(예시 파일의 이름·교과·담임·참고)을 준다
            excel.write_template(result[0], self._example_teachers())
            self.set_setting('templateDir', os.path.dirname(result[0]))
            return {"success": True, "path": result[0]}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def _example_teachers(self):
        # 양식에 넣을 예시: 배정결과 예시 파일의 이름·교과·담임·참고 (실행 파일에 이름을 넣지 않는다)
        try:
            with open(os.path.join(self._example_dir(), '시험감독_배정결과(예시).json'), encoding='utf-8') as f:
                return [{key: t.get(key, '') for key in ('name', 'subject', 'homeroom', 'notes')} for t in json.load(f)['teachers']]
        except (OSError, ValueError, KeyError):
            return None  # 예시 파일이 없으면 write_template 의 한 줄 예시를 쓴다

    def _template_dir(self):
        # 명단 양식 저장·불러오기 창을 여는 곳: 마지막으로 양식을 저장한 폴더, 없으면 문서 폴더.
        # 시간표 예시가 있는 프로그램 폴더에서 열려 엉뚱한 파일을 고르는 일을 막는다.
        documents = ctypes.create_unicode_buffer(260)
        ctypes.windll.shell32.SHGetFolderPathW(None, 5, None, 0, documents)  # 5 = 문서 폴더 (OneDrive 로 옮겨도 찾음)
        for folder in (self.get_settings().get('templateDir'), documents.value):
            if folder and os.path.isdir(folder):
                return folder
        return ''

    def upload_excel(self):
        result = self._ask_open(TEACHER_TYPES, self._template_dir())
        if not result:
            return {"success": False, "canceled": True}
        try:
            return {"success": True, "teachers": clean_text(excel.read_teachers(result[0]))}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def import_timetable(self, kind):
        """kind: 'apin' 또는 'comsi'. 고른 메뉴와 파일 종류가 다르면 알려 준다."""
        result = self._ask_open(TIMETABLE_TYPES, self._example_dir())
        if not result:
            return {"success": False, "canceled": True}
        try:
            found, lessons = excel.read_timetable(result[0])
        except Exception as e:
            return {"success": False, "error": str(e)}
        if found != kind:
            names = {'apin': '압핀', 'comsi': '컴시간'}
            return {"success": False, "error": f"고른 파일은 {names[found]} 주간 시간표예요. [{names[found]} 주간 시간표] 메뉴로 불러와 주세요."}
        return {"success": True, "lessons": clean_text(lessons)}

    def export_excel(self, appData, default_filename='시험감독배정_최종결과.xlsx'):
        result = self._ask_save(default_filename, XLSX_TYPES)
        if not result:
            return {"success": False, "canceled": True}
        try:
            excel.write_result(appData, result[0])
            return {"success": True, "path": result[0]}
        except Exception as e:
            print(traceback.format_exc())
            return {"success": False, "error": str(e)}

    # ── 배정 / 검증 ──────────────────────────────────────────────────

    def run_algorithm(self, appData):
        self.data = appData
        res = run_algorithm(appData)
        if res.get('success') or res.get('validation'):
            self.data['validation'] = res['validation']
        return res

    def revalidate(self, appData):
        """수동 교체 후 통계와 검증을 다시 계산한다."""
        try:
            self.data = appData
            teachers = appData.get('teachers', [])
            periods = appData.get('periods', [])
            assignments = appData.get('assignments', {})
            if not appData.get('config', {}).get('grades') or not any(
                assignments.get(t['id'], {}).get(p['id']) not in (None, '', '-')
                for t in teachers for p in periods
            ):
                self.data['validation'] = {}
                return {"success": True, "validation": {}}
            prev = appData.get('validation', {})
            self.data['validation'] = summarize(
                appData.get('teachers', []),
                appData.get('periods', []),
                appData.get('assignments', {}),
                appData.get('classSubjects', {}),
                appData.get('config', {}).get('rules', {}),
                prev.get('logs', []),
                shortage=False,  # 현재 배정을 다시 검사하므로 이전 실행 실패 상태를 물려받지 않는다.
            )
            return {"success": True, "validation": self.data['validation']}
        except Exception as e:
            print(traceback.format_exc())
            return {"success": False, "error": str(e)}

    def check_manual_assignment(self, appData, t_id, p_id, label):
        """배정 결과 화면에서 감독을 수동 교체할 때 호출된다.
        검증 탭의 사후 검사와 같은 check_label() 을 쓰므로 판정이 어긋나지 않는다."""
        try:
            if not label or label == '-':
                return {"valid": True}
            t = next((x for x in appData.get('teachers', []) if x['id'] == t_id), None)
            if not t:
                return {"valid": False, "reason": "교사를 찾을 수 없습니다."}
            problems = check_label(t, p_id, label,
                                   appData.get('classSubjects', {}),
                                   appData.get('config', {}).get('rules', {}))
            if any(category == '제외' for category, _ in problems):
                return {"valid": False, "code": "absence", "reason": "이곳은 [배정 제외] 설정되어 있습니다"}
            if problems:
                return {"valid": False, "reason": "\n".join(msg for _, msg in problems)}
            return {"valid": True}
        except Exception as e:
            print(traceback.format_exc())
            return {"valid": False, "reason": f"검사 중 오류: {e}"}

    # ── 자동 업데이트 ────────────────────────────────────────────────
    # releases/latest 는 최신 태그 페이지로 넘어간다. API 를 쓰지 않으므로
    # 학교처럼 여러 PC 가 한 IP 를 쓰는 곳에서도 호출 제한에 걸리지 않는다.

    def get_version(self):
        return APP_VERSION

    def check_update(self):
        if not UPDATE_REPO:
            return {"available": False, "status": "unconfigured"}
        if not getattr(sys, 'frozen', False):
            return {"available": False, "status": "development"}
        try:
            with urllib.request.urlopen(f'https://github.com/{UPDATE_REPO}/releases/latest', timeout=5) as r:
                tag = r.geturl().rstrip('/').rsplit('/', 1)[-1]
            if version_tuple(tag) <= version_tuple(APP_VERSION):
                return {"available": False, "status": "latest", "version": tag}
            return {"available": True, "version": tag, "current": f"v{APP_VERSION}", "notes": self._release_notes(tag)}
        except Exception as e:   # 오프라인이거나 릴리스가 없으면 조용히 넘어간다
            print(f"업데이트 확인 실패: {e}")
            return {"available": False, "status": "error", "error": str(e)}

    def _release_notes(self, tag, limit=4):
        """그 버전 태그의 RELEASE_NOTES.md 에서 '- ' 항목만 몇 줄 가져온다. 못 읽으면 빈 목록."""
        if not SAFE_TAG.fullmatch(tag):
            return []
        try:
            url = f'https://raw.githubusercontent.com/{UPDATE_REPO}/{tag}/RELEASE_NOTES.md'
            with urllib.request.urlopen(url, timeout=5) as r:
                text = r.read().decode('utf-8-sig')
            return [line[2:].strip() for line in text.splitlines() if line.startswith('- ')][:limit]
        except Exception as e:
            print(f"업데이트 내역 확인 실패: {e}")
            return []

    def install_update(self, tag, data=None):
        """설치 파일을 받아 조용히 설치하도록 띄우고 창을 닫는다. 설치가 끝나면 설치 파일이 프로그램을 다시 켠다."""
        if not isinstance(tag, str) or not SAFE_TAG.fullmatch(tag):
            return {"success": False, "error": "버전 이름이 올바르지 않습니다."}
        try:
            url = f'https://github.com/{UPDATE_REPO}/releases/download/{tag}/{SETUP_ASSET}'
            path = os.path.join(tempfile.gettempdir(), SETUP_ASSET)
            urllib.request.urlretrieve(url, path)
            if data is not None:
                self.data = data
            self._write_json(self.data_file, self.data)
            log_path = os.path.join(os.path.dirname(os.path.abspath(self.data_file)), 'update-install.log')
            env = {**os.environ, 'PYINSTALLER_RESET_ENVIRONMENT': '1'}
            bundle_dir = getattr(sys, '_MEIPASS', None)
            # PyInstaller 의 DLL 검색 경로를 설치 파일에 상속하지 않는다.
            if sys.platform == 'win32' and bundle_dir:
                ctypes.windll.kernel32.SetDllDirectoryW(None)
            try:
                subprocess.Popen([path, '/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART',
                                  '/CLOSEAPPLICATIONS', '/FORCECLOSEAPPLICATIONS',
                                  '/NORESTARTAPPLICATIONS', f'/LOG={log_path}'],
                                 cwd=os.path.dirname(sys.executable), env=env,
                                 creationflags=subprocess.DETACHED_PROCESS)
            finally:
                if sys.platform == 'win32' and bundle_dir:
                    ctypes.windll.kernel32.SetDllDirectoryW(ctypes.c_wchar_p(bundle_dir))
            self._allow_close = True
            self.close_window()
            return {"success": True}
        except Exception as e:
            print(traceback.format_exc())
            return {"success": False, "error": str(e)}

    def get_resource_path(self, relative_path):
        base_path = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))
        return os.path.join(base_path, relative_path)


if __name__ == '__main__':
    api = Api()

    # 기준 크기 1280x800 의 0.8배. shell.js 의 MIN_W/MIN_H 와 맞춘다.
    # 1366x768 노트북, 1920x1080 @150% 배율에서도 창이 화면 안에 들어간다.
    min_w, min_h = 1024, 640
    # 처음 켤 때 크기. 이후로는 마지막에 쓰던 위치·크기(window.json)로 연다.
    # 화면 안 요소 크기는 shell.js 가 창 크기에 맞춘다.
    win_w, win_h = 1280, 800
    win_x, win_y = None, None
    saved = api.load_window_state()

    try:
        screens = webview.screens
        # 저장된 위치가 지금 연결된 모니터 안에 있을 때만 쓴다 (모니터를 뺐을 수도 있다)
        if saved and any(sc.x <= saved['x'] + 50 < sc.x + sc.width and sc.y <= saved['y'] + 50 < sc.y + sc.height
                         for sc in screens):
            win_x, win_y, win_w, win_h = int(saved['x']), int(saved['y']), int(saved['w']), int(saved['h'])
        elif screens:
            primary_screen = screens[0]
            win_w, win_h = min(win_w, primary_screen.width), min(win_h, primary_screen.height)
            win_x = max(0, int((primary_screen.width - win_w) / 2))
            win_y = max(0, int((primary_screen.height - win_h) / 2))
            saved = None
    except Exception as e:
        print(f"화면 위치 계산 중 오류 (기본값 사용): {e}")
        saved = None

    # frameless: 타이틀바를 index.html 이 직접 그린다.
    # easy_drag=False: 창 전체가 아니라 .pywebview-drag-region 만 드래그 대상이 된다.
    #                  (True 면 표 위에서 드래그할 때 창이 따라 움직인다)
    api._win = webview.create_window(
        '시험감독 배정',
        api.get_resource_path('index.html'),
        js_api=api,
        width=win_w, height=win_h,
        x=win_x, y=win_y,
        min_size=(min_w, min_h),
        frameless=True,
        easy_drag=False,
    )
    api._win.events.closing += api.on_closing   # Alt+F4, 작업 표시줄에서 닫기

    # create_window 의 크기는 테두리를 없애면서 조금 줄어든다. 그대로 두면 켤 때마다
    # 창이 작아지므로, 창이 뜬 뒤 저장된 크기를 다시 정확히 맞춘다.
    def restore_window():
        if not saved:
            return
        api._win.events.shown.wait()
        api._apply_bounds(win_x, win_y, win_w, win_h)
        if saved.get('maximized'):
            api.toggle_maximize()

    webview.start(restore_window)

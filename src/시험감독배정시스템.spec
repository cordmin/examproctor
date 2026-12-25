import os

# 경로는 모두 이 spec 파일(src 폴더) 기준이다. 결과물은 실행한 위치의 dist\ 에 생긴다.

# 프론트엔드 정적 파일. index.html 의 <script> 순서와 일치해야 한다.
FRONTEND = ['index.html', 'tailwind.min.js',
            'flatpickr.min.js', 'flatpickr.min.css', 'flatpickr-ko.js',
            'state.js', 'labels.js', 'ui.js', 'tour.js',
            'tab-setup.js', 'tab-teachers.js', 'tab-absences.js', 'result-interactions.js', 'tab-result.js', 'tab-validate.js',
            'shell.js', 'updates.js', 'actions.js', 'app.css', 'icon.ico', 'icon.png', 'save-icon.png', 'apin-icon.png', 'comsi-icon.png','motto-serif.woff2', 'motto-serif-LICENSE.txt', 'pretendard.woff2', 'pretendard-LICENSE.txt']

a = Analysis(
    [os.path.join(SPECPATH, 'main.py')],
    pathex=[SPECPATH],
    binaries=[],
    datas=[(os.path.join(SPECPATH, f), '.') for f in FRONTEND],
    hiddenimports=['labels', 'scheduler', 'validator', 'excel'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['numpy', 'PIL', 'Pillow', 'lxml', 'cryptography', 'matplotlib', 'tkinter', 'unittest', 'scipy', 'pandas'],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='시험감독배정시스템',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,  # UPX 압축은 백신 오탐(Trojan:Win32/Bearfoos.A!ml)을 부르므로 끔
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=os.path.join(SPECPATH, 'icon.ico'),
)


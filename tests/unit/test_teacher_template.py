"""감독 명단 양식의 열 너비와 새/기존 제목 가져오기 검사."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from openpyxl import load_workbook

import os as _os, sys as _sys
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', 'src'))
from excel import read_teachers, write_template
from main import Api
from unittest.mock import Mock, patch


def test_teacher_template():
    teachers = [{"name": "남궁민수", "subject": "정보", "homeroom": "1-10", "notes": "참고"},
                {"name": "김민수", "subject": "국어", "homeroom": "", "notes": ""}]
    with TemporaryDirectory() as folder:
        path = Path(folder) / "teachers.xlsx"
        write_template(path, teachers)
        wb = load_workbook(path)
        ws = wb.active
        assert [cell.value for cell in ws[1]] == ["순", "이름", "담당교과", "담임학급", "참고"]
        assert [ws.column_dimensions[c].width for c in "BCD"] == [12, 12, 12]
        assert all(ws[c].alignment.horizontal == "center" for c in ("A1", "B1", "C1", "A2", "B2", "C2"))
        assert [ws.cell(row, 1).value for row in range(2, 4)] == [1, 2]
        for numbered in (True, False):
            if not numbered:
                ws.delete_cols(1)
            for header in ("이름", "성명"):
                ws.cell(1, 2 if numbered else 1, header)
                wb.save(path)
                actual = read_teachers(path)
                assert len(actual) == len(teachers)
                for original, imported in zip(teachers, actual):
                    assert all(imported[key] == value for key, value in original.items())
        wb.close()
        write_template(path)
        assert len(read_teachers(path)) == 1

        # 내려받는 양식은 늘 배정결과 예시 파일의 이름·교과·담임·참고를 그대로 담는다
        example = Api.__new__(Api)._example_teachers()  # 저장 파일을 건드리지 않게 초기화 없이 쓴다
        write_template(path, example)
        imported = read_teachers(path)
        source = json.loads((Path(__file__).resolve().parents[2] / "src" / "시험감독_배정결과(예시).json").read_text(encoding="utf-8"))
        assert len(imported) == len(source["teachers"]) == 61
        for t, row in zip(source["teachers"], imported):
            assert all(row[key] == t[key] for key in ("name", "subject", "homeroom", "notes")), t["name"]

        # 예전 양식(성명·담당교과·담임·참고사항)은 받고, 주간시간표처럼 머리줄이 다른 엑셀은 막는다
        old = load_workbook(path)
        old.active.delete_cols(1)
        for col, header in enumerate(["성명", "담당교과", "담임", "참고사항"], start=1):
            old.active.cell(1, col, header)
        old.save(path)
        assert len(read_teachers(path)) == 61
    src = Path(__file__).resolve().parents[2] / "src"
    for name in ("압핀_주간시간표(예시).xlsx", "컴시간_주간시간표(예시).xlsx"):
        try:
            read_teachers(src / name)
            raise AssertionError(f"{name} 을 감독명단으로 불러옴")
        except ValueError as e:
            assert "감독명단 양식 파일이 아니에요" in str(e)


def test_template_folder():
    """명단 창은 처음엔 문서 폴더, 양식을 저장한 뒤엔 그 폴더에서 열린다. 시간표 예시가 있는 프로그램 폴더가 아니다."""
    with TemporaryDirectory() as folder, patch.dict(_os.environ, {"EXAMPROCTOR_DATA_DIR": str(Path(folder) / "data")}):
        api = Api()
        api._ask_open = Mock(return_value=None)
        api.upload_excel()
        types, first = api._ask_open.call_args.args
        assert types[0].startswith("감독명단 양식") and Path(first).is_dir() and Path(first) != Path(api._example_dir())
        saved = Path(folder) / "mine" / "감독명단_일괄등록양식.xlsx"
        saved.parent.mkdir()
        api._ask_save = Mock(return_value=[str(saved)])
        assert api.download_template()["success"]
        api.upload_excel()
        assert Path(api._ask_open.call_args.args[1]) == saved.parent


if __name__ == "__main__":
    test_teacher_template()
    test_template_folder()
    print("PASS: template headers, equal compact widths, new/legacy import, empty-list example, example roster, timetables refused, dialog folder")

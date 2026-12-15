# -*- coding: utf-8 -*-
from pathlib import Path

import config
from main import 분류_찾기, 결과_내보내기, 집계, 읽기, 정제


def test_가계부_원본은_104행이다():
    assert len(읽기(config.설정()["파일"])) == 104


def test_쉼표가_있는_금액도_정수로_살린다():
    rows, dropped = 정제([{"날짜": "2026-03-02", "항목": "식비", "금액": "35,366"}], config.설정())
    assert rows == [("2026-03-02", "식비", 35366)]
    assert sum(dropped.values()) == 0


def test_빈값과_문자열은_버린다():
    rows, dropped = 정제([
        {"날짜": "1", "항목": "식비", "금액": ""},
        {"날짜": "2", "항목": "식비", "금액": "알 수 없음"},
    ], config.설정())
    assert rows == []
    assert dropped == {"수치가 비어 있음": 1, "숫자가 아님": 1, "범위 밖": 0}


def test_최댓값_경계는_유효하다():
    rows, dropped = 정제([{"날짜": "1", "항목": "교통", "금액": "100000"}], config.설정())
    assert rows == [("1", "교통", 100000)]
    assert sum(dropped.values()) == 0


def test_음수와_최댓값_초과는_버린다():
    rows, dropped = 정제([
        {"날짜": "1", "항목": "식비", "금액": "-1"},
        {"날짜": "2", "항목": "식비", "금액": "100001"},
    ], config.설정())
    assert rows == []
    assert dropped["범위 밖"] == 2


def test_집계와_분류_찾기():
    rows = [("1", "식비", 100), ("2", "교통", 50), ("3", "식비", 30)]
    assert 집계(rows)["식비"] == {"합계": 130, "건수": 2, "최댓값": 100}
    assert 분류_찾기(rows, "식비") == [rows[0], rows[2]]


def test_결과를_csv로_내보낸다(tmp_path: Path):
    output = 결과_내보내기([("1", "식비", 100)], config.설정(), tmp_path / "result.csv")
    assert output.exists()
    assert "식비,100,1,100,원" in output.read_text(encoding="utf-8-sig")


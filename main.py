# -*- coding: utf-8 -*-
"""가계부 CSV를 읽어 분류별 요약을 출력하는 프로그램."""

import argparse
import csv
from pathlib import Path

import config


BASE_DIR = Path(__file__).resolve().parent


def 읽기(경로):
    """CSV 파일을 읽어 사전 목록으로 돌려준다."""
    경로 = Path(경로)
    if not 경로.is_absolute():
        경로 = BASE_DIR / 경로
    try:
        with 경로.open(encoding="utf-8-sig", newline="") as 파일:
            return list(csv.DictReader(파일))
    except (OSError, UnicodeError, csv.Error):
        return []


def 정제(행들, 설정):
    """유효한 (날짜, 분류, 수치) 목록과 버린 행 통계를 돌려준다."""
    남김 = []
    버림 = {"수치가 비어 있음": 0, "숫자가 아님": 0, "범위 밖": 0}
    for 행 in 행들:
        원값 = (행.get(설정["수치열"]) or "").strip()
        if not 원값:
            버림["수치가 비어 있음"] += 1
            continue
        try:
            값 = int(원값.replace(",", ""))
        except ValueError:
            버림["숫자가 아님"] += 1
            continue
        if 값 < 0 or 값 > 설정["최댓값"]:
            버림["범위 밖"] += 1
            continue
        날짜 = (행.get(설정["날짜열"]) or "").strip()
        분류 = (행.get(설정["분류열"]) or "").strip() or "미분류"
        남김.append((날짜, 분류, 값))
    return 남김, 버림


def 집계(남김):
    """분류별 합계, 건수, 최댓값을 한 번에 계산한다."""
    결과 = {}
    for 날짜, 분류, 값 in 남김:
        항목 = 결과.setdefault(분류, {"합계": 0, "건수": 0, "최댓값": 값})
        항목["합계"] += 값
        항목["건수"] += 1
        항목["최댓값"] = max(항목["최댓값"], 값)
    return 결과


def 분류_찾기(남김, 검색어):
    """분류 이름에 검색어가 포함된 행만 돌려준다."""
    검색어 = 검색어.strip().lower()
    if not 검색어:
        return 남김
    return [행 for 행 in 남김 if 검색어 in 행[1].lower()]


def 결과_내보내기(남김, 설정, 경로):
    """분류별 요약을 CSV 파일로 저장한다."""
    경로 = Path(경로)
    경로.parent.mkdir(parents=True, exist_ok=True)
    결과 = 집계(남김)
    with 경로.open("w", encoding="utf-8-sig", newline="") as 파일:
        쓰기 = csv.writer(파일)
        쓰기.writerow(["분류", "합계", "건수", "최댓값", "단위"])
        for 분류 in sorted(결과, key=lambda 이름: (-결과[이름]["합계"], 이름)):
            항목 = 결과[분류]
            쓰기.writerow([분류, 항목["합계"], 항목["건수"], 항목["최댓값"], 설정["단위"]])
    return 경로


def 분석하고_출력하기(남김, 설정):
    """분류별 합계·건수·최댓값과 전체 평균을 출력한다."""
    결과 = 집계(남김)
    단위 = 설정["단위"]
    print("\n[분류별 합계]")
    for 분류, 항목 in sorted(결과.items(), key=lambda 쌍: (-쌍[1]["합계"], 쌍[0])):
        print("  %-12s %10s %s" % (분류, format(항목["합계"], ","), 단위))
    print("\n[분류별 건수]")
    for 분류, 항목 in sorted(결과.items(), key=lambda 쌍: (-쌍[1]["건수"], 쌍[0])):
        print("  %-12s %10s 건" % (분류, format(항목["건수"], ",")))
    print("\n[분류별 최댓값]")
    for 분류, 항목 in sorted(결과.items(), key=lambda 쌍: (-쌍[1]["최댓값"], 쌍[0])):
        print("  %-12s %10s %s" % (분류, format(항목["최댓값"], ","), 단위))
    if 남김:
        print("\n전체 평균: %.1f %s" % (sum(값 for 날짜, 분류, 값 in 남김) / len(남김), 단위))
    else:
        print("\n전체 평균: 분석할 행이 없습니다")


def main(인자=None):
    파서 = argparse.ArgumentParser(description="가계부 CSV 분석")
    파서.add_argument("--find", metavar="분류", help="분류 이름으로 검색")
    파서.add_argument("--export", metavar="파일", help="분류별 요약을 CSV로 저장")
    옵션 = 파서.parse_args(인자)
    설정 = config.설정()
    print("=== %s 분석 ===" % 설정["이름"])
    행들 = 읽기(설정["파일"])
    남김, 버림 = 정제(행들, 설정)
    if 옵션.find:
        남김 = 분류_찾기(남김, 옵션.find)
    print("읽은 행 수: %d" % len(행들))
    print("분석할 행 수: %d" % len(남김))
    print("버린 행 수: %d  (%s)" % (
        sum(버림.values()),
        " · ".join("%s %d" % (이름, 개수) for 이름, 개수 in 버림.items()),
    ))
    분석하고_출력하기(남김, 설정)
    if 옵션.export:
        저장경로 = 결과_내보내기(남김, 설정, 옵션.export)
        print("\n결과 저장: %s" % 저장경로)


if __name__ == "__main__":
    main()


# -*- coding: utf-8 -*-
"""기록 CSV 를 읽어 분류별로 묶어 보는 프로그램.

실행
    python3 main.py

주의
    이 코드는 어딘가 고장나 있습니다. 어디가 왜 고장났는지 찾는 것이
    13주차의 첫 번째 일입니다. 고치기 전에 「명세」부터 복원하세요.
"""
import csv
import re
from datetime import date, datetime

import config
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams["font.family"] = "Malgun Gothic"
plt.rcParams["axes.unicode_minus"] = False


def 읽기(경로):
    """CSV 파일을 읽어 사전 목록으로 돌려준다."""
    행들 = []

    with open(경로, encoding="utf-8") as f:
        for 행 in csv.DictReader(f):
            행들.append(행)
    return 행들


def 정제(행들, 설정):
    """쓸 수 없는 행을 걸러 내고 (날짜, 분류, 수치) 목록으로 바꾼다."""
    남김 = []
    버림 = {"수치가 비어 있음": 0, "숫자가 아님": 0, "범위 밖": 0}

    for 행 in 행들:
        분류 = 행[설정["분류열"]]
        원값 = 행[설정["수치열"]]

        if 원값 is None or 원값.strip() == "":
            버림["수치가 비어 있음"] += 1
            continue

        문자열값 = 원값.strip()
        범위 = re.fullmatch(
            r"([01]\d|2[0-3]):([0-5]\d)~([01]\d|2[0-3]):([0-5]\d)",
            문자열값,
        )

        try:
            if 설정["이름"] == "수면기록" and 범위:
                시작시, 시작분, 끝시, 끝분 = map(int, 범위.groups())
                시작 = 시작시 * 60 + 시작분
                끝 = 끝시 * 60 + 끝분
                값 = ((끝 - 시작) % (24 * 60)) / 60
            else:
                값 = int(원값)
        except ValueError:
            버림["숫자가 아님"] += 1
            continue
        except ValueError:
            버림["숫자가 아님"] += 1
            continue

        if 값 < 0 or 값 > 설정["최댓값"]:
            버림["범위 밖"] += 1
            continue

        남김.append((행[설정["날짜열"]], 분류, 값))

    return 남김, 버림



def 묶기(남김):
    """분류별로 [합계, 건수, 최댓값] 을 한 번에 구한다."""
    결과 = {}
    for 날짜, 분류, 값 in 남김:
        if 분류 not in 결과:
            결과[분류] = [0, 0, 값]        
        결과[분류][0] = 결과[분류][0] + 값
        결과[분류][1] = 결과[분류][1] + 1
        if 값 > 결과[분류][2]:
            결과[분류][2] = 값
    return 결과

def 표_찍기(제목, 표, 단위=""):
    """분류별 숫자 하나를 큰 값부터 줄 세워 찍는다."""
    print()
    print("[%s]" % 제목)
    for 분류 in sorted(표, key=lambda k: -표[k]):
        print("  %-12s %10s %s" % (분류, format(표[분류], ","), 단위))

def 분석하고_출력하기(남김, 설정):
    """분류별 합계 · 건수 · 최댓값과 전체 평균을 화면에 찍는다."""
    단위 = 설정["단위"]      
    묶음 = 묶기(남김)
    합계 = {k: v[0] for k, v in 묶음.items()}
    표_찍기("분류별 합계", 합계, 설정["단위"])
    표_찍기("분류별 건수",  {k: v[1] for k, v in 묶음.items()}, "건")
    표_찍기("분류별 최댓값", {k: v[2] for k, v in 묶음.items()}, 설정["단위"])
    print()
    if len(남김) > 0:
        전체합 = 0
        for 날짜, 분류, 값 in 남김:
            전체합 = 전체합 + 값
        print("전체 평균: %.1f %s" % (전체합 / len(남김), 단위))
    else:
        print("전체 평균: 분석할 행이 없습니다")
    return 합계


def 기간별_비교표(합계, 단위=""):
    """날짜별 합계 딕셔너리를 ISO 주별·월별 합계 표로 출력한다."""
    주별 = {}
    월별 = {}

    for 날짜키, 값 in 합계.items():
        if isinstance(날짜키, datetime):
            날짜 = 날짜키.date()
        elif isinstance(날짜키, date):
            날짜 = 날짜키
        elif isinstance(날짜키, str):
            날짜 = date.fromisoformat(날짜키)
        else:
            raise TypeError("날짜 키는 YYYY-MM-DD 문자열 또는 date 객체여야 합니다")

        주차 = 날짜.isocalendar()
        주키 = "%04d-W%02d" % (주차.year, 주차.week)
        월키 = 날짜.strftime("%Y-%m")
        주별[주키] = 주별.get(주키, 0) + 값
        월별[월키] = 월별.get(월키, 0) + 값

    print()
    print("[주별 비교표]")
    for 주키 in sorted(주별):
        print("  %-10s %10s %s" % (
            주키, format(주별[주키], ","), 단위))

    print()
    print("[월별 비교표]")
    for 월키 in sorted(월별):
        print("  %-10s %10s %s" % (
            월키, format(월별[월키], ","), 단위))

    return {"주별": 주별, "월별": 월별}


def 그래프(합계, 경로="결과.png"):
    """합계 딕셔너리를 막대그래프 PNG로 저장한다."""
    정렬된_합계 = sorted(합계.items(), key=lambda 항목: -항목[1])
    분류들 = [항목[0] for 항목 in 정렬된_합계]
    값들 = [항목[1] for 항목 in 정렬된_합계]

    그림, 축 = plt.subplots()
    try:
        축.bar(분류들, 값들)
        축.set_title("분류별 합계")
        그림.savefig(경로, dpi=150, bbox_inches="tight")
    finally:
        plt.close(그림)


def main():
    설정 = config.설정()
    print("=== %s 분석 ===" % 설정["이름"])

    행들 = 읽기(설정["파일"])
    print("읽은 행 수: %d" % len(행들))

    남김, 버림 = 정제(행들, 설정)
    print("분석할 행 수: %d" % len(남김))
    print("버린 행 수: %d  (%s)" % (
        sum(버림.values()),
        " · ".join("%s %d" % (k, v) for k, v in 버림.items())))

    합계 = 분석하고_출력하기(남김, 설정)
    날짜별_합계 = {}
    for 날짜, 분류, 값 in 남김:
        날짜별_합계[날짜] = 날짜별_합계.get(날짜, 0) + 값
    기간별_비교표(날짜별_합계, 설정["단위"])
    그래프(합계)


if __name__ == "__main__":
    main()
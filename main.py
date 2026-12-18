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

import config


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

        try:
            if "," in 원값 and not re.fullmatch(r"[+-]?\d{1,3}(?:,\d{3})+", 원값.strip()):
                raise ValueError
            값 = int(원값.replace(",", ""))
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
    합계 = {}
    건수 = {}
    최대 = {}

    for 날짜, 분류, 값 in 남김:
        if 분류 not in 합계:
            합계[분류] = 0
        합계[분류] = 합계[분류] + 값

        if 분류 not in 건수:
            건수[분류] = 0
        건수[분류] = 건수[분류] + 1

        if 분류 not in 최대:
            최대[분류] = 값
        if 값 > 최대[분류]:
            최대[분류] = 값

    결과 = {
        "합계": 합계,
        "건수": 건수,
        "최댓값": 최대,
    }
    return 결과


def 표_찍기(제목, 표, 단위):
    """분류별 숫자 하나를 큰 값부터 줄 세워 찍는다."""
    print()
    print(제목)
    for 분류 in sorted(표, key=lambda k: -표[k]):
        print("  %-12s %10s %s" % (분류, format(표[분류], ","), 단위))


def 기간별_집계(남김):
    """가계부 데이터를 지정 주차와 월별로 합산한다."""
    주이름 = {1: "첫 번째 주", 2: "두 번째 주", 3: "세 번째 주", 4: "네 번째 주", 5: "다섯 번째 주"}
    주별합계 = {}
    주별항목합계 = {}
    월별합계 = {}

    for 날짜, 항목, 금액 in 남김:
        월 = int(날짜[5:7])
        일 = int(날짜[8:10])
        주 = min((일 - 1) // 7 + 1, 5)
        주키 = (월, 주)
        항목키 = (월, 주, 항목)

        주별합계[주키] = 주별합계.get(주키, 0) + 금액
        주별항목합계[항목키] = 주별항목합계.get(항목키, 0) + 금액
        월별합계[월] = 월별합계.get(월, 0) + 금액

    항목별주합계 = {}
    for (_, _, 항목), 합계 in 주별항목합계.items():
        항목별주합계[항목] = 항목별주합계.get(항목, 0) + 합계

    가장큰항목 = max(항목별주합계.items(), key=lambda 항목: 항목[1]) if 항목별주합계 else None
    return 주이름, 주별합계, 가장큰항목, 월별합계

def 기간별_표_찍기(남김):
    """가계부 주별 합계, 최고 주별 항목, 월별 합계를 출력한다."""
    주이름, 주별합계, 가장큰항목, 월별합계 = 기간별_집계(남김)

    print()
    print("[주별 총 합계]")
    for (월, 주), 합계 in sorted(주별합계.items()):
        print("  %d월 %-12s %10s원" % (월, 주이름[주], format(합계, ",")))

    print()
    print("[주별 합계가 가장 큰 항목]")
    if 가장큰항목 is not None:
        항목, 합계 = 가장큰항목
        print("  %-12s %10s원" % (항목, format(합계, ",")))

    print()
    print("[월별 총 합계]")
    for 월, 합계 in sorted(월별합계.items()):
        print("  %d월 %15s원" % (월, format(합계, ",")))


def 분석하고_출력하기(남김, 설정):
    """분류별 합계 · 건수 · 최댓값과 전체 평균을 화면에 찍는다."""
    단위 = 설정["단위"]
    결과 = 묶기(남김)
    합계 = 결과["합계"]
    건수 = 결과["건수"]
    최대 = 결과["최댓값"]

    표_찍기("[분류별 합계]", 합계, 단위)
    표_찍기("[분류별 건수]", 건수, "건")
    표_찍기("[분류별 최댓값]", 최대, 단위)

    if 설정["이름"] == "가계부":
        기간별_표_찍기(남김)

    print()
    if len(남김) > 0:
        전체합 = 0
        for 날짜, 분류, 값 in 남김:
            전체합 = 전체합 + 값
        print("전체 평균: %.1f %s" % (전체합 / len(남김), 단위))
    else:
        print("전체 평균: 분석할 행이 없습니다")

    if 설정["이름"] == "가계부":
        창(남김, 설정)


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

    분석하고_출력하기(남김, 설정)


import tkinter as tk
def 창(남김, 설정):
    주이름, 주별합계, 가장큰항목, 월별합계 = 기간별_집계(남김)
    줄들 = ["[주별 총 합계]"]
    for (월, 주), 합계 in sorted(주별합계.items()):
        줄들.append("  %d월 %-12s %10s원" % (월, 주이름[주], format(합계, ",")))

    줄들.extend(["", "[주별 합계가 가장 큰 항목]"])
    if 가장큰항목 is not None:
        항목, 합계 = 가장큰항목
        줄들.append("  %-12s %10s원" % (항목, format(합계, ",")))

    줄들.extend(["", "[월별 총 합계]"])
    for 월, 합계 in sorted(월별합계.items()):
        줄들.append("  %d월 %15s원" % (월, format(합계, ",")))

    if 남김:
        평균 = sum(금액 for _, _, 금액 in 남김) / len(남김)
        줄들.extend(["", "전체 평균: %.1f %s" % (평균, 설정["단위"])])
    else:
        줄들.extend(["", "전체 평균: 분석할 행이 없습니다"])

    root = tk.Tk()
    root.title("가계부 주별·월별 분석 결과")
    text = tk.Text(root, width=48, height=24, font=("맑은 고딕", 12))
    scrollbar = tk.Scrollbar(root, command=text.yview)
    text.configure(yscrollcommand=scrollbar.set)
    scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    text.insert(tk.END, "\n".join(줄들))
    text.configure(state=tk.DISABLED)
    root.mainloop()

if __name__ == "__main__":
    main()

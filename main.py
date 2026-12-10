# -*- coding: utf-8 -*-
"""기록 CSV 를 읽어 분류별로 묶어 보는 프로그램.

실행
    py main.py            config.py 의 사용할_도메인(가계부)으로 실행
    py main.py 가계부      도메인 이름을 직접 골라 실행
"""
import csv
import datetime
import sys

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
    결과 = {}
    for 날짜, 분류, 값 in 남김:
        if 분류 not in 결과:
            결과[분류] = [0, 0, 값]  # [합계, 건수, 최댓값]
        결과[분류][0] = 결과[분류][0] + 값
        결과[분류][1] = 결과[분류][1] + 1
        if 값 > 결과[분류][2]:
            결과[분류][2] = 값
    return 결과


def 표_찍기(제목, 표, 단위):
    """분류별 숫자 하나를 큰 값부터 줄 세워 찍는다."""
    print()
    print("[%s]" % 제목)
    for 분류 in sorted(표, key=lambda k: -표[k]):
        print("  %-12s %10s %s" % (분류, format(표[분류], ","), 단위))


def 분석하고_출력하기(남김, 설정):
    """분류별 합계 · 건수 · 최댓값과 전체 평균을 화면에 찍는다."""
    단위 = 설정["단위"]
    묶음 = 묶기(남김)

    표_찍기("분류별 합계", {k: v[0] for k, v in 묶음.items()}, 단위)
    표_찍기("분류별 건수", {k: v[1] for k, v in 묶음.items()}, "건")
    표_찍기("분류별 최댓값", {k: v[2] for k, v in 묶음.items()}, 단위)

    print()
    if len(남김) > 0:
        전체합 = 0
        for 날짜, 분류, 값 in 남김:
            전체합 = 전체합 + 값
        print("전체 평균: %.1f %s" % (전체합 / len(남김), 단위))
    else:
        print("전체 평균: 분석할 행이 없습니다")


def 월별로_묶기(남김):
    """월(YYYY-MM)마다 분류별 합계를 구한다."""
    월별 = {}
    for 날짜, 분류, 값 in 남김:
        월 = 날짜[:7]
        if 월 not in 월별:
            월별[월] = {}
        if 분류 not in 월별[월]:
            월별[월][분류] = 0
        월별[월][분류] = 월별[월][분류] + 값
    return 월별


def 월별_출력하기(남김, 설정):
    """분류를 줄로, 월을 칸으로 놓은 월별 합계 비교표를 찍는다."""
    월별 = 월별로_묶기(남김)
    월들 = sorted(월별)
    분류들 = sorted(묶기(남김))

    print()
    print("[월별 합계 (%s)]" % 설정["단위"])
    머리줄 = "  %-10s" % "분류"
    for 월 in 월들:
        머리줄 = 머리줄 + "%12s" % 월
    print(머리줄)
    for 분류 in 분류들:
        줄 = "  %-10s" % 분류
        for 월 in 월들:
            줄 = 줄 + "%12s" % format(월별[월].get(분류, 0), ",")
        print(줄)
    합계줄 = "  %-10s" % "월 합계"
    for 월 in 월들:
        합계줄 = 합계줄 + "%12s" % format(sum(월별[월].values()), ",")
    print(합계줄)


def 날짜_범위(남김):
    """남은 행에서 가장 이른 날짜와 가장 늦은 날짜를 돌려준다."""
    날짜들 = []
    for 날짜, 분류, 값 in 남김:
        날짜들.append(날짜)
    날짜들.sort()
    return 날짜들[0], 날짜들[-1]


def 월별_기록_일수(남김):
    """첫 날짜부터 마지막 날짜까지, 월마다 며칠이 들어 있는지 센다."""
    처음, 끝 = 날짜_범위(남김)
    하루 = datetime.date.fromisoformat(처음)
    마지막 = datetime.date.fromisoformat(끝)
    일수 = {}
    while 하루 <= 마지막:
        월 = 하루.isoformat()[:7]
        if 월 not in 일수:
            일수[월] = 0
        일수[월] = 일수[월] + 1
        하루 = 하루 + datetime.timedelta(days=1)
    return 일수


def 월_이름(월, 일수):
    """"2026-03" 을 "3월 (30일)" 처럼 바꾼다."""
    return "%d월 (%d일)" % (int(월[5:7]), 일수[월])


def 막대그래프_저장(plt, 남김, 설정, 경로):
    """분류별 합계를 월별로 쌓은 막대그래프로 저장한다."""
    묶음 = 묶기(남김)
    월별 = 월별로_묶기(남김)
    일수 = 월별_기록_일수(남김)
    처음, 끝 = 날짜_범위(남김)
    분류들 = sorted(묶음, key=lambda k: -묶음[k][0])
    합계들 = []
    for 분류 in 분류들:
        합계들.append(묶음[분류][0])

    fig, ax = plt.subplots(figsize=(8, 5))
    아래 = [0] * len(분류들)
    for 월 in sorted(월별):
        값들 = []
        for 분류 in 분류들:
            값들.append(월별[월].get(분류, 0))
        ax.bar(분류들, 값들, bottom=아래, label=월_이름(월, 일수), zorder=3)
        for i in range(len(아래)):
            아래[i] = 아래[i] + 값들[i]
    for i in range(len(분류들)):
        ax.text(i, 합계들[i] + max(합계들) * 0.015,
                format(합계들[i], ",") + 설정["단위"], ha="center", va="bottom", fontsize=9)

    ax.grid(axis="y", linestyle=":", zorder=0)
    ax.yaxis.set_major_formatter("{x:,.0f}")
    ax.set_ylim(0, max(합계들) * 1.12)
    ax.set_xlabel(설정["분류열"])
    ax.set_ylabel("%s (%s)" % (설정["수치열"], 설정["단위"]))
    ax.legend(title="월 (기록 일수)")
    ax.set_title("%s %s별 합계 — 월별로 쌓은 막대\n%s ~ %s · 총 %s%s" % (
        설정["이름"], 설정["분류열"], 처음, 끝, format(sum(합계들), ","), 설정["단위"]))
    fig.savefig(경로, dpi=150, bbox_inches="tight")
    plt.close(fig)


def 추이그래프_저장(plt, 남김, 설정, 경로):
    """분류별 하루 평균을 월마다 이은 꺾은선 그래프로 저장한다.
    월마다 기록 일수가 달라서 합계 대신 하루 평균으로 비교한다."""
    묶음 = 묶기(남김)
    월별 = 월별로_묶기(남김)
    일수 = 월별_기록_일수(남김)
    월들 = sorted(월별)
    분류들 = sorted(묶음, key=lambda k: -묶음[k][0])
    칸이름들 = []
    for 월 in 월들:
        칸이름들.append(월_이름(월, 일수))

    fig, ax = plt.subplots(figsize=(8, 5))
    for 분류 in 분류들:
        하루평균들 = []
        for 월 in 월들:
            하루평균들.append(월별[월].get(분류, 0) / 일수[월])
        ax.plot(칸이름들, 하루평균들, marker="o", linewidth=2, label=분류, zorder=3)

    전체 = []
    for 월 in 월들:
        하루평균 = sum(월별[월].values()) / 일수[월]
        전체.append("%d월 %s%s" % (int(월[5:7]), format(round(하루평균), ","), 설정["단위"]))

    ax.grid(linestyle=":", zorder=0)
    ax.yaxis.set_major_formatter("{x:,.0f}")
    ax.set_xlabel("월 (기록 일수)")
    ax.set_ylabel("하루 평균 %s (%s)" % (설정["수치열"], 설정["단위"]))
    ax.legend(title=설정["분류열"])
    ax.set_title("%s별 하루 평균 추이\n전체 하루 평균: %s" % (설정["분류열"], " → ".join(전체)), fontsize=11)
    fig.savefig(경로, dpi=150, bbox_inches="tight")
    plt.close(fig)


def 그래프_저장(남김, 설정):
    """막대그래프와 추이 그래프 두 장을 png 로 저장한다."""
    if len(남김) == 0:
        return
    try:
        import matplotlib
    except ImportError:
        print()
        print("matplotlib 이 없어 그래프를 건너뜁니다 (설치: py -m pip install matplotlib)")
        return
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    if sys.platform == "darwin":
        plt.rcParams["font.family"] = "AppleGothic"    # 맥
    else:
        plt.rcParams["font.family"] = "Malgun Gothic"  # 윈도우
    plt.rcParams["axes.unicode_minus"] = False

    막대그래프_저장(plt, 남김, 설정, "항목별_합계.png")
    추이그래프_저장(plt, 남김, 설정, "월별_하루평균_추이.png")
    print()
    print("그래프 저장: 항목별_합계.png · 월별_하루평균_추이.png")


def main():
    if len(sys.argv) >= 2:
        이름 = sys.argv[1]
    else:
        이름 = config.사용할_도메인
    설정 = config.DOMAINS[이름]
    print("=== %s 분석 ===" % 설정["이름"])

    행들 = 읽기(설정["파일"])
    print("읽은 행 수: %d" % len(행들))

    남김, 버림 = 정제(행들, 설정)
    print("분석할 행 수: %d" % len(남김))
    print("버린 행 수: %d  (%s)" % (
        sum(버림.values()),
        " · ".join("%s %d" % (k, v) for k, v in 버림.items())))

    분석하고_출력하기(남김, 설정)
    월별_출력하기(남김, 설정)
    그래프_저장(남김, 설정)


if __name__ == "__main__":
    main()

# -*- coding: utf-8 -*-
"""기록 CSV 를 읽어 분류별로 묶어 보는 프로그램.

실행
    python main.py
    python main.py 배달주문
"""
import csv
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

    본_주문 = set()

    if 설정["이름"] == "배달주문":
        버림["중복"] = 0

    for 행 in 행들:
        분류 = 행[설정["분류열"]]
        원값 = 행[설정["수치열"]]

        if 원값 is None or 원값.strip() == "":
            버림["수치가 비어 있음"] += 1
            continue

        try:
            값 = int(원값)
        except ValueError:
            버림["숫자가 아님"] += 1
            continue

        if 값 < 0 or 값 > 설정["최댓값"]:
            버림["범위 밖"] += 1
            continue

        주문 = (행[설정["날짜열"]], 분류, 값)

        if 설정["이름"] == "배달주문":
            if 주문 in 본_주문:
                버림["중복"] += 1
                continue
            본_주문.add(주문)

        남김.append(주문)

    return 남김, 버림


def 묶기(남김):
    """주문을 한 번 훑으며 분류별로 [합계, 건수, 최댓값]을 구한다."""
    결과 = {}
    for 날짜, 분류, 값 in 남김:
        if 분류 not in 결과:
            결과[분류] = [0, 0, 값]
        결과[분류][0] += 값
        결과[분류][1] += 1
        if 값 > 결과[분류][2]:
            결과[분류][2] = 값
    return 결과


def 표_찍기(제목, 표, 단위=""):
    """분류별 값을 큰 순서대로 출력한다."""
    print()
    print("[%s]" % 제목)
    for 분류 in sorted(표, key=lambda k: -표[k]):
        print("  %-12s %10s %s" % (분류, format(표[분류], ","), 단위))


def 분석하고_출력하기(남김, 설정):
    """통계를 출력하고 그래프에 사용할 분류별 합계를 돌려준다."""
    단위 = 설정["단위"]
    묶음 = 묶기(남김)
    합계 = {분류: 통계[0] for 분류, 통계 in 묶음.items()}
    표_찍기("분류별 합계", 합계, 단위)
    표_찍기("분류별 건수", {분류: 통계[1] for 분류, 통계 in 묶음.items()}, "건")
    표_찍기("분류별 최댓값", {분류: 통계[2] for 분류, 통계 in 묶음.items()}, 단위)

    print()
    if len(남김) > 0:
        전체합 = 0
        for 날짜, 분류, 값 in 남김:
            전체합 = 전체합 + 값
        print("전체 평균: %.1f %s" % (전체합 / len(남김), 단위))
    else:
        print("전체 평균: 분석할 행이 없습니다")

    return 합계


def 그래프_저장(합계, 건수, 설정, 경로="결과.png"):
    """분류별 합계를 큰 순서대로 그려 PNG 파일로 저장한다."""
    try:
        import matplotlib
    except ModuleNotFoundError:
        sys.exit("Matplotlib 설치 후 다시 실행해 주세요. (python -m pip install matplotlib)")

    matplotlib.use("Agg")  # 창을 띄우지 않고 파일에 그린다.
    import matplotlib.pyplot as plt

    # 윈도우에서는 맑은 고딕을 우선 사용한다.
    plt.rcParams["font.sans-serif"] = [
        "Malgun Gothic", "AppleGothic", "NanumGothic", "Noto Sans KR",
        "Noto Sans CJK KR", "Noto Sans CJK JP", "DejaVu Sans"
    ]
    단위 = 설정["단위"]
    분류들 = sorted(합계, key=lambda k: -합계[k])
    값들 = [합계[분류] for 분류 in 분류들]
    최댓값 = max(값들)
    색상 = ["#087F77" if 값 == 최댓값 else "#466993" for 값 in 값들]

    제목 = 설정["분류열"] + "별 " + 설정["수치열"] + " 합계"
    if 설정["이름"] == "배달주문":
        제목 = "음식 종류별 주문 금액"
    요약 = f"총 {건수:,}건  ·  {sum(값들):,}{단위}"

    그림, 축 = plt.subplots(figsize=(10, 5.625))
    그림.subplots_adjust(left=0.11, right=0.96, bottom=0.12, top=0.80)
    그림.text(0.055, 0.88, 제목, fontsize=20, weight="bold", color="#182D45")
    그림.text(0.96, 0.88, 요약, ha="right", fontsize=13, color="#35536E")

    막대 = 축.bar(분류들, 값들, width=0.58, color=색상)
    표시값 = [f"{값:,}{단위}" for 값 in 값들]
    축.bar_label(막대, labels=표시값, padding=6, fontsize=12, weight="bold", color="#182D45")
    축.set_ylim(0, max(1, 최댓값 * 1.2))
    축.locator_params(axis="y", nbins=5, integer=True)
    축.yaxis.set_major_formatter("{x:,.0f}")
    축.set_axisbelow(True)
    축.grid(axis="y", color="#DEE6EE")
    축.spines[:].set_visible(False)
    축.tick_params(axis="x", length=0, pad=10, labelsize=13, colors="#182D45")
    축.tick_params(axis="y", length=0, pad=6, colors="#536980")

    그림.savefig(경로, dpi=160)
    plt.close(그림)
    print(f"그래프 저장 완료: {경로}")


def main():
    if len(sys.argv) > 2:
        sys.exit("사용법: python main.py [도메인]")
    if len(sys.argv) == 2:
        이름 = sys.argv[1]
    else:
        이름 = config.사용할_도메인

    if 이름 not in config.DOMAINS:
        sys.exit(f"등록되지 않은 도메인입니다: {이름}")
    설정 = config.DOMAINS[이름]
    print("=== %s 분석 ===" % 설정["이름"])

    행들 = 읽기(설정["파일"])
    print("읽은 행 수: %d" % len(행들))

    남김, 버림 = 정제(행들, 설정)
    print("분석할 행 수: %d" % len(남김))
    print("버린 행 수: %d  (%s)" % (
        sum(버림.values()),
        " · ".join("%s %d" % (k, v) for k, v in 버림.items())))

    합계 = 분석하고_출력하기(남김, 설정)
    if 합계:
        그래프_저장(합계, len(남김), 설정)
    else:
        print("데이터가 없어 그래프를 새로 저장하지 않았습니다.")


if __name__ == "__main__":
    main()


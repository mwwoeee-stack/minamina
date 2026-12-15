
import streamlit as st
import requests
import math
import pandas as pd
from datetime import date, timedelta

st.set_page_config(
    page_title="환율 조회 및 여행 경비 환산",
    page_icon="💱",
    layout="wide"
)

from design import apply_design
apply_design()

st.title("💱 환율 조회 및 여행 경비 환산")
st.caption(
    "최신 기준환율을 활용하여 여행 경비를 계산하고 "
    "기간별 환율 변동과 통계적 특성을 분석합니다."
)

# 국가별 통화 정보
CURRENCIES = {
    "대한민국": ("KRW", "원"),
    "일본": ("JPY", "엔"),
    "중국": ("CNY", "위안"),
    "미국": ("USD", "달러"),
    "프랑스": ("EUR", "유로"),
    "호주": ("AUD", "호주 달러")
}


# 최신 기준환율 조회
@st.cache_data(ttl=3600)
def get_exchange_rate(currency):

    url = (
        "https://api.frankfurter.dev/v2/rate/"
        f"{currency}/KRW"
    )

    response = requests.get(url, timeout=15)
    response.raise_for_status()

    data = response.json()
    rate = float(data["rate"])

    if not math.isfinite(rate) or rate <= 0:
        raise ValueError("유효하지 않은 환율")

    return rate, data["date"]


# 기간별 과거 환율 데이터 조회
@st.cache_data(ttl=3600)
def get_historical_rates(currency, start_date, end_date):

    url = "https://api.frankfurter.dev/v2/rates"

    params = {
        "base": currency,
        "quotes": "KRW",
        "from": start_date.isoformat(),
        "to": end_date.isoformat()
    }

    response = requests.get(
        url,
        params=params,
        timeout=20
    )

    response.raise_for_status()
    data = response.json()

    if not isinstance(data, list):
        raise ValueError("올바르지 않은 환율 데이터")

    history = {}

    for item in data:

        rate_date = date.fromisoformat(item["date"])
        historical_rate = float(item["rate"])

        if (
            start_date <= rate_date <= end_date
            and math.isfinite(historical_rate)
            and historical_rate > 0
        ):
            history[rate_date.isoformat()] = historical_rate

    if not history:
        raise ValueError("조회 가능한 환율 데이터가 없습니다.")

    rows = [
        {
            "날짜": rate_date,
            "환율 (원)": historical_rate
        }
        for rate_date, historical_rate
        in sorted(history.items())
    ]

    return rows


# 환율 통계 분석 함수
def analyze_exchange_rates(df):

    rates = df["환율 (원)"]

    # 산술평균, 최댓값, 최솟값 계산
    average_rate = rates.mean()
    max_rate = rates.max()
    min_rate = rates.min()

    # 조회된 첫 번째 환율과 마지막 환율
    first_rate = rates.iloc[0]
    last_rate = rates.iloc[-1]

    # 환율 변화량
    change_amount = last_rate - first_rate

    # 최초 환율을 기준으로 변화율 계산
    # 비교할 데이터가 2개 이상일 때만 계산한다.
    if len(rates) >= 2:
        change_percent = (
            (last_rate - first_rate)
            / first_rate
        ) * 100
    else:
        change_percent = None

    # 최고 환율과 최저 환율이 기록된 날짜
    max_date = df.loc[
        rates.idxmax(), "날짜"
    ].strftime("%Y-%m-%d")

    min_date = df.loc[
        rates.idxmin(), "날짜"
    ].strftime("%Y-%m-%d")

    return {
        "average": average_rate,
        "maximum": max_rate,
        "minimum": min_rate,
        "first": first_rate,
        "last": last_rate,
        "change_amount": change_amount,
        "change_percent": change_percent,
        "max_date": max_date,
        "min_date": min_date
    }


# 여행 국가 선택
country = st.selectbox(
    "여행 국가 선택",
    list(CURRENCIES)
)

currency, currency_name = CURRENCIES[country]

# 대한민국은 별도의 환율 조회가 필요하지 않다.
if currency == "KRW":

    rate = 1.0
    rate_date = "동일 통화"

else:

    try:
        rate, rate_date = get_exchange_rate(currency)

    except (
        requests.RequestException,
        ValueError,
        KeyError,
        TypeError
    ):

        st.error("환율 정보를 불러오지 못했습니다.")
        st.info("잠시 후 다시 시도해 주세요.")
        st.stop()


# 최신 기준환율 표시
st.subheader("📊 최신 기준환율")

col1, col2 = st.columns(2)

col1.metric(
    f"1 {currency_name}당 원화",
    f"{rate:,.4f}원"
)

col2.metric("환율 기준 날짜", rate_date)

st.divider()


# 여행 경비 환산기
st.subheader("🧮 여행 경비 환산기")

direction = st.radio(
    "환산 방향 선택",
    ["현지 통화 → 원화", "원화 → 현지 통화"],
    horizontal=True
)

# 환율과 금액 사이의 비례 관계를 활용한다.
# 원화 금액 = 현지 통화 금액 × 환율
# 현지 통화 금액 = 원화 금액 ÷ 환율

if direction == "현지 통화 → 원화":

    amount = st.number_input(
        f"현지 통화 금액 입력 ({currency})",
        min_value=0.0,
        value=100.0,
        step=10.0
    )

    result = amount * rate

    st.success(
        f"{amount:,.2f} {currency} = "
        f"{result:,.0f}원"
    )

else:

    amount = st.number_input(
        "원화 금액 입력 (KRW)",
        min_value=0.0,
        value=100000.0,
        step=10000.0
    )

    result = amount / rate

    st.success(
        f"{amount:,.0f}원 = "
        f"{result:,.2f} {currency}"
    )


with st.expander("📐 환율 계산에 적용된 수학적 원리"):

    st.write(
        "환율이 일정할 때 현지 통화 금액과 "
        "원화 금액은 정비례 관계를 가진다."
    )

    st.latex(r"y = rx")

    st.write(
        "x: 현지 통화 금액 / "
        "r: 환율 / y: 원화 금액"
    )

    st.write(
        "원화 금액을 현지 통화로 환산할 때는 "
        "위 식을 변형하여 계산한다."
    )

    st.latex(r"x = \frac{y}{r}")


st.divider()


# 기간별 과거 환율 조회
st.subheader("📅 기간별 과거 환율 조회")

st.caption(
    "조회 기간을 선택하여 날짜별 기준환율과 "
    "환율 변화 추이를 확인할 수 있습니다."
)

if currency == "KRW":

    st.info(
        "대한민국은 원화와 동일한 통화를 사용하므로 "
        "환율 변동이 없습니다. 다른 국가를 선택해 주세요."
    )

else:

    PERIODS = {
        "최근 7일": 7,
        "최근 30일": 30,
        "최근 90일": 90
    }

    period = st.selectbox(
        "환율 조회 기간 선택",
        list(PERIODS.keys()),
        index=1
    )

    days = PERIODS[period]

    end_date = date.today()
    start_date = end_date - timedelta(days=days - 1)

    st.write(
        f"**조회 기간:** {start_date} ~ {end_date}"
    )

    st.write(
        f"**조회 통화:** {currency} → KRW"
    )

    try:

        with st.spinner("과거 환율 정보를 불러오는 중입니다..."):

            historical_rates = get_historical_rates(
                currency,
                start_date,
                end_date
            )

        st.success(
            f"총 {len(historical_rates)}개의 "
            "날짜별 환율 데이터를 조회했습니다."
        )

        # 데이터프레임 변환 및 날짜순 정렬
        df = pd.DataFrame(historical_rates)

        df["날짜"] = pd.to_datetime(df["날짜"])
        df = df.sort_values("날짜").reset_index(drop=True)

        # 환율 변동 그래프
        st.subheader("📈 기간별 환율 변동 그래프")

        st.caption(
            f"{currency} 1단위당 원화 환율의 변화"
        )

        st.line_chart(
            df,
            x="날짜",
            y="환율 (원)",
            color="#2563EB",
            height=350
        )

        st.info(
            "그래프가 상승하면 현지 통화 1단위를 "
            "구매하는 데 필요한 원화가 증가하고, "
            "하락하면 필요한 원화가 감소합니다."
        )

        st.divider()

        # 환율 통계 분석
        st.subheader("📊 환율 통계 및 변동 분석")

        stats = analyze_exchange_rates(df)

        st.caption(
            f"{period} 동안 조회된 환율 데이터를 "
            "바탕으로 통계적 특성을 분석합니다."
        )

        col1, col2 = st.columns(2)

        col1.metric(
            "평균 환율",
            f"{stats['average']:,.4f}원"
        )

        col2.metric(
            "기간 내 환율 변화율",
            (
                f"{stats['change_percent']:+.2f}%"
                if stats["change_percent"] is not None
                else "계산 불가"
            )
        )

        col3, col4 = st.columns(2)

        with col3:

            st.metric(
                "최고 환율",
                f"{stats['maximum']:,.4f}원"
            )

            st.caption(
                f"기록 날짜: {stats['max_date']}"
            )

        with col4:

            st.metric(
                "최저 환율",
                f"{stats['minimum']:,.4f}원"
            )

            st.caption(
                f"기록 날짜: {stats['min_date']}"
            )

        # 환율 변화량 및 분석 기준
        st.write(
            f"**기간 내 최초 환율:** "
            f"{stats['first']:,.4f}원"
        )

        st.write(
            f"**기간 내 마지막 환율:** "
            f"{stats['last']:,.4f}원"
        )

        st.caption(
            "실제 분석 기준: "
            f"{df['날짜'].iloc[0]:%Y-%m-%d} ~ "
            f"{df['날짜'].iloc[-1]:%Y-%m-%d}"
        )

        if stats["change_percent"] is not None:

            st.write(
                f"**환율 변화량:** "
                f"{stats['change_amount']:+,.4f}원"
            )

        # 환율 변화 방향에 따른 분석 결과
        change = stats["change_percent"]

        if change is None:

            st.info(
                "환율 변화율을 계산하기에는 "
                "조회된 데이터가 부족합니다."
            )

        elif change > 0:

            st.warning(
                f"조회 기간 동안 환율이 {change:.2f}% "
                "상승했습니다. 동일한 현지 통화 금액을 "
                "환전하는 데 필요한 원화가 증가했습니다."
            )

        elif change < 0:

            st.success(
                f"조회 기간 동안 환율이 {abs(change):.2f}% "
                "하락했습니다. 동일한 현지 통화 금액을 "
                "환전하는 데 필요한 원화가 감소했습니다."
            )

        else:

            st.info(
                "조회 기간의 최초 환율과 "
                "마지막 환율이 동일합니다."
            )

        st.caption(
            "과거 환율의 변화는 미래 환율을 "
            "보장하지 않습니다."
        )

        st.divider()

        # 날짜별 환율 데이터 표
        st.subheader("📋 날짜별 환율 데이터")

        st.dataframe(
            df,
            use_container_width=True,
            hide_index=True,
            column_config={
                "날짜": st.column_config.DateColumn(
                    "날짜",
                    format="YYYY-MM-DD"
                ),
                "환율 (원)": st.column_config.NumberColumn(
                    "환율 (원)",
                    format="%.4f"
                )
            }
        )

        st.caption(
            "환율이 발표되지 않은 날짜는 "
            "조회 결과에서 제외될 수 있습니다."
        )

    except (
        requests.RequestException,
        ValueError,
        KeyError,
        TypeError
    ):

        st.warning(
            "과거 환율 정보를 불러오지 못했습니다."
        )

        st.info(
            "잠시 후 다시 시도하거나 "
            "다른 국가 및 조회 기간을 선택해 주세요."
        )


st.divider()

st.caption("환율 데이터 출처: Frankfurter API")

st.warning(
    "제공되는 환율은 참고용 기준환율이며, "
    "실제 환전 수수료 및 은행별 적용 환율과 "
    "차이가 발생할 수 있습니다."
)

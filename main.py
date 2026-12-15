import streamlit as st
import requests
from PIL import Image
from io import BytesIO

st.markdown("#### 📅 3일간 날씨 예보")
    forecast_rows = []
    for i, date in enumerate(daily["time"]):
        rain = daily["precipitation_probability_max"][i]
        forecast_rows.append({
            "날짜 (현지 기준)": date,
            "날씨": weather_text(daily["weather_code"][i]),
            "최고 기온 (°C)": daily["temperature_2m_max"][i],
            "최저 기온 (°C)": daily["temperature_2m_min"][i],
            "최대 강수확률 (%)": rain if rain is not None else "정보 없음"
        })

    st.dataframe(forecast_rows, use_container_width=True, hide_index=True)

    today_rain = daily["precipitation_probability_max"][0]
    if today_rain is not None and today_rain >= 60:
        st.info("☔ 오늘은 강수확률이 높으니 우산과 실내 관광 대안을 준비해 보세요.")
    elif today_rain is not None and today_rain >= 30:
        st.info("🌂 오늘은 비가 올 가능성이 있으니 외출 전 예보를 다시 확인하세요.")
    else:
        st.info("🎒 여행 전 기온과 바람을 확인하고 적절한 복장을 준비하세요.")

    st.caption(
        "날씨는 약 10분간 저장되며 실제 관측과 차이가 있을 수 있습니다. "
        "강수확률은 해당 날짜의 시간별 예보 중 최댓값입니다."
    )

    st.divider()
    st.subheader("🌦️ 날씨 기반 여행 적합도 분석")
    chosen_day = st.selectbox(
        "분석할 날짜 (현지 기준)",
        options=list(range(len(daily["time"]))),
        format_func=lambda i: daily["time"][i],
        key="suitability_day"
    )
    rain = daily["precipitation_probability_max"][chosen_day]
    low = daily["temperature_2m_min"][chosen_day]
    high = daily["temperature_2m_max"][chosen_day]
    # 현재 풍속을 미래 날짜의 풍속으로 잘못 사용하지 않습니다.
    wind = current.get("wind_speed_10m") if chosen_day == 0 else None

    score, reasons = suitability_score(place_name, rain, low, high, wind)
    st.write(f"**관광지 유형:** {place_category(place_name)}")
    st.metric("여행 적합도 (자체 기준)", f"{score} / 100점")
    st.progress(score / 100)
    if score >= 80:
        st.success("👍 날씨 조건이 비교적 양호해 방문을 고려하기 좋아요.")
    elif score >= 60:
        st.info("🌂 방문할 수 있지만 날씨에 맞춘 준비가 필요해요.")
    else:
        st.warning("☔ 날씨의 영향을 받을 수 있어 실내 대안을 고려해 보세요.")

    if reasons:
        st.caption("점수에 반영된 요인: " + ", ".join(reasons))

    if score < 80 and place_category(place_name) != "실내 중심":
        alternatives = [
            name for name in places
            if name != place_name and place_category(name) == "실내 중심"
        ]
        if alternatives:
            st.write("**🏛️ 같은 도시의 실내 관광 대안:** " + ", ".join(alternatives))
        else:
            st.caption("현재 등록된 같은 도시 관광지 중 실내 중심 대안이 없습니다.")

    st.caption(
        "적합도는 강수확률·최고/최저기온·관광지 유형 등을 바탕으로 "
        "직접 정한 규칙으로 계산한 참고 점수입니다. 공식 관광 적합도나 "
        "방문 가능 여부를 의미하지 않습니다. 관광지 운영시간 및 휴관일은 별도 확인이 필요합니다."
    )
    st.divider()
    st.subheader("🎒 날씨 기반 여행 준비물 추천")
    packing_items = recommend_packing(
        rain, low, high, wind, place_category(place_name)
    )
    st.caption(f"추천 기준: {daily['time'][chosen_day]} · {place_category(place_name)}")
    if chosen_day != 0:
        st.caption("미래 날짜는 기온과 강수확률 예보를 반영하며 현재 풍속은 제외합니다.")
    else:
        st.caption("오늘의 기온·강수확률 예보와 현재 풍속을 반영합니다.")
    if packing_items:
        st.markdown("**추천 준비물**")
        # 기존 추천 결과를 3열 카드 형태로 배치한다.
        from html import escape
        for start in range(0, len(packing_items), 3):
            columns = st.columns(3)
            for col, item in zip(columns, packing_items[start:start + 3]):
                with col:
                    st.markdown(
                        '<div style="background:#EFF6FF;border:1px solid #BFDBFE;'
                        'border-radius:12px;padding:14px;margin-bottom:10px;'
                        'color:#1E3A8A;font-weight:600;text-align:center;'
                        'overflow-wrap:anywhere;">' + escape(item) + '</div>',
                        unsafe_allow_html=True
                    )
    else:
        st.info("현재 확인된 기상 조건에 따른 추가 추천 준비물이 없습니다.")
    st.caption("추천은 자체 설정한 참고 기준이며, 외출 전 최신 예보를 확인하세요.")
except (requests.RequestException, ValueError, KeyError, IndexError, TypeError) as error:
    st.warning("현재 날씨 정보를 불러오지 못했습니다. 잠시 후 다시 시도해 주세요.")
    st.caption(f"날씨 조회 오류: {error}")

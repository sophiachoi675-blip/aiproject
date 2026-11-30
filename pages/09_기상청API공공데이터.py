
import streamlit as st
import requests
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

# ==========================================
# 1. 기본 설정
# ==========================================

st.set_page_config(
    page_title="전국 날씨 예보",
    page_icon="🌤️",
    layout="wide"
)

KST = ZoneInfo("Asia/Seoul")
BASE_URL = (
    "https://apis.data.go.kr/1360000/"
    "VilageFcstInfoService_2.0/getVilageFcst"
)

# ==========================================
# 2. 전국 주요 도시 및 기상청 격자 좌표
# ==========================================

CITY_DATA = {
    "서울": (60, 127),
    "부산": (98, 76),
    "대구": (89, 90),
    "인천": (55, 124),
    "광주": (58, 74),
    "대전": (67, 100),
    "울산": (102, 84),
    "세종": (66, 103),
    "수원": (60, 121),
    "춘천": (73, 134),
    "청주": (69, 106),
    "천안": (63, 110),
    "전주": (63, 89),
    "목포": (50, 67),
    "안동": (91, 106),
    "창원": (90, 77),
    "제주": (52, 38)
}

# ==========================================
# 3. 화면 디자인
# ==========================================

st.markdown("""
<style>
    .main {
        background-color: #F5F8FC;
    }

    .weather-title {
        font-size: 32px;
        font-weight: 800;
        color: #183153;
        margin-bottom: 5px;
    }

    .weather-subtitle {
        color: #64748B;
        font-size: 15px;
        margin-bottom: 25px;
    }

    .section-title {
        font-size: 23px;
        font-weight: 750;
        color: #183153;
        margin-top: 25px;
        margin-bottom: 15px;
    }

    .weather-card {
        background-color: white;
        border-radius: 15px;
        padding: 18px;
        border: 1px solid #E5EAF2;
        min-height: 155px;
    }

    .weather-time {
        color: #64748B;
        font-size: 15px;
        font-weight: 700;
    }

    .weather-icon {
        font-size: 32px;
        margin: 8px 0;
    }

    .weather-temp {
        font-size: 25px;
        font-weight: 800;
        color: #183153;
    }

    .weather-info {
        color: #64748B;
        font-size: 14px;
        margin-top: 8px;
    }

    div[data-testid="stMetric"] {
        background-color: white;
        padding: 18px;
        border-radius: 15px;
        border: 1px solid #E5EAF2;
    }
</style>
""", unsafe_allow_html=True)

# ==========================================
# 4. API 발표 시간 계산
# ==========================================

def get_base_candidates():
    now = datetime.now(KST)

    # 기상청 단기예보 발표 시간
    base_hours = [2, 5, 8, 11, 14, 17, 20, 23]

    # 발표 후 자료 처리 시간을 고려해 10분 여유
    cutoff = now - timedelta(minutes=10)

    candidates = []

    for day_offset in range(2):
        target_date = now.date() - timedelta(days=day_offset)

        for hour in base_hours:
            candidate = datetime(
                target_date.year,
                target_date.month,
                target_date.day,
                hour,
                0,
                tzinfo=KST
            )

            if candidate <= cutoff:
                candidates.append(candidate)

    candidates.sort(reverse=True)

    return candidates

# ==========================================
# 5. 기상청 단기예보 API 요청
# ==========================================

@st.cache_data(ttl=1800, show_spinner=False)
def fetch_forecast(api_key, nx, ny, candidates):

    last_error = "조회 가능한 예보 자료가 없습니다."

    for base in candidates:

        params = {
            "serviceKey": api_key,
            "pageNo": 1,
            "numOfRows": 1000,
            "dataType": "JSON",
            "base_date": base.strftime("%Y%m%d"),
            "base_time": base.strftime("%H00"),
            "nx": nx,
            "ny": ny
        }

        try:
            response = requests.get(
                BASE_URL,
                params=params,
                timeout=20
            )

            response.raise_for_status()
            result = response.json()

            header = result.get("response", {}).get(
                "header", {}
            )

            result_code = str(header.get("resultCode", ""))

            if result_code not in ["00", "0"]:
                last_error = header.get(
                    "resultMsg", "API 응답 오류"
                )
                continue

            body = result.get("response", {}).get(
                "body", {}
            )

            items = body.get("items", {}).get("item", [])

            if items:
                return items, base

        except requests.exceptions.RequestException as e:
            last_error = str(e)

        except (ValueError, KeyError, TypeError) as e:
            last_error = str(e)

    raise RuntimeError(
        "기상청 예보 자료를 가져오지 못했습니다. "
        + last_error
    )

# ==========================================
# 6. 예보 데이터 정리
# ==========================================

def organize_data(items):

    weather_data = {}

    for item in items:

        date = item["fcstDate"]
        time = item["fcstTime"]
        category = item["category"]
        value = item["fcstValue"]

        key = (date, time)

        if key not in weather_data:
            weather_data[key] = {}

        weather_data[key][category] = value

    return weather_data

# ==========================================
# 7. 날씨 상태 변환
# ==========================================

def get_weather_status(data):

    pty = str(data.get("PTY", "0"))
    sky = str(data.get("SKY", ""))

    # 강수 형태 우선 적용
    pty_dict = {
        "1": ("🌧️", "비"),
        "2": ("🌨️", "비/눈"),
        "3": ("❄️", "눈"),
        "4": ("🌦️", "소나기"),
        "5": ("🌦️", "빗방울"),
        "6": ("🌨️", "빗방울/눈날림"),
        "7": ("❄️", "눈날림")
    }

    if pty in pty_dict:
        return pty_dict[pty]

    sky_dict = {
        "1": ("☀️", "맑음"),
        "3": ("⛅", "구름 많음"),
        "4": ("☁️", "흐림")
    }

    return sky_dict.get(sky, ("🌤️", "정보 없음"))

# ==========================================
# 8. 기온 및 날짜별 예보 계산
# ==========================================

def get_daily_temperature(weather_data, date):

    date_str = date.strftime("%Y%m%d")

    min_values = []
    max_values = []
    hourly_values = []

    for (forecast_date, forecast_time), data in weather_data.items():

        if forecast_date != date_str:
            continue

        if "TMN" in data:
            min_values.append(float(data["TMN"]))

        if "TMX" in data:
            max_values.append(float(data["TMX"]))

        if "TMP" in data:
            hourly_values.append(float(data["TMP"]))

    # TMN, TMX가 없으면 해당 날짜의 TMP 자료 사용
    if min_values:
        min_temp = min(min_values)
    elif hourly_values:
        min_temp = min(hourly_values)
    else:
        min_temp = None

    if max_values:
        max_temp = max(max_values)
    elif hourly_values:
        max_temp = max(hourly_values)
    else:
        max_temp = None

    return min_temp, max_temp


def get_time_forecast(weather_data, date, target_hour):

    date_str = date.strftime("%Y%m%d")
    target_time = f"{target_hour:02d}00"

    # 요청한 시간의 자료를 우선 사용
    key = (date_str, target_time)

    if key in weather_data:
        return weather_data[key], target_time

    # 정확한 자료가 없으면 1시간 이내의 가장 가까운 자료 사용
    available = []

    for (forecast_date, forecast_time), data in weather_data.items():

        if forecast_date != date_str:
            continue

        if not any(k in data for k in ["TMP", "SKY", "PTY", "POP"]):
            continue

        hour = int(forecast_time[:2])
        minute = int(forecast_time[2:])

        difference = abs(
            (hour * 60 + minute) - target_hour * 60
        )

        if difference <= 60:
            available.append(
                (difference, data, forecast_time)
            )

    if available:
        available.sort(key=lambda x: x[0])
        return available[0][1], available[0][2]

    return None, None

# ==========================================
# 9. API 키 확인
# ==========================================

try:
    API_KEY = st.secrets["kma_api_key"]

except KeyError:
    st.error(
        "API 키를 찾을 수 없습니다. "
        "Streamlit Settings → Secrets에 "
        "kma_api_key가 저장되어 있는지 확인해 주세요."
    )
    st.stop()

# ==========================================
# 10. 메인 화면
# ==========================================

st.markdown(
    '<div class="weather-title">🌤️ 전국 날씨 예보</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="weather-subtitle">'
    '기상청 공공데이터를 활용한 실시간 예보 대시보드'
    '</div>',
    unsafe_allow_html=True
)

# 지역 선택
city_list = list(CITY_DATA.keys())

selected_city = st.selectbox(
    "📍 지역을 선택하세요",
    city_list,
    index=0
)

nx, ny = CITY_DATA[selected_city]

# 새로고침 버튼
if st.button("🔄 날씨 정보 새로고침"):
    st.cache_data.clear()
    st.rerun()

# ==========================================
# 11. 날씨 정보 가져오기
# ==========================================

now = datetime.now(KST)
today = now.date()

try:

    with st.spinner("기상청 날씨 정보를 불러오는 중입니다..."):

        candidates = get_base_candidates()

        items, used_base = fetch_forecast(
            API_KEY,
            nx,
            ny,
            tuple(candidates)
        )

        weather_data = organize_data(items)

except Exception as e:

    st.error(
        f"날씨 정보를 불러오지 못했습니다.\n\n오류 내용: {e}"
    )

    st.info(
        "API 활용 승인 여부, API 키, 인터넷 연결 및 "
        "기상청 예보 발표 여부를 확인해 주세요."
    )

    st.stop()

# ==========================================
# 12. 오늘 날씨 대시보드
# ==========================================

st.markdown(
    f'<div class="section-title">📍 {selected_city} 오늘의 날씨</div>',
    unsafe_allow_html=True
)

min_temp, max_temp = get_daily_temperature(
    weather_data,
    today
)

# 현재 시간과 가장 가까운 오늘 예보 선택
today_records = []

for (date_str, time_str), data in weather_data.items():

    if date_str != today.strftime("%Y%m%d"):
        continue

    hour = int(time_str[:2])
    minute = int(time_str[2:])

    forecast_datetime = datetime(
        today.year,
        today.month,
        today.day,
        hour,
        minute,
        tzinfo=KST
    )

    if any(k in data for k in ["SKY", "PTY", "POP"]):
        today_records.append(
            (abs((forecast_datetime - now).total_seconds()), data)
        )

today_records.sort(key=lambda x: x[0])

if today_records:
    today_weather = today_records[0][1]
else:
    today_weather = {}

icon, status = get_weather_status(today_weather)

pop = today_weather.get("POP", "자료 없음")

# 오늘의 날씨 4개 지표
col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric(
        "🌡️ 최저기온",
        f"{min_temp:.1f}℃" if min_temp is not None else "자료 없음"
    )

with col2:
    st.metric(
        "🔥 최고기온",
        f"{max_temp:.1f}℃" if max_temp is not None else "자료 없음"
    )

with col3:
    st.metric(
        "☁️ 하늘 상태",
        f"{icon} {status}"
    )

with col4:
    st.metric(
        "🌧️ 강수확률",
        f"{pop}%" if pop != "자료 없음" else "자료 없음"
    )

st.caption(
    "※ 하늘 상태와 강수확률은 현재 시각과 가장 가까운 예보 기준입니다. "
    "최저·최고기온은 기상청 일별 예보 자료를 우선 사용합니다."
)

# ==========================================
# 13. 4일간 시간대별 예보
# ==========================================

st.markdown(
    '<div class="section-title">📅 날짜별 상세 일기예보</div>',
    unsafe_allow_html=True
)

st.caption(
    "오늘부터 글피까지 총 4일의 예보를 확인할 수 있습니다."
)

time_slots = [
    (6, "🌅 아침"),
    (12, "☀️ 정오"),
    (18, "🌙 저녁")
]

for day_offset in range(4):

    forecast_date = today + timedelta(days=day_offset)

    date_label = forecast_date.strftime("%Y년 %m월 %d일")

    if day_offset == 0:
        day_name = "오늘"
    elif day_offset == 1:
        day_name = "내일"
    elif day_offset == 2:
        day_name = "모레"
    else:
        day_name = "글피"

    st.markdown(
        f'<div class="section-title">'
        f'{day_name} · {date_label}</div>',
        unsafe_allow_html=True
    )

    day_min, day_max = get_daily_temperature(
        weather_data,
        forecast_date
    )

    if day_min is not None and day_max is not None:
        st.caption(
            f"일 최저 {day_min:.1f}℃  |  "
            f"일 최고 {day_max:.1f}℃"
        )
    else:
        st.caption("일 최저·최고기온 자료 없음")

    columns = st.columns(3)

    for col, (hour, label) in zip(columns, time_slots):

        with col:

            data, actual_time = get_time_forecast(
                weather_data,
                forecast_date,
                hour
            )

            with st.container(border=True):

                st.markdown(f"**{label} · {hour:02d}시**")

                if data is None:

                    st.markdown("### 📭")
                    st.write("예보 자료 없음")

                else:

                    icon, status = get_weather_status(data)

                    temp = data.get("TMP", "자료 없음")
                    rain = data.get("POP", "자료 없음")

                    st.markdown(
                        f'<div style="font-size:35px;">{icon}</div>',
                        unsafe_allow_html=True
                    )

                    if temp != "자료 없음":
                        st.markdown(
                            f'<div style="font-size:26px;'
                            f'font-weight:800;">{temp}℃</div>',
                            unsafe_allow_html=True
                        )
                    else:
                        st.write("기온 자료 없음")

                    st.write(f"**{status}**")

                    if rain != "자료 없음":
                        st.write(f"🌧️ 강수확률: {rain}%")
                    else:
                        st.write("🌧️ 강수확률: 자료 없음")

                    if actual_time != f"{hour:02d}00":
                        st.caption(
                            f"실제 자료 시각: {actual_time[:2]}시"
                        )

    st.divider()

# ==========================================
# 14. 데이터 출처
# ==========================================

st.markdown("---")

st.caption(
    "📡 데이터 출처: 기상청 공공데이터포털 "
    "| 단기예보 조회서비스"
)

st.caption(
    f"선택 지역: {selected_city} "
    f"| 격자 좌표: NX {nx}, NY {ny}"
)

st.caption(
    f"사용한 예보 발표 시각: "
    f"{used_base.strftime('%Y-%m-%d %H:%M')} (한국 시간)"
)

st.caption(
    "※ 기상청 발표 자료에 따라 일부 시간대의 예보가 "
    "표시되지 않을 수 있습니다."
)

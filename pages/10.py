
import streamlit as st
from google import genai

# -----------------------------
# 페이지 설정
# -----------------------------
st.set_page_config(
    page_title="AI 소감문 작성소",
    page_icon="✍️",
    layout="centered"
)

# -----------------------------
# 디자인
# -----------------------------
st.title("✍️ AI 소감문 작성소")
st.write("교육을 듣고 느낀 점을 입력하면 AI가 자연스러운 소감문을 작성해 줍니다.")
st.divider()

# -----------------------------
# 단어 30개
# -----------------------------
word_categories = {
    "1. 배움과 깨달음": {
        "통찰": "사물이나 현상을 꿰뚫어 보는 깊이 있는 이해",
        "성찰": "자신의 행동이나 마음을 깊이 되돌아봄",
        "자각": "스스로 깨달아 앎",
        "전환점": "어떤 상황이나 생각이 크게 바뀌는 계기",
        "영감": "창조적인 생각이나 행동을 불러일으키는 자극",
        "패러다임": "한 시대의 사람들의 견해나 사고를 규정하는 테두리"
    },
    "2. 성장과 변화": {
        "도약": "더 높은 단계로 발전함",
        "함양": "능력이나 품성 등을 기르고 닦음",
        "내면화": "외부의 가치나 지식을 자기 것으로 깊이 받아들임",
        "역량": "어떤 일을 해낼 수 있는 힘",
        "자양분": "성장이나 발전에 도움이 되는 밑거름",
        "확장": "생각이나 경험의 범위가 넓어짐"
    },
    "3. 과정과 태도": {
        "몰입": "어떤 일에 깊이 파고들어 빠짐",
        "고군분투": "남의 도움 없이 힘든 일을 악착같이 해냄",
        "시행착오": "실패와 시도를 거치며 정답을 찾아가는 과정",
        "끈기": "쉽게 단념하지 않고 꾸준히 견디어 나가는 기운",
        "협력": "힘을 합하여 서로 도움",
        "치열하다": "기세나 분위기 등이 매우 맹렬하고 진지하다"
    },
    "4. 감정과 감동": {
        "경이롭다": "놀랍고 신비롭다",
        "벅차오르다": "감격이나 기쁨 등이 마음에 가득 차오르다",
        "여운": "일이 끝난 뒤에도 마음속에 남아 있는 느낌이나 감동",
        "울림": "마음에 깊이 와닿는 감동이나 자극",
        "감사하다": "고마운 마음이 있다",
        "뿌듯하다": "보람이나 만족감으로 마음이 가득하다"
    },
    "5. 미래와 다짐": {
        "발판": "앞으로 나아가기 위한 기초나 계기",
        "원동력": "어떤 일을 추진해 나가는 근본적인 힘",
        "실천": "생각한 바를 실제로 행함",
        "지향하다": "어떤 목표를 향해 나아가다",
        "정진하다": "목표를 향해 꾸준히 노력하여 나아가다",
        "밑거름": "어떤 일의 기초가 되어 발전을 돕는 요소"
    }
}

# -----------------------------
# 사용자 입력
# -----------------------------
st.subheader("📝 소감문 기본 정보")

education = st.text_input(
    "어떤 교육을 들었나요?",
    placeholder="예: 양성평등 교육, 학교폭력 예방 교육"
)

char_count = st.number_input(
    "원하는 소감문 글자 수 (공백 포함)",
    min_value=100,
    max_value=3000,
    value=400,
    step=50
)

st.divider()

# -----------------------------
# 간단한 소감 입력
# -----------------------------
st.subheader("💭 나의 생각 입력하기")

feeling = st.text_area(
    "교육을 듣고 기억에 남는 내용이나 느낀 점을 자유롭게 작성해 주세요.",
    placeholder="예: 처음에는 나와 크게 관련이 없다고 생각했지만, 교육을 듣고 생각이 달라졌다...",
    height=150
)

st.divider()

# -----------------------------
# 단어 선택
# -----------------------------
st.subheader("📚 소감문에 사용할 단어 선택")
st.caption("아래 30개 단어 중 최소 5개 이상 선택해 주세요.")

selected_words = []

for category, words in word_categories.items():
    with st.expander(category, expanded=True):
        for word, meaning in words.items():
            checked = st.checkbox(
                f"**{word}** - {meaning}",
                key=f"word_{word}"
            )
            if checked:
                selected_words.append(word)

st.write(f"현재 선택한 단어: **{len(selected_words)}개**")

if len(selected_words) < 5:
    st.info(f"소감문을 작성하려면 {5 - len(selected_words)}개를 더 선택해 주세요.")
else:
    st.success("단어 선택이 완료되었습니다!")

st.divider()

# -----------------------------
# Gemini AI 소감문 생성
# -----------------------------
st.subheader("✨ AI 소감문 만들기")

if st.button("소감문 작성하기", type="primary", use_container_width=True):

    if not education.strip():
        st.error("어떤 교육을 들었는지 입력해 주세요.")

    elif not feeling.strip():
        st.error("교육을 듣고 느낀 점을 간단하게 입력해 주세요.")

    elif len(selected_words) < 5:
        st.error("소감문 작성에 필요한 단어를 최소 5개 선택해 주세요.")

    else:
        try:
            api_key = st.secrets["GEMINI_API_KEY"]
            client = genai.Client(api_key=api_key)

            selected_meanings = []

            for category, words in word_categories.items():
                for word, meaning in words.items():
                    if word in selected_words:
                        selected_meanings.append(
                            f"{word}: {meaning}"
                        )

            prompt = f"""
당신은 학생의 교육 소감문 작성을 도와주는 글쓰기 도우미입니다.

다음 정보를 바탕으로 자연스러운 소감문을 작성하세요.

[교육 주제]
{education}

[학생이 직접 입력한 생각]
{feeling}

[반드시 활용할 핵심 단어]
{', '.join(selected_words)}

[핵심 단어의 의미]
{chr(10).join(selected_meanings)}

[글자 수]
공백 포함 약 {char_count}자

[작성 조건]
1. 학생이 직접 작성한 것처럼 자연스럽고 평범한 문체를 사용하세요.
2. 지나치게 전문적이거나 어려운 표현은 피하세요.
3. 학생이 입력한 생각과 경험을 중심으로 작성하세요.
4. 선택한 단어를 문맥에 맞게 자연스럽게 활용하세요.
5. 단어를 억지로 나열하지 마세요.
6. 교육 내용에 대한 이해, 느낀 점, 앞으로의 다짐이 드러나도록 작성하세요.
7. 입력하지 않은 경험이나 사실을 임의로 만들어 내지 마세요.
8. 글자 수는 공백 포함 약 {char_count}자에 최대한 맞추세요.
9. 제목이나 별도의 설명 없이 소감문 본문만 출력하세요.

이 조건에 맞춰 소감문을 작성하세요.
"""

            with st.spinner("AI가 소감문을 작성하고 있습니다..."):

                response = client.models.generate_content(
                    model="gemini-2.5-flash",
                    contents=prompt
                )

            result = response.text

            if result:
                st.session_state["generated_essay"] = result.strip()
                st.success("소감문 작성이 완료되었습니다!")
            else:
                st.error("소감문을 생성하지 못했습니다. 다시 시도해 주세요.")

        except KeyError:
            st.error(
                "Gemini API 키를 찾을 수 없습니다. "
                "Streamlit Cloud의 Secrets 설정을 확인해 주세요."
            )

        except Exception as e:
            st.error(f"오류가 발생했습니다: {e}")

# -----------------------------
# 결과 출력 및 수정
# -----------------------------
if "generated_essay" in st.session_state:

    st.divider()
    st.subheader("📄 작성된 소감문")

    edited_essay = st.text_area(
        "소감문을 확인하고 자유롭게 수정해 보세요.",
        value=st.session_state["generated_essay"],
        height=300,
        key="edited_essay"
    )

    # 글자 수 표시
    current_count = len(edited_essay)

    st.write(
        f"현재 글자 수: **{current_count}자** / "
        f"목표 글자 수: **{char_count}자**"
    )

    if current_count == char_count:
        st.success("목표 글자 수와 일치합니다!")
    else:
        st.caption(
            f"목표 글자 수와 {abs(current_count - char_count)}자 차이가 있습니다."
        )

    # 수정 내용 저장
    st.session_state["generated_essay"] = edited_essay

    st.markdown("#### 📋 복사용 소감문")
    st.code(edited_essay, language=None)

    # 다시 작성하기
    if st.button("🔄 처음부터 다시 작성하기", use_container_width=True):
        del st.session_state["generated_essay"]
        st.rerun()

st.divider()
st.caption("AI 소감문 작성소 | Gemini AI 기반 글쓰기 도우미")

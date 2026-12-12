import os
import json
import sqlite3
from datetime import datetime
from pathlib import Path

import streamlit as st
import pandas as pd

st.set_page_config(page_title="어른력 측정기", page_icon="🍼", layout="centered")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Gowun+Dodum&family=Jua&display=swap');
:root{--ink:#302821;--muted:#82776e;--pink:#ed8f9a;--peach:#ffefe4;--yellow:#fff0bd;--line:#efe4d9}
html,body,[class*="css"]{font-family:'Gowun Dodum',sans-serif;color:var(--ink)}
.stApp{background:linear-gradient(180deg,#fff9f3 0%,#fff 38%,#fffaf5 100%)}
[data-testid="stSidebar"]{background:#fff2e8;border-right:1px solid var(--line)}
.hero{padding:2rem 1.65rem 1.7rem;border:1px solid var(--line);border-radius:26px;background:radial-gradient(circle at 88% 15%,#ffe4c7 0,transparent 30%),linear-gradient(135deg,#fff0e6,#fffaf3);margin:1rem 0 1.2rem;box-shadow:0 12px 35px #9b735014}
.hero .eyebrow{font-size:.75rem;letter-spacing:.18em;color:#bd7074;font-weight:bold}
.hero h1{font-family:'Jua',sans-serif;font-size:3.05rem;line-height:1.12;letter-spacing:-.04em;margin:.45rem 0 .65rem;color:#382b26}
.hero p{color:#756961;line-height:1.8;margin:0}
.stButton>button{border-radius:13px;border:1px solid #e8d8cb;min-height:2.8rem}
.stButton>button[kind="primary"]{background:#ed8f9a;color:#fff;border:0;font-weight:700}
[data-testid="stProgressBar"]>div>div{background:#ed8f9a}
.qcard{border:1px solid var(--line);border-radius:18px;background:#fff;padding:1.1rem 1.25rem;margin:.5rem 0 1rem}
.result{background:linear-gradient(135deg,#fff0e4,#ffe8eb);border-radius:24px;padding:1.5rem;text-align:center;border:1px solid #f4d9d4}
.result h2{font-family:'Jua',sans-serif;font-size:2.2rem;margin:.2rem 0;color:#392d29}
.result .age{font-size:1.08rem;color:#a55d65;font-weight:bold}
.muted{color:var(--muted);font-size:.85rem;line-height:1.7}
.answer-card{padding:1rem 1.1rem;border:1px solid var(--line);border-radius:16px;background:white;margin:.65rem 0}
</style>
""", unsafe_allow_html=True)

QUESTIONS = [
    {
        "title": "집안일, 어느 정도 할 수 있어?",
        "answers": [
            ("아빠랑 엄마가 해주겠지 ~", 0),
            ("시키면 설거지나 빨래 정도는 도와줄 수 있어!", 1),
            ("서툴지만 그래도 1인분은 하는 편", 2),
            ("변기랑 싱크대 하수구까지 꼼꼼히 치우는 자취 프로", 3),
            ("내돈내산한 음식물 쓰레기 처리기와 식기세척기, 로봇 청소기가 해줌", 4),
        ],
    },
    {
        "title": "결혼식에 초대받았을 때 나의 반응은?",
        "answers": [
            ("결혼식? 맛있는 거 먹으러 가는 날인가?", 0),
            ("엄마 아빠 지인이라고? 내가 왜 가야 되지?", 1),
            ("내 친구가 결혼한다니!! 내가 부케 받아야 되나?", 2),
            ("직장 동료? 가긴 가자... 주차는 되나? 밥은 맛있나?", 3),
            ("내 주변은 이미 결혼한 지 오래... 더 이상 초대받지도 않는다.", 4),
        ],
    },
    {
        "title": "장례식장에 가게 됐다. 나는?",
        "answers": [
            ("장례식장 예절이 뭔지 아직 잘 모르겠다", 0),
            ("검은 옷을 입어야 한다는 건 앎", 1),
            ("조용히 인사하고 유가족을 배려함", 2),
            ("조의금과 조문 순서를 대체로 알고 있음", 3),
            ("상황에 맞춰 차분히 조문하고 주변도 살핌", 4),
        ],
    },
    {
        "title": "친구가 맵고 자극적인 음식을 먹자고 제안했다! 이때 가장 먼저 생각나는 건?",
        "answers": [
            ("매운 음식 잘 못 먹는 편 ㅠㅠ 나는 달고 짠 게 좋아!", 0),
            ("요즘 유행하는 핵불닭볶음면탕면", 1),
            ("매콤한 엽떡!", 2),
            ("닭발에 소주?", 3),
            ("아... 의사가 먹지 말라더라", 4),
        ],
    },
    {
        "title": "바쁜 한 주가 끝난 주말에는 보통 어떻게 보내?",
        "answers": [
            ("집에서 뒹굴뒹굴, 간식 먹으면서 충전!", 0),
            ("PC방이나 코인노래방으로 달려감", 1),
            ("엠티 가자고? 무조건 가야지 ~", 2),
            ("근교로 드라이브 가서 여유를 즐길 거야!", 3),
            ("친구? 친구가 뭐지... 9-6하느라 까먹었어...", 4),
        ],
    },
    {
        "title": "알바나 직장생활 경험치는 어느 정도야?",
        "answers": [
            ("한 번도 해본 적 없다", 0),
            ("알바는 해봤는데 직장 생활은 하고 싶어 ㅠㅠ", 1),
            ("첫 직장 생활 중!", 2),
            ("직장 생활에 적응했고 내 몫을 해내는 중!", 3),
            ("이미 여러 번의 이직을 경험한 프로직장인", 4),
        ],
    },
    {
        "title": "돈 부문, 지금 나의 상황은?",
        "answers": [
            ("엄마, 아빠에게 용돈을 받아씀", 0),
            ("용돈도 받지만, 알바해서 돈을 벌어씀", 1),
            ("월급 받았고, 통신비랑 4대 보험은 내 명의로.", 2),
            ("생활비와 고정 지출을 내 수입 안에서 관리함", 3),
            ("이젠 부모님 용돈도 내가 챙김", 4),
        ],
    },
    {
        "title": "요즘 유행이나 밈, 나는 어느 쪽?",
        "answers": [
            ("내가 틱톡 찍어 올려야지 ~", 0),
            ("릴스에서 보고 바로 생활에 적용한다", 1),
            ("알긴 아는데.. 어떻게 쓰는 거지?", 2),
            ("알고 싶지도 않음", 3),
            ("유행을 따라가기보다 내 취향을 지키는 중", 4),
        ],
    },
    {
        "title": "예약·서류·공과금 같은 생활 업무는?",
        "answers": [
            ("그게 뭔데? 알려주고 하라 해야지 갑자기 하라고 하면 나 당황스럽지", 0),
            ("뭐가 뭔지 아직도 모르지만 일단 내라니까 내야지", 1),
            ("하나씩 해보는 중! 이제 조금씩 감이 와", 2),
            ("이제는 적응했고, 엄마아빠가 존경스러움.", 3),
            ("대출이자랑 공과금 내고 나니 월급이 통장을 스침", 4),
        ],
    },
]

CATEGORY_QUESTIONS = {
    "집안·생활 관리": [0, 8],
    "경조사 경험치": [1, 2],
    "일·경제력": [5, 6],
    "체력·주말 회복력": [3, 4],
    "유행 레이더": [7],
}

RESULTS = [
    ("아기", "0세–13세", "아직은 어른들이 챙겨주는 게 최고! 오늘은 퀴즈만 풀고 귀가하세요 🍼"),
    ("학생", "14세–19세", "어른 세계 입장 전, 경험치를 차곡차곡 쌓는 중! 호기심과 에너지는 만렙이에요 🎒"),
    ("사회초년생", "20세–29세", "어른 모드에 적응 중! 모르는 건 배우고, 월급날과 공과금 날짜를 함께 알아가는 단계예요 🧾"),
    ("어엿한 사회인", "30세–39세", "일과 생활의 밸런스를 맞추는 어른! 주말의 소중함과 자동이체의 위력을 알게 됐어요 ☕"),
    ("한 집안의 가장", "40세 이상", "집안의 대소사를 챙기는 어른력 만렙! 그래도 가끔은 누군가에게 기대도 괜찮아요 🏆"),
]
AGE_GROUPS = [row[0] for row in RESULTS]

DB_PATH = os.environ.get("ADULT_QUIZ_DB", str(Path(__file__).with_name("adult_quiz.db")))

def get_connection():
    con = sqlite3.connect(DB_PATH, timeout=15)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    with get_connection() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS reflections (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nickname TEXT NOT NULL,
            result_stage TEXT NOT NULL,
            definition TEXT NOT NULL,
            felt_adult TEXT NOT NULL,
            created_at TEXT NOT NULL
        )""")
        con.execute("""CREATE TABLE IF NOT EXISTS quiz_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            result_stage TEXT NOT NULL,
            adult_age INTEGER NOT NULL,
            total_score INTEGER NOT NULL,
            category_scores TEXT NOT NULL,
            created_at TEXT NOT NULL
        )""")
        con.execute("""CREATE TABLE IF NOT EXISTS questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nickname TEXT NOT NULL,
            asker_group TEXT NOT NULL,
            title TEXT NOT NULL,
            body TEXT NOT NULL,
            created_at TEXT NOT NULL
        )""")
        con.execute("""CREATE TABLE IF NOT EXISTS question_answers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            question_id INTEGER NOT NULL,
            nickname TEXT NOT NULL,
            answerer_group TEXT NOT NULL,
            body TEXT NOT NULL,
            created_at TEXT NOT NULL
        )""")
        con.execute("""CREATE TABLE IF NOT EXISTS advice_posts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nickname TEXT NOT NULL,
            author_group TEXT NOT NULL,
            target_group TEXT NOT NULL,
            body TEXT NOT NULL,
            created_at TEXT NOT NULL
        )""")

init_db()

def get_result(total):
    adult_age = round((total / (len(QUESTIONS) * 4)) * 50)
    if adult_age <= 13:
        i = 0
    elif adult_age <= 19:
        i = 1
    elif adult_age <= 29:
        i = 2
    elif adult_age <= 39:
        i = 3
    else:
        i = 4
    return adult_age, RESULTS[i]

def get_category_scores(answers):
    scores = {}
    for category, question_ids in CATEGORY_QUESTIONS.items():
        earned = sum(answers[qid][1] for qid in question_ids)
        scores[category] = round(earned / (len(question_ids) * 4) * 100)
    return scores

def reset_quiz():
    for k in ("quiz_answers", "quiz_step", "quiz_done", "quiz_total", "show_reflection_form"):
        st.session_state.pop(k, None)
    for k in list(st.session_state.keys()):
        if k.startswith("answer_"):
            st.session_state.pop(k, None)

with st.sidebar:
    st.markdown("## 🍼 어른력 측정기")
    page = st.radio("메뉴", ["어른력 테스트", "우리들의 어른 이야기", "윗세대에게 질문", "아랫세대에게 한마디", "만든 사람의 안내"], label_visibility="collapsed", key="page_nav")
    st.markdown("---")
    st.caption("정답은 없고, 추억과 웃음만 있습니다. 결과는 재미로만 봐주세요!")

if page == "만든 사람의 안내":
    st.markdown('<div class="hero"><div class="eyebrow">GROWN-UP CHECK</div><h1>어른이란 뭘까?</h1><p>생활 경험과 어른에 대한 생각을 나누는 가벼운 퀴즈예요.</p></div>', unsafe_allow_html=True)
    st.markdown("### 이용 방법")
    st.markdown("1. 9개 질문에 나와 가장 가까운 답을 골라요.\n2. 결과 단계와 어른력 나이를 확인해요.\n3. 마지막 두 질문에 답하면 게시판에서 다른 사람들의 생각도 볼 수 있어요.")
    st.markdown("### 프로젝트에서 활용한 데이터 처리")
    st.markdown("- **수집:** 퀴즈 완료 시 결과 단계와 다섯 영역 점수를 모으고, 공개 동의를 받은 성찰 답변을 게시판에 저장합니다.\n- **처리:** 선택지를 0~4점으로 변환하고, 문항을 생활 관리·경조사·일/경제·회복력·유행 영역으로 분류합니다.\n- **분석:** 전체 점수로 결과 단계를 계산하고, 참여자 결과 단계와 영역별 평균을 집계합니다.\n- **시각화:** 개인 영역별 막대그래프와 전체 참여자 통계를 막대그래프로 보여줍니다.")
    st.markdown("### 서로 다른 세대의 경험 나누기")
    st.markdown("- **윗세대에게 질문:** 질문자는 자기 연령대를 선택하고, 그보다 높은 연령대를 선택한 이용자가 답할 수 있어요.\n- **아랫세대에게 한마디:** 작성자는 자기 연령대보다 어린 대상에게 응원이나 조언을 남겨요.\n- 게시판 연령대는 이용자가 직접 고르며 실제 나이를 인증하지 않습니다.")
    st.info("결과는 실제 나이·성숙도·경제력을 판정하지 않는 재미용 결과입니다. 매운 음식, 결혼식 경험, 직장 경험 등은 사람마다 처지가 다르니 점수에 의미를 너무 두지 마세요.")
    st.markdown("게시판에 적은 답변은 이 앱을 이용하는 다른 방문자에게 공개됩니다. 실명, 전화번호, 주소 등 개인정보는 적지 말아주세요.")
elif page == "우리들의 어른 이야기":
    st.markdown('<div class="hero"><div class="eyebrow">COMMUNITY BOARD</div><h1>우리들의<br>어른 이야기</h1><p>다른 사람은 어떤 순간에 어른이 되었다고 느꼈을까요?</p></div>', unsafe_allow_html=True)
    with get_connection() as con:
        rows = con.execute("SELECT nickname, result_stage, definition, felt_adult, created_at FROM reflections ORDER BY id DESC LIMIT 100").fetchall()
    if not rows:
        st.info("아직 올라온 이야기가 없어요. 첫 번째 이야기를 남겨주세요!")
    else:
        st.caption(f"최근 답변 {len(rows)}개")
        for row in rows:
            try:
                date = datetime.fromisoformat(row["created_at"]).strftime("%Y.%m.%d")
            except Exception:
                date = ""
            st.markdown('<div class="answer-card">', unsafe_allow_html=True)
            st.markdown(f"**{row['nickname']}**　·　{row['result_stage']}　·　{date}")
            st.markdown("**내가 생각하는 어른**")
            st.text(row["definition"])
            st.markdown("**내가 어른이 되었다고 느낀 순간**")
            st.text(row["felt_adult"])
            st.markdown('</div>', unsafe_allow_html=True)
    st.markdown("### 방문자 어른력 데이터")
    with get_connection() as con:
        stats = con.execute("SELECT result_stage, adult_age, category_scores FROM quiz_results").fetchall()
    if not stats:
        st.caption("퀴즈 결과가 쌓이면 익명 통계를 여기서 확인할 수 있어요.")
    else:
        stage_order = [row[0] for row in RESULTS]
        stage_counts = {stage: 0 for stage in stage_order}
        category_totals = {category: 0 for category in CATEGORY_QUESTIONS}
        for row in stats:
            stage_counts[row["result_stage"]] += 1
            for category, value in json.loads(row["category_scores"]).items():
                category_totals[category] += value
        total_people = len(stats)
        average_age = round(sum(row["adult_age"] for row in stats) / total_people, 1)
        metric_a, metric_b = st.columns(2)
        metric_a.metric("참여 인원", f"{total_people}명")
        metric_b.metric("평균 어른력 나이", f"{average_age}살")
        st.caption("개별 답변은 저장하지 않고, 결과 단계와 영역별 점수만 익명 집계합니다.")
        chart_left, chart_right = st.columns(2)
        with chart_left:
            st.markdown("**결과 단계 분포**")
            st.bar_chart(pd.DataFrame({"응답 수": [stage_counts[s] for s in stage_order]}, index=stage_order), color="#ed8f9a")
        with chart_right:
            st.markdown("**영역별 평균 어른력**")
            st.bar_chart(pd.DataFrame({"평균 점수(%)": [round(category_totals[c] / total_people) for c in CATEGORY_QUESTIONS]}, index=list(CATEGORY_QUESTIONS)), color="#d9a86c")
    st.markdown("---")
    st.caption("게시판 답변은 공개 게시물입니다. 실명이나 연락처 등 개인정보는 올리지 말아주세요.")
elif page == "윗세대에게 질문":
    st.markdown('<div class="hero"><div class="eyebrow">ASK SOMEONE OLDER</div><h1>윗세대에게<br>물어봐요</h1><p>먼저 겪어본 사람에게 묻고 싶은 질문을 남겨보세요.</p></div>', unsafe_allow_html=True)
    st.caption("연령대는 본인 선택이며 확인되지 않아요. 질문과 답변은 공개되니 개인정보는 적지 마세요.")
    with st.form("ask_question_form"):
        nick = st.text_input("닉네임 (선택)", max_chars=20, placeholder="익명")
        asker_group = st.selectbox("내 연령대", AGE_GROUPS, key="asker_group")
        title = st.text_input("질문 제목", max_chars=80, placeholder="예: 첫 월급을 받으면 무엇부터 해야 하나요?")
        body = st.text_area("질문 내용", max_chars=600, placeholder="상황이나 궁금한 점을 적어주세요.")
        consent = st.checkbox("질문이 게시판에 공개되는 것에 동의합니다.")
        send_question = st.form_submit_button("질문 올리기", type="primary", use_container_width=True)
    if send_question:
        if not title.strip() or not body.strip():
            st.error("제목과 질문 내용을 모두 적어주세요.")
        elif not consent:
            st.error("게시판 공개에 동의해야 질문을 올릴 수 있어요.")
        else:
            with get_connection() as con:
                con.execute(
                    "INSERT INTO questions (nickname, asker_group, title, body, created_at) VALUES (?, ?, ?, ?, ?)",
                    (nick.strip()[:20] or "익명", asker_group, title.strip(), body.strip(), datetime.now().astimezone().isoformat(timespec="seconds")),
                )
            st.success("질문을 올렸어요!")
    st.markdown("### 질문과 답변")
    with get_connection() as con:
        questions = con.execute("SELECT * FROM questions ORDER BY id DESC LIMIT 50").fetchall()
    if not questions:
        st.info("아직 질문이 없어요. 궁금한 걸 먼저 물어봐도 좋아요!")
    for q in questions:
        asker_index = AGE_GROUPS.index(q["asker_group"]) if q["asker_group"] in AGE_GROUPS else 0
        with st.container(border=True):
            st.caption(f"{q['nickname']} · {q['asker_group']}에서 질문")
            st.markdown(f"**{q['title']}**")
            st.text(q["body"])
            with get_connection() as con:
                replies = con.execute("SELECT * FROM question_answers WHERE question_id = ? ORDER BY id", (q["id"],)).fetchall()
            st.markdown(f"**답변 {len(replies)}개**")
            for reply in replies:
                st.caption(f"{reply['nickname']} · {reply['answerer_group']}의 답변")
                st.text(reply["body"])
            older_groups = AGE_GROUPS[asker_index + 1:]
            if older_groups:
                with st.form(f"reply_form_{q['id']}"):
                    responder = st.text_input("답변자 닉네임 (선택)", max_chars=20, key=f"reply_nick_{q['id']}", placeholder="익명")
                    responder_group = st.selectbox("내 연령대", older_groups, key=f"reply_group_{q['id']}")
                    reply_body = st.text_area("먼저 겪어본 사람으로서 답변하기", max_chars=600, key=f"reply_body_{q['id']}")
                    reply_consent = st.checkbox("답변 공개에 동의합니다.", key=f"reply_consent_{q['id']}")
                    send_reply = st.form_submit_button("답변 남기기")
                if send_reply:
                    if not reply_body.strip():
                        st.error("답변 내용을 적어주세요.")
                    elif not reply_consent:
                        st.error("공개에 동의해야 답변을 남길 수 있어요.")
                    else:
                        with get_connection() as con:
                            con.execute(
                                "INSERT INTO question_answers (question_id, nickname, answerer_group, body, created_at) VALUES (?, ?, ?, ?, ?)",
                                (q["id"], responder.strip()[:20] or "익명", responder_group, reply_body.strip(), datetime.now().astimezone().isoformat(timespec="seconds")),
                            )
                        st.success("답변을 남겼어요! 페이지를 새로 고침하면 목록에 보입니다.")
            else:
                st.caption("나보다 높은 연령대로 설정할 수 있는 선택지가 없어, 이 질문에는 답변을 받을 수 없어요.")
elif page == "아랫세대에게 한마디":
    st.markdown('<div class="hero"><div class="eyebrow">A NOTE FOR THE NEXT GENERATION</div><h1>먼저 걸어온 길에서<br>한마디</h1><p>나보다 어린 세대에게 전하고 싶은 조언이나 응원을 남겨보세요.</p></div>', unsafe_allow_html=True)
    st.caption("연령대는 본인 선택이며 확인되지 않아요. 메시지는 공개되니 개인정보는 적지 마세요.")
    author_group = st.selectbox("내 연령대", AGE_GROUPS, key="advice_author_group")
    author_index = AGE_GROUPS.index(author_group)
    if author_index == 0:
        st.info("현재 선택한 연령대보다 어린 대상 연령대가 없어요. 연령대를 바꾸면 메시지를 남길 수 있습니다.")
        target_group = None
    else:
        target_options = AGE_GROUPS[:author_index]
        if st.session_state.get("advice_target_group") not in target_options:
            st.session_state.pop("advice_target_group", None)
        target_group = st.selectbox("누구에게 전할까요?", target_options, key="advice_target_group")
    with st.form("advice_form"):
        author = st.text_input("닉네임 (선택)", max_chars=20, placeholder="익명")
        advice_body = st.text_area("하고 싶은 말", max_chars=700, placeholder="내가 그 나이였을 때 듣고 싶었던 말이나, 먼저 겪은 사람으로서 전하고 싶은 이야기를 적어주세요.")
        advice_consent = st.checkbox("메시지가 게시판에 공개되는 것에 동의합니다.")
        send_advice = st.form_submit_button("응원 메시지 남기기", type="primary", use_container_width=True, disabled=(target_group is None))
    if send_advice:
        if not advice_body.strip():
            st.error("메시지를 적어주세요.")
        elif not advice_consent:
            st.error("공개에 동의해야 메시지를 남길 수 있어요.")
        else:
            with get_connection() as con:
                con.execute(
                    "INSERT INTO advice_posts (nickname, author_group, target_group, body, created_at) VALUES (?, ?, ?, ?, ?)",
                    (author.strip()[:20] or "익명", author_group, target_group, advice_body.strip(), datetime.now().astimezone().isoformat(timespec="seconds")),
                )
            st.success("응원 메시지를 남겼어요!")
    st.markdown("### 세대별 응원 메시지")
    target_filter = st.selectbox("보고 싶은 대상 연령대", ["전체"] + AGE_GROUPS, key="advice_filter")
    with get_connection() as con:
        if target_filter == "전체":
            messages = con.execute("SELECT * FROM advice_posts ORDER BY id DESC LIMIT 100").fetchall()
        else:
            messages = con.execute("SELECT * FROM advice_posts WHERE target_group = ? ORDER BY id DESC LIMIT 100", (target_filter,)).fetchall()
    if not messages:
        st.info("아직 메시지가 없어요. 첫 응원을 남겨주세요!")
    for msg in messages:
        with st.container(border=True):
            st.caption(f"{msg['author_group']} {msg['nickname']} → {msg['target_group']}")
            st.text(msg["body"])
else:
    st.markdown('<div class="hero"><div class="eyebrow">GROWN-UP CHECK · 9 QUESTIONS</div><h1>나의 어른력은<br>몇 살일까?</h1><p>집안일부터 청첩장, 공과금까지. 나와 가장 가까운 답을 골라봐!</p></div>', unsafe_allow_html=True)
    if "quiz_answers" not in st.session_state:
        st.session_state.quiz_answers = [None] * len(QUESTIONS)
        st.session_state.quiz_step = 0
        st.session_state.quiz_done = False

    if not st.session_state.quiz_done:
        i = st.session_state.quiz_step
        st.progress((i + 1) / len(QUESTIONS), text=f"질문 {i+1} / {len(QUESTIONS)}")
        q = QUESTIONS[i]
        st.markdown(f'<div class="qcard"><div class="muted">QUESTION {i+1:02d}</div><h3>{q["title"]}</h3></div>', unsafe_allow_html=True)
        circled = ["①", "②", "③", "④", "⑤", "⑥"]
        answer_texts = [a[0] for a in q["answers"]]
        labels = [f"{circled[j]}  {answer}" for j, answer in enumerate(answer_texts)]
        prev = st.session_state.quiz_answers[i]
        default = answer_texts.index(prev[0]) if prev else None
        choice = st.radio("가장 나다운 답을 골라줘", labels, index=default, key=f"answer_{i}", label_visibility="collapsed")
        col_back, col_next = st.columns(2)
        with col_back:
            if i > 0 and st.button("← 이전 질문", use_container_width=True):
                selected_index = labels.index(choice)
                st.session_state.quiz_answers[i] = (answer_texts[selected_index], q["answers"][selected_index][1])
                st.session_state.quiz_step -= 1
                st.rerun()
        with col_next:
            button_text = "결과 확인하기 ✨" if i == len(QUESTIONS)-1 else "다음 질문 →"
            if st.button(button_text, type="primary", use_container_width=True):
                selected_index = labels.index(choice)
                score = q["answers"][selected_index][1]
                st.session_state.quiz_answers[i] = (answer_texts[selected_index], score)
                if i < len(QUESTIONS)-1:
                    st.session_state.quiz_step += 1
                else:
                    total = sum(item[1] for item in st.session_state.quiz_answers)
                    adult_age, result = get_result(total)
                    category_scores = get_category_scores(st.session_state.quiz_answers)
                    with get_connection() as con:
                        con.execute(
                            "INSERT INTO quiz_results (result_stage, adult_age, total_score, category_scores, created_at) VALUES (?, ?, ?, ?, ?)",
                            (result[0], adult_age, total, json.dumps(category_scores, ensure_ascii=False), datetime.now().astimezone().isoformat(timespec="seconds")),
                        )
                    st.session_state.quiz_total = total
                    st.session_state.quiz_done = True
                st.rerun()
    else:
        age, result = get_result(st.session_state.quiz_total)
        stage, band, description = result
        st.markdown(f'<div class="result"><div>🎉 당신의 어른력 결과 🎉</div><h2>{stage}</h2><div class="age">어른력 {age}살 · {band}</div><p>{description}</p></div>', unsafe_allow_html=True)
        st.markdown(f"**어른력 점수**　{st.session_state.quiz_total} / {len(QUESTIONS)*4}")
        st.progress(st.session_state.quiz_total / (len(QUESTIONS)*4))
        st.caption("실제 나이를 계산한 결과가 아니라, 답변을 점수로 바꿔 붙인 재미용 단계예요.")
        category_scores = get_category_scores(st.session_state.quiz_answers)
        strongest = max(category_scores, key=category_scores.get)
        growth_area = min(category_scores, key=category_scores.get)
        st.markdown("### 나의 어른력 프로필")
        st.caption("각 영역의 선택 점수를 해당 영역의 최대 점수로 나눈 참고값이에요.")
        st.bar_chart(pd.DataFrame({"내 점수(%)": list(category_scores.values())}, index=list(category_scores.keys())), color="#ed8f9a")
        st.info(f"강점 영역은 **{strongest}**! 다음에 경험치를 쌓아볼 영역은 **{growth_area}**예요. 각자 사정에 따라 달라지는 재미용 프로필이니 가볍게 봐주세요.")
        with st.expander("점수는 어떻게 계산했나요?"):
            st.markdown("각 답변에 0~4점을 부여하고 9개 문항의 합계를 0~50 범위의 ‘어른력 나이’로 환산했어요. 문항은 다섯 영역으로 묶어 별도 비교합니다. 이 점수는 검증된 심리검사나 실제 연령 추정이 아니라, 프로젝트 시연을 위한 단순 규칙 기반 분석입니다.")
        with st.expander("내 답변 다시 보기"):
            for idx, (q, answer) in enumerate(zip(QUESTIONS, st.session_state.quiz_answers), start=1):
                st.write(f"{idx}. {q['title']}")
                st.caption(answer[0] if answer else "응답 없음")

        st.markdown("### 이제 당신의 이야기도 들려줘")
        st.write("**당신이 생각하는 어른은?** 그리고 **어른이 되었다고 느낄 때는 언제인가요?**")
        with st.form("reflection_form"):
            nickname = st.text_input("게시판 닉네임 (선택)", max_chars=20, placeholder="익명")
            definition = st.text_area("당신이 생각하는 어른은?", max_chars=500, placeholder="예: 자기 선택에 책임지고, 필요할 땐 도움을 청할 줄 아는 사람")
            felt = st.text_area("어른이 되었다고 느낄 때는 언제인가요?", max_chars=500, placeholder="예: 아플 때 스스로 병원 예약하고 약을 챙겼을 때")
            public_ok = st.checkbox("내 답변이 게시판에 공개되는 것에 동의합니다.")
            submitted = st.form_submit_button("게시판에 답변 남기기", type="primary", use_container_width=True)
        if submitted:
            if not definition.strip() or not felt.strip():
                st.error("두 질문에 모두 답해 주세요.")
            elif not public_ok:
                st.error("다른 사람에게 답변을 공개하려면 동의가 필요해요.")
            else:
                safe_nick = nickname.strip()[:20] or "익명"
                with get_connection() as con:
                    con.execute(
                        "INSERT INTO reflections (nickname, result_stage, definition, felt_adult, created_at) VALUES (?, ?, ?, ?, ?)",
                        (safe_nick, stage, definition.strip(), felt.strip(), datetime.now().astimezone().isoformat(timespec="seconds")),
                    )
                st.success("답변을 게시판에 남겼어요. 다른 사람들의 이야기도 구경해 보세요!")
                st.session_state.show_reflection_form = True
        if st.session_state.get("show_reflection_form"):
            if st.button("우리들의 답변 보러 가기 💬"):
                st.session_state.page_nav = "우리들의 어른 이야기"
                st.rerun()
        if st.button("처음부터 다시 하기", key="restart"):
            reset_quiz()
            st.rerun()

st.markdown("---")
st.markdown('<p class="muted">🍼 어른력 측정기 · 서로 다른 삶의 속도를 존중해요.</p>', unsafe_allow_html=True)

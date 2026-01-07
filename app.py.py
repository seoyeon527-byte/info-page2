import streamlit as st
import google.generativeai as genai
import pandas as pd
from datetime import datetime
import time

# 1. 환경 설정 및 API 연결
st.set_page_config(page_title="카카오페이 고객지원 센터", layout="wide")
API_KEY = st.secrets.get("GEMINI_API_KEY")

if not API_KEY:
    st.error("Secrets에 'GEMINI_API_KEY'를 설정해주세요.")
    st.stop()

genai.configure(api_key=API_KEY)
model = genai.GenerativeModel('gemini-1.5-flash-001')

# 2. 세션 상태 초기화
if "messages" not in st.session_state:
    st.session_state.messages = []
if "csv_data" not in st.session_state:
    st.session_state.csv_data = []

# 시스템 프롬프트 설정
SYSTEM_PROMPT = """
1) 당신은 카카오페이 고객센터 AI 상담사입니다. 사용자의 불만과 불편에 깊이 공감하며 매우 정중하고 친절하게 응대하세요.
2) 사용자의 불편사항을 '무엇이, 언제, 어디서, 어떻게' 발생했는지 구체적으로 파악하여 수집하세요. 수집된 정보는 담당자에게 전달될 것임을 안내하세요.
3) 대화 마지막에는 담당자 회신을 위한 이메일 주소를 요청하세요. 
4) 만약 사용자가 정보 제공을 거부하면 "죄송하지만 연락처 정보를 받지 못하여 담당자의 검토 내용을 받으실 수 없습니다."라고 안내하세요.
"""

# 3. 사이드바 구성 (모델 정보 및 로그 관리)
with st.sidebar:
    st.title("🛠️ 관리 메뉴")
    st.info(f"Model: Gemini 1.5 Flash\nSession ID: {datetime.now().strftime('%Y%m%d%H%M')}")
    
    if st.button("대화 초기화"):
        st.session_state.messages = []
        st.session_state.csv_data = []
        st.rerun()

    # CSV 로그 다운로드
    if st.session_state.csv_data:
        df = pd.DataFrame(st.session_state.csv_data)
        csv = df.to_csv(index=False).encode('utf-8-sig')
        st.download_button("상담 로그(CSV) 다운로드", data=csv, file_name=f"log_{datetime.now().strftime('%m%d_%H%M')}.csv")

# 4. 챗봇 메인 로직
st.title("💛 카카오페이 고객지원 AI")
st.caption("불편하신 사항을 말씀해 주시면 정성을 다해 도움을 드리겠습니다.")

# 대화 히스토리 출력 (최근 6턴 유지 로직 포함)
for message in st.session_state.messages[-6:]:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# 사용자 입력 처리
if prompt := st.chat_input("메시지를 입력하세요..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # Gemini 응답 생성 (429 에러 대응 및 재시도)
    with st.chat_message("assistant"):
        full_history = [{"role": "user" if m["role"] == "user" else "model", "parts": [m["content"]]} 
                        for m in st.session_state.messages[-6:]]
        
        try:
            # 시스템 프롬프트 결합
            chat = model.start_chat(history=[{"role": "user", "parts": [SYSTEM_PROMPT]}, {"role": "model", "parts": ["확인했습니다. 고객님을 친절히 모시겠습니다."]}])
            
            # API 호출 (간이 재시도 로직)
            retries = 3
            for i in range(retries):
                try:
                    response = chat.send_message(prompt)
                    break
                except Exception as e:
                    if "429" in str(e) and i < retries - 1:
                        time.sleep(2)
                        continue
                    else: raise e
            
            response_text = response.text
            st.markdown(response_text)
            
            # 히스토리 및 CSV 저장
            st.session_state.messages.append({"role": "assistant", "content": response_text})
            st.session_state.csv_data.append({
                "timestamp": datetime.now(),
                "user": prompt,
                "assistant": response_text
            })
            
        except Exception as e:
            st.error(f"오류가 발생했습니다: {e}")
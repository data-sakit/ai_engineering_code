import asyncio
import os

import streamlit as st

# Ключ из секретов Streamlit Cloud кладём в окружение ДО импорта agent
try:
    if "OPENAI_API_KEY" in st.secrets:
        os.environ["OPENAI_API_KEY"] = st.secrets["OPENAI_API_KEY"]
except Exception:
    pass

from agent import ask, check_sources
from tools import get_index

@st.cache_resource
def get_loop():
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    return loop


LOOP = get_loop()

st.set_page_config(page_title="Documentation Agent", page_icon="📚")
st.title("📚 Documentation Agent")
st.caption("Отвечает только по документации Evidently и цитирует источники.")


@st.cache_resource
def warm_up():
    get_index()  # строим индекс один раз на процесс
    return True


warm_up()

if "messages" not in st.session_state:
    st.session_state.messages = []

for m in st.session_state.messages:
    with st.chat_message(m["role"]):
        st.markdown(m["content"])

question = st.chat_input("Спросите что-нибудь про Evidently")
if question:
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        with st.spinner("Ищу в документации..."):
            result = LOOP.run_until_complete(ask(question))
            answer, problems = check_sources(result.output)

        if answer.found_answer and answer.answer:
            st.markdown(answer.answer)
        else:
            st.warning("В документации ответа нет.")

        if answer.sources:
            st.caption("Источники: " + ", ".join(answer.sources))
        for p in problems:
            st.caption(f"⚠️ {p}")

    st.session_state.messages.append(
        {"role": "assistant", "content": answer.answer or "—"}
    )

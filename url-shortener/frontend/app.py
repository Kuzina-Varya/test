import os

import httpx
import streamlit as st

from frontend.client import InvalidUrlError, shorten_url

st.set_page_config(page_title="Сокращение ссылок")
st.title("Сокращение ссылок")

with st.form("shorten_link"):
    long_url = st.text_input("Длинный URL", placeholder="https://example.com")
    submitted = st.form_submit_button("Сократить", type="primary")

if submitted:
    api_url = os.getenv("API_BASE_URL", "http://localhost:8000")
    try:
        short_url = shorten_url(api_url, long_url)
    except InvalidUrlError as error:
        st.error(str(error))
    except (httpx.HTTPError, ValueError, KeyError):
        st.error("Сервис сокращения ссылок недоступен. Попробуйте ещё раз.")
    else:
        st.success("Короткая ссылка готова")
        st.link_button(short_url, short_url)

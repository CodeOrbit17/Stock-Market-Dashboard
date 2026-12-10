"""
app.py  -  START THE DASHBOARD FROM HERE
----------------------------------------
Run with:   streamlit run app.py      (or double-click run.bat on Windows)
"""

import os
import sys

import streamlit as st

# This must be the first Streamlit command.
st.set_page_config(page_title="Stock Market Dashboard", page_icon="\U0001F4C8", layout="wide",
                   initial_sidebar_state="expanded")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import dashboard  # noqa: E402


def load_css():
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "style.css")
    try:
        with open(path, "r", encoding="utf-8") as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
    except OSError:
        pass  # the app still works without the extra styling


def main():
    load_css()
    settings = dashboard.render_sidebar()
    try:
        dashboard.PAGES[st.session_state["nav"]](settings)
    except Exception as error:  # never show a scary traceback to the user
        st.error("Something unexpected went wrong while drawing this page. "
                 "Please press 'Refresh data' in the sidebar or choose another page.")
        st.caption(f"Technical detail: {type(error).__name__}: {error}")
    st.markdown('<div class="footer">For education only. Prices are delayed or sample data and '
                'are not financial advice.</div>', unsafe_allow_html=True)


main()

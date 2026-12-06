import streamlit as st
from rag import answer, render, DISCLAIMER, load_chunks

st.set_page_config(page_title="HDFC MF FAQ Assistant", page_icon="📘")
st.title("📘 Mutual Fund FAQ Assistant")
st.caption("A Groww-style helper • Scope: HDFC Mutual Fund – Flexi Cap, Large Cap, ELSS Tax Saver, Large & Mid Cap")
st.write("Hi! Ask me factual questions about these HDFC Mutual Fund schemes. Every answer comes with one official source link.")
st.info(DISCLAIMER)

EXAMPLES = ["What is the lock-in period of HDFC ELSS Tax Saver?",
            "What is the exit load of HDFC Flexi Cap Fund?",
            "How do I download my capital gains statement?"]
cols = st.columns(3)
clicked = None
for c, ex in zip(cols, EXAMPLES):
    if c.button(ex, use_container_width=True):
        clicked = ex

q = st.text_input("Your question", placeholder="e.g. Riskometer of HDFC Flexi Cap Fund?")
q = clicked or q
if q:
    res = answer(q)  # PII is blocked inside answer(); the question is not stored or logged
    st.markdown(render(res).replace("\n", "  \n"))

_, path = load_chunks()
st.caption(f"Index: {path} • Please do not enter PAN, Aadhaar, account numbers, OTPs, emails or phone numbers.")

import streamlit as st
import pandas as pd
import numpy as np
from datetime import datetime
from io import BytesIO

st.set_page_config(page_title="CSV Standardizer", layout="wide")

if "step" not in st.session_state:
    st.session_state.step = 1
if "data" not in st.session_state:
    st.session_state.data = None
if "mapping" not in st.session_state:
    st.session_state.mapping = {}
if "result" not in st.session_state:
    st.session_state.result = None

@st.cache_data
def load_data(file):
    return pd.read_csv(file)

def go_next():
    st.session_state.step += 1

def go_back():
    st.session_state.step -= 1

def upload():
    st.title("Upload File")
    file = st.file_uploader("Upload CSV", type=["csv"])

    if file:
        df = load_data(file)
        st.session_state.data = df
        st.success("File loaded")
        st.dataframe(df.head(100))
        st.button("Next", on_click=go_next)

def mapping():
    st.title("Column Mapping")

    df = st.session_state.data
    cols = df.columns.tolist()
    required = ["User_ID", "Transaction_Date", "Amount"]

    m = {}
    for r in required:
        m[r] = st.selectbox(r, ["-- Select --"] + cols, key=r)

    st.session_state.mapping = m

    c1, c2 = st.columns(2)
    c1.button("Back", on_click=go_back)
    c2.button("Next", on_click=go_next)

def transform():
    st.title("Transform & Validate")

    df = st.session_state.data.copy()
    m = st.session_state.mapping

    try:
        df = df.rename(columns={
            m["User_ID"]: "User_ID",
            m["Transaction_Date"]: "Transaction_Date",
            m["Amount"]: "Amount"
        })
    except:
        st.error("Mapping issue")
        return

    if not pd.to_numeric(df["Amount"], errors="coerce").notnull().all():
        st.error("Invalid Amount column")

    try:
        df["Transaction_Date"] = pd.to_datetime(df["Transaction_Date"])
    except:
        st.error("Invalid Date column")

    dedup = st.checkbox("Remove duplicates")
    key = None
    if dedup:
        key = st.selectbox("Key", df.columns)

    null_mode = st.selectbox("Null Handling", ["None", "Value", "Mean"])
    fill_val = None
    if null_mode == "Value":
        fill_val = st.text_input("Value")

    scale = st.checkbox("Scaling")
    mult = 1.0
    if scale:
        mult = st.number_input("Multiplier", value=1.0)

    if st.button("Apply"):
        out = df.copy()

        if dedup:
            out = out.drop_duplicates(subset=[key])

        if null_mode == "Value":
            out = out.fillna(fill_val)

        if null_mode == "Mean":
            for c in out.select_dtypes(include=np.number).columns:
                out[c].fillna(out[c].mean(), inplace=True)

        if scale:
            out["Adjusted_Amount"] = out["Amount"] * mult

        st.session_state.result = out
        st.success("Done")
        st.dataframe(out.head(100))

    c1, c2 = st.columns(2)
    c1.button("Back", on_click=go_back)
    c2.button("Next", on_click=go_next)

def export():
    st.title("Export")

    df = st.session_state.result

    if df is None:
        st.warning("No data")
        return

    st.dataframe(df.head(100))

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")

    csv = df.to_csv(index=False).encode("utf-8")

    buffer = BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        df.to_excel(writer, index=False)

    st.download_button("Download CSV", csv, f"output_{ts}.csv", "text/csv")
    st.download_button("Download Excel", buffer.getvalue(), f"output_{ts}.xlsx")

    st.button("Back", on_click=go_back)

if st.session_state.step == 1:
    upload()
elif st.session_state.step == 2:
    mapping()
elif st.session_state.step == 3:
    transform()
elif st.session_state.step == 4:
    export()



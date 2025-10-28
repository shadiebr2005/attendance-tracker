import streamlit as st
import pandas as pd
import os
from datetime import datetime
from io import BytesIO

# --- CONFIG ---
DATA_FILE = "attendance_log.csv"
ADMIN_PASSWORD = "adminpass"  # change this before deploying

# Utility to ensure data file exists and to load existing names if present
def load_initial_names():
    # If the user provided an initial roster file (Book1.xlsx), try to read "Name" or "name" columns.
    roster = None
    try:
        roster = pd.read_excel("Book1.xlsx")
    except Exception:
        try:
            roster = pd.read_excel("book1.xlsx")
        except Exception:
            roster = None

    if roster is not None:
        for col in ["Name", "name", "Full Name", "full_name", "Resident"]:
            if col in roster.columns:
                return sorted(roster[col].dropna().astype(str).unique().tolist())
        # fallback: if first column looks like names, use non-numeric entries
        first_col = roster.columns[0]
        candidates = roster[first_col].dropna().astype(str).tolist()
        # simple filter: remove purely numeric
        candidates = [c for c in candidates if not c.strip().isdigit()]
        if candidates:
            return sorted(list(set(candidates)))
    # default empty
    return []

def ensure_data_file():
    if not os.path.exists(DATA_FILE):
        df = pd.DataFrame(columns=["timestamp","date","name","status","notes"])
        df.to_csv(DATA_FILE,index=False)

def load_data():
    ensure_data_file()
    return pd.read_csv(DATA_FILE, parse_dates=["timestamp"])

def save_entry(name, status, notes=""):
    df = load_data()
    now = pd.Timestamp.now()
    new = {"timestamp": now, "date": now.date().isoformat(), "name": name, "status": status, "notes": notes}
    df = pd.concat([df, pd.DataFrame([new])], ignore_index=True)
    df.to_csv(DATA_FILE,index=False)

st.set_page_config(page_title="Conference Attendance Logger", layout="wide")

st.title("Conference Attendance Logger")

page = st.sidebar.selectbox("Go to", ["Log Attendance", "Admin"])

if page == "Log Attendance":
    st.header("Log your attendance")
    # Load names from roster if available
    names = load_initial_names()
    if not names:
        st.info("No roster found in Book1.xlsx. Please type/select your name.")
        name = st.text_input("Your name")
    else:
        name = st.selectbox("Select your name", options=[""] + names)
    status = st.selectbox("Status", ["zoom-remote lecture", "excused", "missed"])
    notes = st.text_area("Optional notes (e.g., reason, session title)", max_chars=300)
    if st.button("Submit attendance"):
        if not name or str(name).strip()=="":
            st.error("Please provide/select your name before submitting.")
        else:
            save_entry(name.strip(), status, notes.strip())
            st.success(f"Recorded {status} for {name} at {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')}")

    st.markdown("---")
    st.subheader("Recent entries")
    df = load_data()
    if not df.empty:
        st.dataframe(df.sort_values("timestamp", ascending=False).head(100))
    else:
        st.write("No attendance recorded yet.")

elif page == "Admin":
    st.header("Admin — download attendance")
    pwd = st.text_input("Admin password", type="password")
    if pwd == ADMIN_PASSWORD:
        st.success("Authorized")
        df = load_data()
        st.write(f"Total records: {len(df)}")
        st.dataframe(df.sort_values("timestamp", ascending=False).head(200))
        # CSV download
        csv = df.to_csv(index=False)
        st.download_button("Download CSV", csv, file_name="attendance_log.csv", mime="text/csv")
        # Excel download
        towrite = BytesIO()
        df.to_excel(towrite, index=False, sheet_name="attendance")
        towrite.seek(0)
        st.download_button("Download Excel", towrite, file_name="attendance_log.xlsx", help="Download as .xlsx")
    else:
        if pwd:
            st.error("Incorrect password")
        else:
            st.info("Enter admin password to view/download records.")
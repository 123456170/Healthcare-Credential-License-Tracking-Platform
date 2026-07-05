import streamlit as st
import pandas as pd
from datetime import date, timedelta

st.set_page_config(page_title="Healthcare Credential & License Tracker", layout="wide")

st.title("🏥 Healthcare Credential & License Tracking Platform")
st.caption("Monitor certifications, renewals, reminders, compliance status, and employee records")

# ---------------------------
# Seed data
# ---------------------------
def seed_data():
    return pd.DataFrame([
        {
            "Employee ID": "E001",
            "Employee Name": "Alice Johnson",
            "Department": "Nursing",
            "Role": "RN",
            "Credential Type": "RN License",
            "Credential Number": "RN-89421",
            "Issuing Authority": "State Nursing Board",
            "Issue Date": date(2023, 6, 1),
            "Expiration Date": date(2026, 6, 1),
            "Status": "Active",
            "Compliance": "Compliant",
            "Reminder (Days Before)": 90,
            "Last Notified": None,
            "Notes": "BLS and ACLS current."
        },
        {
            "Employee ID": "E002",
            "Employee Name": "Michael Chen",
            "Department": "Radiology",
            "Role": "Radiology Tech",
            "Credential Type": "ARRT Certification",
            "Credential Number": "ARRT-55109",
            "Issuing Authority": "ARRT",
            "Issue Date": date(2022, 9, 15),
            "Expiration Date": date(2026, 9, 15),
            "Status": "Active",
            "Compliance": "Compliant",
            "Reminder (Days Before)": 60,
            "Last Notified": None,
            "Notes": ""
        },
        {
            "Employee ID": "E003",
            "Employee Name": "Sophia Patel",
            "Department": "Pharmacy",
            "Role": "Pharmacist",
            "Credential Type": "Pharmacist License",
            "Credential Number": "PH-11239",
            "Issuing Authority": "State Pharmacy Board",
            "Issue Date": date(2021, 3, 20),
            "Expiration Date": date(2025, 8, 1),
            "Status": "Expired",
            "Compliance": "Non-Compliant",
            "Reminder (Days Before)": 90,
            "Last Notified": None,
            "Notes": "Renewal submitted; awaiting approval."
        }
    ])


if "records" not in st.session_state:
    st.session_state.records = seed_data()

# ---------------------------
# Helpers
# ---------------------------
def compute_days_left(expiration_date):
    if pd.isna(expiration_date):
        return None
    return (expiration_date - date.today()).days

def get_compliance(exp_date):
    if pd.isna(exp_date):
        return "Unknown"
    return "Compliant" if exp_date >= date.today() else "Non-Compliant"

def get_status(exp_date):
    if pd.isna(exp_date):
        return "Unknown"
    days_left = compute_days_left(exp_date)
    if days_left < 0:
        return "Expired"
    elif days_left <= 30:
        return "Expiring Soon"
    return "Active"

def reminder_due(exp_date, reminder_days):
    if pd.isna(exp_date):
        return False
    trigger_date = exp_date - timedelta(days=int(reminder_days))
    return date.today() >= trigger_date and exp_date >= date.today()

# Normalize calculated fields on every run
df = st.session_state.records.copy()
df["Expiration Date"] = pd.to_datetime(df["Expiration Date"]).dt.date
df["Issue Date"] = pd.to_datetime(df["Issue Date"]).dt.date
df["Days Until Expiration"] = df["Expiration Date"].apply(compute_days_left)
df["Status"] = df["Expiration Date"].apply(get_status)
df["Compliance"] = df["Expiration Date"].apply(get_compliance)
st.session_state.records = df

# ---------------------------
# Sidebar filters
# ---------------------------
st.sidebar.header("Filters")
dept_filter = st.sidebar.multiselect(
    "Department", options=sorted(df["Department"].dropna().unique()), default=sorted(df["Department"].dropna().unique())
)
status_filter = st.sidebar.multiselect(
    "Status", options=sorted(df["Status"].dropna().unique()), default=sorted(df["Status"].dropna().unique())
)
compliance_filter = st.sidebar.multiselect(
    "Compliance", options=sorted(df["Compliance"].dropna().unique()), default=sorted(df["Compliance"].dropna().unique())
)

filtered = df[
    df["Department"].isin(dept_filter)
    & df["Status"].isin(status_filter)
    & df["Compliance"].isin(compliance_filter)
]

# ---------------------------
# Dashboard metrics
# ---------------------------
total = len(filtered)
compliant = (filtered["Compliance"] == "Compliant").sum()
non_compliant = (filtered["Compliance"] == "Non-Compliant").sum()
expiring_30 = ((filtered["Days Until Expiration"] >= 0) & (filtered["Days Until Expiration"] <= 30)).sum()
expired = (filtered["Status"] == "Expired").sum()

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Total Records", total)
c2.metric("Compliant", int(compliant))
c3.metric("Non-Compliant", int(non_compliant))
c4.metric("Expiring ≤ 30 Days", int(expiring_30))
c5.metric("Expired", int(expired))

st.divider()

# ---------------------------
# Alerts and reminders
# ---------------------------
st.subheader("🔔 Renewal Alerts")
alerts = []
for idx, row in filtered.iterrows():
    if reminder_due(row["Expiration Date"], row["Reminder (Days Before)"]):
        alerts.append({
            "Employee Name": row["Employee Name"],
            "Credential Type": row["Credential Type"],
            "Expiration Date": row["Expiration Date"],
            "Days Until Expiration": row["Days Until Expiration"],
            "Reminder Window": f"{row['Reminder (Days Before)']} days"
        })

if alerts:
    alert_df = pd.DataFrame(alerts).sort_values(by="Days Until Expiration")
    st.warning(f"{len(alert_df)} credential(s) currently in reminder window.")
    st.dataframe(alert_df, use_container_width=True)
else:
    st.success("No credentials currently in reminder window.")

st.divider()

# ---------------------------
# Main records table
# ---------------------------
st.subheader("📋 Employee Credential Records")
st.dataframe(
    filtered.sort_values(by=["Days Until Expiration", "Employee Name"], ascending=[True, True]),
    use_container_width=True,
    hide_index=True
)

csv = filtered.to_csv(index=False).encode("utf-8")
st.download_button(
    "⬇️ Download Filtered Records (CSV)",
    data=csv,
    file_name="credential_records_filtered.csv",
    mime="text/csv"
)

st.divider()

# ---------------------------
# Add / update record form
# ---------------------------
st.subheader("➕ Add New Credential Record")
with st.form("add_record_form", clear_on_submit=True):
    col1, col2, col3 = st.columns(3)
    with col1:
        employee_id = st.text_input("Employee ID")
        employee_name = st.text_input("Employee Name")
        department = st.text_input("Department")
        role = st.text_input("Role")
    with col2:
        credential_type = st.text_input("Credential Type")
        credential_number = st.text_input("Credential Number")
        issuing_authority = st.text_input("Issuing Authority")
        reminder_days = st.number_input("Reminder (Days Before)", min_value=1, max_value=365, value=90)
    with col3:
        issue_date = st.date_input("Issue Date", value=date.today() - timedelta(days=365))
        expiration_date = st.date_input("Expiration Date", value=date.today() + timedelta(days=365))
        notes = st.text_area("Notes")

    submitted = st.form_submit_button("Save Record")

if submitted:
    if not employee_id or not employee_name or not credential_type:
        st.error("Please complete required fields: Employee ID, Employee Name, Credential Type.")
    else:
        new_row = {
            "Employee ID": employee_id.strip(),
            "Employee Name": employee_name.strip(),
            "Department": department.strip(),
            "Role": role.strip(),
            "Credential Type": credential_type.strip(),
            "Credential Number": credential_number.strip(),
            "Issuing Authority": issuing_authority.strip(),
            "Issue Date": issue_date,
            "Expiration Date": expiration_date,
            "Status": get_status(expiration_date),
            "Compliance": get_compliance(expiration_date),
            "Reminder (Days Before)": int(reminder_days),
            "Last Notified": None,
            "Notes": notes.strip(),
            "Days Until Expiration": compute_days_left(expiration_date),
        }
        st.session_state.records = pd.concat([st.session_state.records, pd.DataFrame([new_row])], ignore_index=True)
        st.success(f"Record added for {employee_name}.")

st.divider()

# ---------------------------
# Edit existing records
# ---------------------------
st.subheader("🛠️ Quick Status Update")
record_options = [
    f"{r['Employee ID']} | {r['Employee Name']} | {r['Credential Type']}"
    for _, r in st.session_state.records.iterrows()
]
if record_options:
    selected = st.selectbox("Select a record to update", record_options)
    selected_idx = record_options.index(selected)
    selected_row = st.session_state.records.iloc[selected_idx]

    colu1, colu2, colu3 = st.columns(3)
    with colu1:
        new_exp_date = st.date_input(
            "New Expiration Date",
            value=selected_row["Expiration Date"],
            key="edit_exp_date"
        )
    with colu2:
        new_reminder = st.number_input(
            "Reminder (Days Before)",
            min_value=1, max_value=365,
            value=int(selected_row["Reminder (Days Before)"]),
            key="edit_reminder"
        )
    with colu3:
        if st.button("Apply Update"):
            st.session_state.records.at[selected_idx, "Expiration Date"] = new_exp_date
            st.session_state.records.at[selected_idx, "Reminder (Days Before)"] = int(new_reminder)
            st.session_state.records.at[selected_idx, "Status"] = get_status(new_exp_date)
            st.session_state.records.at[selected_idx, "Compliance"] = get_compliance(new_exp_date)
            st.session_state.records.at[selected_idx, "Days Until Expiration"] = compute_days_left(new_exp_date)
            st.success("Record updated successfully.")
else:
    st.info("No records available to update yet.")

st.caption("Built with Streamlit for healthcare compliance operations.")
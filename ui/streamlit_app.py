"""Streamlit UI for the Mini Ticket Tracker."""

from datetime import UTC, datetime
import os

from dotenv import load_dotenv
import httpx
import streamlit as st

load_dotenv()

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")
PRIORITY_OPTIONS = ["low", "medium", "high"]
STATUS_OPTIONS = ["open", "in_progress", "done"]


def format_timestamp(raw_ts: str) -> str:
    """Format an ISO-8601 UTC timestamp for display."""
    try:
        dt = datetime.fromisoformat(raw_ts)
        if dt.tzinfo is not None:
            dt = dt.astimezone(UTC)
        return dt.strftime("%Y-%m-%d %H:%M UTC")
    except ValueError:
        return raw_ts


st.set_page_config(page_title="Mini Ticket Tracker", layout="centered")
st.title("Mini Ticket Tracker")

# 1. Form to create a new ticket via POST /tickets
with st.form("create_ticket", clear_on_submit=True):
    st.subheader("New Ticket")
    title = st.text_input("Title", placeholder="Add PATCH endpoint for ticket status")
    description = st.text_area("Description", placeholder="Optional context")
    priority = st.selectbox("Priority", options=PRIORITY_OPTIONS, index=1)
    submitted = st.form_submit_button("Create Ticket")

    if submitted:
        try:
            resp = httpx.post(
                f"{API_URL}/tickets",
                json={"title": title, "description": description, "priority": priority},
                timeout=5.0,
            )
            if resp.status_code == 201:
                st.success("Ticket created.")
            else:
                st.error(f"Error ({resp.status_code}): {resp.text}")
        except httpx.HTTPError as exc:
            st.error(f"API request failed: {exc}")

# 2. Filters + Fetch tickets via GET /tickets
st.subheader("All Tickets")
filter_col1, filter_col2 = st.columns(2)
with filter_col1:
    selected_priority = st.selectbox(
        "Filter by Priority",
        options=["all", *PRIORITY_OPTIONS],
        index=0,
    )
with filter_col2:
    selected_status = st.selectbox(
        "Filter by Status",
        options=["all", *STATUS_OPTIONS],
        index=0,
    )

query_params: dict[str, str] = {}
if selected_priority != "all":
    query_params["priority"] = selected_priority
if selected_status != "all":
    query_params["status"] = selected_status

try:
    list_resp = httpx.get(f"{API_URL}/tickets", params=query_params, timeout=5.0)
    list_resp.raise_for_status()
    tickets = list_resp.json()
except httpx.HTTPError as exc:
    st.warning(f"Could not load tickets from {API_URL}: {exc}")
    tickets = []

# 3. Render tickets with inline status/priority controls and delete button
if not tickets:
    st.info("No tickets match the current filters.")
else:
    for ticket in tickets:
        with st.container(border=True):
            info_col, status_col, action_col = st.columns([3, 1.5, 1])
            with info_col:
                st.markdown(
                    f"**#{ticket['id']} {ticket['title']}** | "
                    f"priority: `{ticket['priority']}` | status: `{ticket['status']}`"
                )
                if ticket["description"]:
                    st.caption(ticket["description"])
                st.caption(f"Created: {format_timestamp(ticket['created_at'])}")

            with status_col:
                new_status = st.selectbox(
                    "Status",
                    options=STATUS_OPTIONS,
                    index=STATUS_OPTIONS.index(ticket["status"]),
                    key=f"status_{ticket['id']}",
                )
                if new_status != ticket["status"]:
                    try:
                        patch_resp = httpx.patch(
                            f"{API_URL}/tickets/{ticket['id']}",
                            json={"status": new_status},
                            timeout=5.0,
                        )
                        if patch_resp.status_code == 200:
                            st.rerun()
                        else:
                            st.error(f"Update failed ({patch_resp.status_code}): {patch_resp.text}")
                    except httpx.HTTPError as exc:
                        st.error(f"API request failed: {exc}")

            with action_col:
                st.write("")
                if st.button("Delete", key=f"delete_{ticket['id']}", use_container_width=True):
                    try:
                        del_resp = httpx.delete(
                            f"{API_URL}/tickets/{ticket['id']}",
                            timeout=5.0,
                        )
                        if del_resp.status_code == 204:
                            st.rerun()
                        else:
                            st.error(f"Delete failed ({del_resp.status_code}): {del_resp.text}")
                    except httpx.HTTPError as exc:
                        st.error(f"API request failed: {exc}")

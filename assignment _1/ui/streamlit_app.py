"""Streamlit UI for the Mini Ticket Tracker."""

from datetime import datetime
import os
from typing import Any

from dotenv import load_dotenv
import httpx
import streamlit as st

# Load `.env` variables (like API_URL) before calling `os.getenv(...)`.
load_dotenv()

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")
PRIORITY_OPTIONS = ["low", "medium", "high"]
STATUS_OPTIONS = ["open", "in_progress", "done"]


def format_timestamp(iso_timestamp: str) -> str:
    """Format an ISO-8601 timestamp string into a readable UTC display string."""
    try:
        parsed = datetime.fromisoformat(iso_timestamp)
        return parsed.strftime("%Y-%m-%d %H:%M UTC")
    except ValueError:
        return iso_timestamp


def format_api_error(resp: httpx.Response) -> str:
    """Extract a concise error message from a FastAPI error response."""
    try:
        body = resp.json()
    except ValueError:
        return f"Error ({resp.status_code}): {resp.text}"

    detail = body.get("detail")
    if isinstance(detail, list) and detail:
        messages = [item.get("msg", str(item)) for item in detail if isinstance(item, dict)]
        if messages:
            return f"Validation error ({resp.status_code}): {'; '.join(messages)}"
    if isinstance(detail, str):
        return f"Error ({resp.status_code}): {detail}"
    return f"Error ({resp.status_code}): {resp.text}"


def fetch_tickets(
    priority: str | None = None,
    status: str | None = None,
) -> list[dict[str, Any]]:
    """Fetch tickets from the FastAPI backend with optional filters."""
    params: dict[str, str] = {}
    if priority:
        params["priority"] = priority
    if status:
        params["status"] = status

    resp = httpx.get(f"{API_URL}/tickets", params=params, timeout=5.0)
    resp.raise_for_status()
    return resp.json()


def main() -> None:
    """Render the Mini Ticket Tracker Streamlit application."""
    st.set_page_config(page_title="Mini Ticket Tracker", layout="centered")
    st.title("Mini Ticket Tracker")
    st.caption(f"Connected to FastAPI backend at `{API_URL}`")

    # 1. Form to create a new ticket via POST /tickets
    with st.form("create_ticket"):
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
                    st.error(format_api_error(resp))
            except httpx.HTTPError as exc:
                st.error(f"API request failed: {exc}")

    # 2. Filter controls + fetch tickets via GET /tickets
    st.subheader("All Tickets")
    filter_col1, filter_col2 = st.columns(2)
    with filter_col1:
        selected_priority = st.selectbox(
            "Filter by priority",
            options=["all", *PRIORITY_OPTIONS],
            index=0,
        )
    with filter_col2:
        selected_status = st.selectbox(
            "Filter by status",
            options=["all", *STATUS_OPTIONS],
            index=0,
        )

    priority_param = None if selected_priority == "all" else selected_priority
    status_param = None if selected_status == "all" else selected_status

    try:
        tickets = fetch_tickets(priority=priority_param, status=status_param)
    except httpx.HTTPError as exc:
        st.warning(f"Could not load tickets from {API_URL}: {exc}")
        tickets = []

    if not tickets:
        st.info("No matching tickets found.")
        return

    # 3. Summary table with formatted created_at timestamps
    table_rows = [
        {
            "ID": ticket["id"],
            "Title": ticket["title"],
            "Priority": ticket["priority"],
            "Status": ticket["status"],
            "Created": format_timestamp(ticket["created_at"]),
        }
        for ticket in tickets
    ]
    st.dataframe(table_rows, hide_index=True)

    # 4. Interactive controls to update status/priority or delete each ticket
    st.subheader("Manage Tickets")
    for ticket in tickets:
        ticket_id = ticket["id"]
        with st.container(border=True):
            st.markdown(
                f"**#{ticket_id} {ticket['title']}**  \n"
                f"Priority: `{ticket['priority']}` | Status: `{ticket['status']}` | "
                f"Created: `{format_timestamp(ticket['created_at'])}`"
            )
            if ticket["description"]:
                st.caption(ticket["description"])

            ctrl_col1, ctrl_col2, ctrl_col3, ctrl_col4 = st.columns([2, 2, 1.2, 1.2])
            with ctrl_col1:
                new_status = st.selectbox(
                    "Status",
                    options=STATUS_OPTIONS,
                    index=STATUS_OPTIONS.index(ticket["status"]),
                    key=f"status_{ticket_id}",
                )
            with ctrl_col2:
                new_priority = st.selectbox(
                    "Priority",
                    options=PRIORITY_OPTIONS,
                    index=PRIORITY_OPTIONS.index(ticket["priority"]),
                    key=f"priority_{ticket_id}",
                )
            with ctrl_col3:
                st.write("")
                st.write("")
                update_clicked = st.button("Update", key=f"update_{ticket_id}")
            with ctrl_col4:
                st.write("")
                st.write("")
                delete_clicked = st.button("Delete", key=f"delete_{ticket_id}")

            if update_clicked:
                try:
                    patch_resp = httpx.patch(
                        f"{API_URL}/tickets/{ticket_id}",
                        json={"status": new_status, "priority": new_priority},
                        timeout=5.0,
                    )
                    if patch_resp.status_code == 200:
                        st.rerun()
                    else:
                        st.error(format_api_error(patch_resp))
                except httpx.HTTPError as exc:
                    st.error(f"Update request failed: {exc}")

            if delete_clicked:
                try:
                    delete_resp = httpx.delete(
                        f"{API_URL}/tickets/{ticket_id}",
                        timeout=5.0,
                    )
                    if delete_resp.status_code == 204:
                        st.rerun()
                    else:
                        st.error(format_api_error(delete_resp))
                except httpx.HTTPError as exc:
                    st.error(f"Delete request failed: {exc}")


if __name__ == "__main__":
    main()

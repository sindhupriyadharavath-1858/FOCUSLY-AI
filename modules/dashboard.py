import streamlit as st
import pandas as pd
import plotly.express as px

from database import db


def get_dashboard_data(user_id):
    """Collect dashboard statistics."""

    sessions = db.sessions(user_id, days=30)
    distractions = db.distractions(user_id, days=30)
    subjects = db.subjects(user_id)
    tasks = db.tasks(user_id)

    total_minutes = sum(
        session["duration"] for session in sessions
    )

    total_hours = total_minutes / 60

    total_sessions = len(sessions)

    average_focus = (
        sum(session["focus_rating"] for session in sessions)
        / total_sessions
        if total_sessions else 0
    )

    distraction_minutes = sum(
        item["minutes"] for item in distractions
    )

    completed_tasks = sum(
        1 for task in tasks if task["completed"]
    )

    return {
        "total_hours": round(total_hours, 2),
        "total_sessions": total_sessions,
        "average_focus": round(average_focus, 1),
        "distraction_minutes": distraction_minutes,
        "subject_count": len(subjects),
        "completed_tasks": completed_tasks,
        "sessions": sessions,
        "distractions": distractions,
        "subjects": subjects,
        "tasks": tasks
    }


def show_dashboard(user_id):
    """Display the FOCUSLY AI dashboard."""

    data = get_dashboard_data(user_id)

    st.subheader("Your Productivity Overview")
    st.caption("Your study performance over the last 30 days.")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Study Hours",
        f"{data['total_hours']} hrs"
    )

    col2.metric(
        "Study Sessions",
        data["total_sessions"]
    )

    col3.metric(
        "Focus Score",
        f"{data['average_focus']}/5"
    )

    col4.metric(
        "Distraction Time",
        f"{data['distraction_minutes']} min"
    )

    st.divider()

    left, right = st.columns(2)

    with left:
        st.subheader("Study Activity")

        if data["sessions"]:
            df = pd.DataFrame([
                {
                    "Date": session["started_at"][:10],
                    "Minutes": session["duration"]
                }
                for session in data["sessions"]
            ])

            daily = (
                df.groupby("Date", as_index=False)["Minutes"]
                .sum()
            )

            fig = px.bar(
                daily,
                x="Date",
                y="Minutes",
                title="Daily Study Time",
                template="plotly_dark"
            )

            st.plotly_chart(fig, use_container_width=True)

        else:
            st.info("Start studying to see your activity.")

    with right:
        st.subheader("Distraction Overview")

        if data["distractions"]:
            df = pd.DataFrame([
                {
                    "Reason": item["reason_category"],
                    "Minutes": item["minutes"]
                }
                for item in data["distractions"]
            ])

            chart_data = (
                df.groupby("Reason", as_index=False)["Minutes"]
                .sum()
            )

            fig = px.pie(
                chart_data,
                names="Reason",
                values="Minutes",
                hole=0.55,
                template="plotly_dark"
            )

            st.plotly_chart(fig, use_container_width=True)

        else:
            st.info("No distractions recorded yet.")

    st.divider()

    st.subheader("Quick Statistics")

    a, b, c = st.columns(3)

    a.metric("Subjects", data["subject_count"])
    b.metric("Completed Tasks", data["completed_tasks"])
    c.metric("Focus Rating", f"{data['average_focus']}/5")

    st.subheader("Recent Study Sessions")

    if data["sessions"]:
        recent = data["sessions"][-5:]

        recent_df = pd.DataFrame([
            {
                "Date": item["started_at"],
                "Duration (min)": item["duration"],
                "Focus Rating": item["focus_rating"],
                "Notes": item["notes"]
            }
            for item in recent
        ])

        st.dataframe(
            recent_df,
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("No study sessions available.")
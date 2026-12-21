
import streamlit as st
import pandas as pd
import plotly.express as px

from database import db


def get_analytics_data(user_id, days=30):
    """Collect study analytics data."""

    sessions = db.sessions(user_id, days=days)
    distractions = db.distractions(user_id, days=days)
    subjects = db.subjects(user_id)

    total_minutes = sum(
        session["duration"] for session in sessions
    )

    total_sessions = len(sessions)

    average_focus = (
        sum(session["focus_rating"] for session in sessions)
        / total_sessions
        if total_sessions else 0
    )

    total_distraction_minutes = sum(
        item["minutes"] for item in distractions
    )

    return {
        "sessions": sessions,
        "distractions": distractions,
        "subjects": subjects,
        "total_minutes": total_minutes,
        "total_hours": round(total_minutes / 60, 2),
        "total_sessions": total_sessions,
        "average_focus": round(average_focus, 2),
        "distraction_minutes": total_distraction_minutes
    }


def create_session_dataframe(sessions):
    """Convert study sessions into a DataFrame."""

    if not sessions:
        return pd.DataFrame()

    records = []

    for session in sessions:
        records.append({
            "Date": str(session["started_at"])[:10],
            "Duration": session["duration"],
            "Focus Rating": session["focus_rating"],
            "Subject ID": session["subject_id"],
            "Notes": session["notes"]
        })

    return pd.DataFrame(records)


def get_subject_performance(sessions, subjects):
    """Calculate subject-wise study performance."""

    if not sessions:
        return pd.DataFrame()

    subject_names = {
        subject["id"]: subject["name"]
        for subject in subjects
    }

    records = []

    for session in sessions:

        subject_id = session["subject_id"]

        subject_name = subject_names.get(
            subject_id,
            "Unknown Subject"
        )

        records.append({
            "Subject": subject_name,
            "Study Minutes": session["duration"],
            "Focus Rating": session["focus_rating"]
        })

    df = pd.DataFrame(records)

    result = (
        df.groupby("Subject", as_index=False)
        .agg({
            "Study Minutes": "sum",
            "Focus Rating": "mean"
        })
    )

    result["Study Hours"] = (
        result["Study Minutes"] / 60
    ).round(2)

    result["Focus Rating"] = (
        result["Focus Rating"].round(2)
    )

    return result


def get_daily_productivity(sessions):
    """Calculate daily study productivity."""

    if not sessions:
        return pd.DataFrame()

    df = create_session_dataframe(sessions)

    daily = (
        df.groupby("Date", as_index=False)
        .agg({
            "Duration": "sum",
            "Focus Rating": "mean"
        })
    )

    daily["Study Hours"] = (
        daily["Duration"] / 60
    ).round(2)

    return daily


def get_productivity_insights(data):
    """Generate rule-based productivity insights."""

    insights = []

    if data["total_sessions"] == 0:
        return [
            "Start recording study sessions to discover "
            "your productivity patterns."
        ]

    if data["average_focus"] >= 4:
        insights.append(
            "Excellent focus! Your average focus rating is high."
        )

    elif data["average_focus"] >= 3:
        insights.append(
            "Your focus is moderate. Try reducing distractions."
        )

    else:
        insights.append(
            "Your focus needs improvement. Try shorter study sessions."
        )

    if data["distraction_minutes"] > data["total_minutes"]:
        insights.append(
            "Your recorded distraction time is higher than "
            "your study time. Consider using focus mode."
        )

    elif data["distraction_minutes"] > 0:
        insights.append(
            "Track the reasons behind distractions "
            "to identify improvement areas."
        )

    if data["total_minutes"] >= 600:
        insights.append(
            "Great consistency! You have studied for "
            "10 or more hours during this period."
        )

    else:
        insights.append(
            "Set a realistic daily study target "
            "and gradually improve your study time."
        )

    return insights


def show_analytics(user_id):
    """Display the analytics dashboard."""

    st.subheader("Productivity Analytics")

    st.caption(
        "Explore your study patterns and understand "
        "how effectively you use your time."
    )

    selected_period = st.selectbox(
        "Select Analysis Period",
        options=[7, 14, 30, 60, 90],
        index=2,
        format_func=lambda x: f"Last {x} days"
    )

    data = get_analytics_data(
        user_id,
        days=selected_period
    )

    # ==================================
    # OVERALL PERFORMANCE
    # ==================================

    st.markdown("### Overall Performance")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Study Hours",
        f"{data['total_hours']} hrs"
    )

    col2.metric(
        "Sessions",
        data["total_sessions"]
    )

    col3.metric(
        "Average Focus",
        f"{data['average_focus']}/5"
    )

    col4.metric(
        "Distraction Time",
        f"{data['distraction_minutes']} min"
    )

    st.divider()

    if not data["sessions"]:

        st.info(
            "No study data available for this period. "
            "Complete some study sessions to view analytics."
        )

        return

    # ==================================
    # DATA PREPARATION
    # ==================================

    session_df = create_session_dataframe(
        data["sessions"]
    )

    daily_df = get_daily_productivity(
        data["sessions"]
    )

    subject_df = get_subject_performance(
        data["sessions"],
        data["subjects"]
    )

    # ==================================
    # DAILY PRODUCTIVITY
    # ==================================

    st.markdown("### Daily Study Trends")

    fig = px.line(
        daily_df,
        x="Date",
        y="Study Hours",
        markers=True,
        title="Daily Study Hours",
        template="plotly_dark"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    # ==================================
    # SUBJECT-WISE ANALYSIS
    # ==================================

    st.markdown("### Subject-wise Focus Analysis")

    if not subject_df.empty:

        col1, col2 = st.columns(2)

        with col1:

            fig = px.bar(
                subject_df,
                x="Subject",
                y="Study Hours",
                title="Study Hours by Subject",
                template="plotly_dark"
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

        with col2:

            fig = px.bar(
                subject_df,
                x="Subject",
                y="Focus Rating",
                title="Average Focus by Subject",
                template="plotly_dark"
            )

            fig.update_yaxes(range=[0, 5])

            st.plotly_chart(
                fig,
                use_container_width=True
            )

        st.dataframe(
            subject_df,
            use_container_width=True,
            hide_index=True
        )

    # ==================================
    # FOCUS RATING ANALYSIS
    # ==================================

    st.divider()

    st.markdown("### Focus Rating Distribution")

    focus_counts = (
        session_df["Focus Rating"]
        .value_counts()
        .sort_index()
        .reset_index()
    )

    focus_counts.columns = [
        "Focus Rating",
        "Sessions"
    ]

    fig = px.bar(
        focus_counts,
        x="Focus Rating",
        y="Sessions",
        title="Focus Ratings Across Sessions",
        template="plotly_dark"
    )

    fig.update_xaxes(dtick=1)

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    # ==================================
    # PRODUCTIVITY INSIGHTS
    # ==================================

    st.divider()

    st.markdown("### Your Productivity Insights")

    insights = get_productivity_insights(data)

    for insight in insights:
        st.info(insight)

    # ==================================
    # DOWNLOAD REPORT
    # ==================================

    csv_data = session_df.to_csv(
        index=False
    ).encode("utf-8")

    st.download_button(
        "Download Study Analytics",
        data=csv_data,
        file_name="focusly_study_analytics.csv",
        mime="text/csv"
    )

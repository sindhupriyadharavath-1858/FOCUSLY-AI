
import streamlit as st
import pandas as pd
from datetime import datetime
from io import BytesIO

from database import db


def collect_report_data(user_id, days=30):
    """Collect data required for the productivity report."""

    sessions = db.sessions(user_id, days=days)
    distractions = db.distractions(user_id, days=days)
    subjects = db.subjects(user_id)
    tasks = db.tasks(user_id)

    total_minutes = sum(
        item["duration"] for item in sessions
    )

    average_focus = (
        sum(item["focus_rating"] for item in sessions)
        / len(sessions)
        if sessions else 0
    )

    distraction_minutes = sum(
        item["minutes"] for item in distractions
    )

    completed_tasks = sum(
        1 for task in tasks if task["completed"]
    )

    pending_tasks = sum(
        1 for task in tasks if not task["completed"]
    )

    return {
        "sessions": sessions,
        "distractions": distractions,
        "subjects": subjects,
        "tasks": tasks,
        "total_minutes": total_minutes,
        "total_hours": round(total_minutes / 60, 2),
        "total_sessions": len(sessions),
        "average_focus": round(average_focus, 2),
        "distraction_minutes": distraction_minutes,
        "completed_tasks": completed_tasks,
        "pending_tasks": pending_tasks
    }


def create_session_report(data):
    """Create study session report DataFrame."""

    records = []

    subject_names = {
        subject["id"]: subject["name"]
        for subject in data["subjects"]
    }

    for session in data["sessions"]:

        records.append({
            "Date": session["started_at"],
            "Subject": subject_names.get(
                session["subject_id"],
                "Unknown Subject"
            ),
            "Duration (Minutes)": session["duration"],
            "Focus Rating": session["focus_rating"],
            "Notes": session["notes"]
        })

    return pd.DataFrame(records)


def create_distraction_report(data):
    """Create distraction report DataFrame."""

    records = []

    for item in data["distractions"]:

        records.append({
            "Distraction": item["label"],
            "Category": item["reason_category"],
            "Time Lost (Minutes)": item["minutes"],
            "Intensity": item["intensity"],
            "Notes": item["notes"]
        })

    return pd.DataFrame(records)


def create_subject_report(data):
    """Create subject-wise report."""

    subject_names = {
        subject["id"]: subject["name"]
        for subject in data["subjects"]
    }

    subject_totals = {}

    for session in data["sessions"]:

        subject_name = subject_names.get(
            session["subject_id"],
            "Unknown Subject"
        )

        if subject_name not in subject_totals:
            subject_totals[subject_name] = {
                "Study Minutes": 0,
                "Sessions": 0,
                "Focus Total": 0
            }

        subject_totals[subject_name]["Study Minutes"] += (
            session["duration"]
        )

        subject_totals[subject_name]["Sessions"] += 1

        subject_totals[subject_name]["Focus Total"] += (
            session["focus_rating"]
        )

    records = []

    for subject, values in subject_totals.items():

        average_focus = (
            values["Focus Total"] / values["Sessions"]
        )

        records.append({
            "Subject": subject,
            "Study Hours": round(
                values["Study Minutes"] / 60, 2
            ),
            "Sessions": values["Sessions"],
            "Average Focus": round(average_focus, 2)
        })

    return pd.DataFrame(records)


def generate_pdf_report(data, username, days=30):
    """Generate a printable PDF productivity report."""

    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.platypus import (
            SimpleDocTemplate,
            Paragraph,
            Spacer,
            Table,
            TableStyle
        )

    except ImportError:
        raise ImportError(
            "ReportLab is missing. Install it using: "
            "pip install reportlab"
        )

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=40,
        leftMargin=40,
        topMargin=40,
        bottomMargin=40
    )

    styles = getSampleStyleSheet()

    story = []

    story.append(
        Paragraph(
            "FOCUSLY AI",
            styles["Title"]
        )
    )

    story.append(
        Paragraph(
            "Student Productivity Report",
            styles["Heading2"]
        )
    )

    story.append(Spacer(1, 12))

    story.append(
        Paragraph(
            f"Student: {username}",
            styles["Normal"]
        )
    )

    story.append(
        Paragraph(
            f"Report Period: Last {days} Days",
            styles["Normal"]
        )
    )

    story.append(
        Paragraph(
            f"Generated: {datetime.now().strftime('%d-%m-%Y %H:%M')}",
            styles["Normal"]
        )
    )

    story.append(Spacer(1, 20))

    summary = [
        ["Productivity Metric", "Value"],
        ["Total Study Hours", str(data["total_hours"])],
        ["Total Study Sessions", str(data["total_sessions"])],
        ["Average Focus Rating", f"{data['average_focus']}/5"],
        ["Distraction Time", f"{data['distraction_minutes']} min"],
        ["Completed Tasks", str(data["completed_tasks"])],
        ["Pending Tasks", str(data["pending_tasks"])]
    ]

    table = Table(
        summary,
        colWidths=[250, 200]
    )

    table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#54152F")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("PADDING", (0, 0), (-1, -1), 8),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold")
        ])
    )

    story.append(table)

    story.append(Spacer(1, 20))

    story.append(
        Paragraph(
            "Subject-wise Performance",
            styles["Heading2"]
        )
    )

    subject_df = create_subject_report(data)

    subject_table_data = [
        ["Subject", "Hours", "Sessions", "Focus"]
    ]

    for _, row in subject_df.iterrows():

        subject_table_data.append([
            str(row["Subject"]),
            str(row["Study Hours"]),
            str(row["Sessions"]),
            str(row["Average Focus"])
        ])

    if len(subject_table_data) == 1:
        subject_table_data.append(
            ["No data", "-", "-", "-"]
        )

    subject_table = Table(
        subject_table_data,
        repeatRows=1
    )

    subject_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#54152F")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("PADDING", (0, 0), (-1, -1), 7)
        ])
    )

    story.append(subject_table)

    story.append(Spacer(1, 20))

    story.append(
        Paragraph(
            "Report generated by FOCUSLY AI.",
            styles["Italic"]
        )
    )

    document.build(story)

    buffer.seek(0)

    return buffer.getvalue()


def show_reports(user_id, username="Student"):
    """Display reports and download options."""

    st.subheader("Productivity Reports")

    st.caption(
        "Review your study performance and download "
        "your productivity reports."
    )

    selected_period = st.selectbox(
        "Select Report Period",
        [7, 14, 30, 60, 90],
        index=2,
        format_func=lambda x: f"Last {x} Days"
    )

    data = collect_report_data(
        user_id,
        days=selected_period
    )

    # ==================================
    # SUMMARY
    # ==================================

    st.markdown("### Productivity Summary")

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
        "Focus Rating",
        f"{data['average_focus']}/5"
    )

    col4.metric(
        "Distraction Time",
        f"{data['distraction_minutes']} min"
    )

    st.divider()

    # ==================================
    # SUBJECT REPORT
    # ==================================

    st.markdown("### Subject-wise Performance")

    subject_df = create_subject_report(data)

    if not subject_df.empty:

        st.dataframe(
            subject_df,
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info("No subject study data available.")

    # ==================================
    # STUDY SESSION REPORT
    # ==================================

    st.markdown("### Study Session History")

    session_df = create_session_report(data)

    if not session_df.empty:

        st.dataframe(
            session_df,
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info("No study sessions recorded.")

    # ==================================
    # DISTRACTION REPORT
    # ==================================

    st.markdown("### Distraction History")

    distraction_df = create_distraction_report(data)

    if not distraction_df.empty:

        st.dataframe(
            distraction_df,
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info("No distractions recorded.")

    # ==================================
    # DOWNLOAD CSV
    # ==================================

    st.divider()

    st.markdown("### Download Your Reports")

    col1, col2, col3 = st.columns(3)

    with col1:

        session_csv = session_df.to_csv(
            index=False
        ).encode("utf-8")

        st.download_button(
            "Study Report CSV",
            data=session_csv,
            file_name="focusly_study_report.csv",
            mime="text/csv",
            use_container_width=True
        )

    with col2:

        subject_csv = subject_df.to_csv(
            index=False
        ).encode("utf-8")

        st.download_button(
            "Subject Report CSV",
            data=subject_csv,
            file_name="focusly_subject_report.csv",
            mime="text/csv",
            use_container_width=True
        )

    with col3:

        distraction_csv = distraction_df.to_csv(
            index=False
        ).encode("utf-8")

        st.download_button(
            "Distraction Report CSV",
            data=distraction_csv,
            file_name="focusly_distraction_report.csv",
            mime="text/csv",
            use_container_width=True
        )

    # ==================================
    # DOWNLOAD PDF
    # ==================================

    st.markdown("### Printable PDF Report")

    try:

        pdf_data = generate_pdf_report(
            data,
            username,
            selected_period
        )

        st.download_button(
            "Download Productivity PDF",
            data=pdf_data,
            file_name="focusly_productivity_report.pdf",
            mime="application/pdf",
            type="primary",
            use_container_width=True
        )

    except ImportError as error:

        st.warning(str(error))

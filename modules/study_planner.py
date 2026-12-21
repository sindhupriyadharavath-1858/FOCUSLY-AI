
import streamlit as st
import pandas as pd
from datetime import date, datetime, timedelta
from database import db


def parse_exam_date(value):
    """Convert an exam date into a Python date."""
    if not value:
        return None

    try:
        if isinstance(value, date):
            return value

        return datetime.strptime(str(value)[:10], "%Y-%m-%d").date()

    except (ValueError, TypeError):
        return None


def generate_study_plan(user_id, available_minutes=180, days=7):
    """Generate a study plan based on subjects and study activity."""

    subjects = db.subjects(user_id)
    sessions = db.sessions(user_id, days=30)
    tasks = db.tasks(user_id)

    if not subjects:
        return []

    subject_data = []

    for subject in subjects:
        subject_id = subject["id"]
        subject_name = subject["name"]
        target_hours = subject["target_hours"] or 5
        exam_date = parse_exam_date(subject["exam_date"])

        studied_minutes = sum(
            session["duration"] or 0
            for session in sessions
            if session["subject_id"] == subject_id
        )

        target_minutes = float(target_hours) * 60
        remaining_minutes = max(target_minutes - studied_minutes, 0)

        # Higher priority for subjects with closer exams.
        exam_priority = 1

        if exam_date:
            days_left = (exam_date - date.today()).days

            if days_left < 0:
                exam_priority = 1
            elif days_left <= 7:
                exam_priority = 3
            elif days_left <= 30:
                exam_priority = 2

        subject_data.append({
            "id": subject_id,
            "name": subject_name,
            "remaining": remaining_minutes,
            "exam_priority": exam_priority,
            "exam_date": exam_date
        })

    # Sort subjects by exam urgency and remaining study requirement.
    subject_data.sort(
        key=lambda x: (
            -x["exam_priority"],
            -x["remaining"]
        )
    )

    pending_tasks = [
        task for task in tasks
        if not task["completed"]
    ]

    plan = []
    start_day = date.today()

    for day_number in range(days):

        current_day = start_day + timedelta(days=day_number)
        daily_remaining = available_minutes

        if not subject_data:
            break

        subject_index = day_number % len(subject_data)

        # Rotate subjects across the week.
        ordered_subjects = (
            subject_data[subject_index:] +
            subject_data[:subject_index]
        )

        for subject in ordered_subjects:

            if daily_remaining <= 0:
                break

            if subject["remaining"] <= 0:
                continue

            allocated = min(
                60,
                daily_remaining,
                subject["remaining"]
            )

            if allocated <= 0:
                continue

            plan.append({
                "Date": current_day.strftime("%d %b %Y"),
                "Day": current_day.strftime("%A"),
                "Subject": subject["name"],
                "Duration": f"{int(allocated)} min",
                "Priority": (
                    "High"
                    if subject["exam_priority"] == 3
                    else "Medium"
                    if subject["exam_priority"] == 2
                    else "Normal"
                )
            })

            subject["remaining"] -= allocated
            daily_remaining -= allocated

    return plan


def show_study_planner(user_id):

    st.markdown(
        """
        <div class="section-heading">
            <div class="section-eyebrow">INTELLIGENT PLANNING</div>
            <h1>Smart Study Planner</h1>
            <p>Turn your academic goals into a focused study routine.</p>
        </div>
        """,
        unsafe_allow_html=True
    )

    subjects = db.subjects(user_id)

    if not subjects:
        st.warning(
            "Add your subjects first to generate a personalised study plan."
        )
        return

    st.markdown("### Configure your study schedule")

    col1, col2 = st.columns(2)

    with col1:
        daily_minutes = st.slider(
            "Available study time per day",
            min_value=30,
            max_value=600,
            value=180,
            step=30
        )

    with col2:
        planning_days = st.selectbox(
            "Planning period",
            [7, 14, 21, 30],
            index=0,
            format_func=lambda x: f"{x} Days"
        )

    st.markdown("---")

    if st.button(
        "Generate My Smart Study Plan",
        use_container_width=True,
        type="primary"
    ):

        with st.spinner("Analysing your subjects and study patterns..."):

            plan = generate_study_plan(
                user_id,
                available_minutes=daily_minutes,
                days=planning_days
            )

            st.session_state["generated_study_plan"] = plan

    plan = st.session_state.get("generated_study_plan", [])

    if plan:

        st.markdown("### Your personalised study schedule")

        dataframe = pd.DataFrame(plan)

        st.dataframe(
            dataframe,
            use_container_width=True,
            hide_index=True
        )

        total_minutes = len(plan) * 0

        for item in plan:
            total_minutes += int(
                item["Duration"].replace(" min", "")
            )

        metric1, metric2, metric3 = st.columns(3)

        metric1.metric(
            "Study Sessions",
            len(plan)
        )

        metric2.metric(
            "Total Study Hours",
            f"{total_minutes / 60:.1f} hrs"
        )

        metric3.metric(
            "Planning Period",
            f"{planning_days} days"
        )

        csv_data = dataframe.to_csv(index=False).encode("utf-8")

        st.download_button(
            "Download Study Plan",
            data=csv_data,
            file_name="focusly_study_plan.csv",
            mime="text/csv",
            use_container_width=True
        )

    else:

        st.info(
            "Configure your available study time and click "
            "'Generate My Smart Study Plan'."
        )

    st.markdown("---")

    st.markdown("### Planning tips")

    tips = [
        "Study difficult subjects when your energy is highest.",
        "Take short breaks between focused study sessions.",
        "Prioritise subjects with approaching examination dates.",
        "Review your progress at the end of each day."
    ]

    for tip in tips:
        st.markdown(f"- {tip}")

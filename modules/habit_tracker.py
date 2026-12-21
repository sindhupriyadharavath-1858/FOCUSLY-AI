
import streamlit as st
import pandas as pd
from datetime import date, timedelta
from database import db


DAILY_HABITS = [
    "Completed planned study session",
    "Revised previous topics",
    "Practised questions",
    "Avoided unnecessary distractions",
    "Completed daily study goal",
    "Prepared for tomorrow"
]


def get_habit_history(user_id, days=60):

    records = db.habit_rows(user_id, days=days)

    history = []

    for record in records:

        completed = bool(record["completed"])

        history.append({
            "Date": str(record["day"])[:10],
            "Completed": completed
        })

    return history


def calculate_habit_streak(history):

    completed_dates = {
        record["Date"]
        for record in history
        if record["Completed"]
    }

    streak = 0
    current_day = date.today()

    # Allow today to be incomplete while preserving yesterday's streak.
    if current_day.isoformat() not in completed_dates:
        current_day -= timedelta(days=1)

    while current_day.isoformat() in completed_dates:

        streak += 1
        current_day -= timedelta(days=1)

    return streak


def get_habit_statistics(user_id):

    history = get_habit_history(user_id)

    total_days = len(history)

    completed_days = sum(
        1 for record in history
        if record["Completed"]
    )

    completion_rate = (
        (completed_days / total_days) * 100
        if total_days else 0
    )

    streak = calculate_habit_streak(history)

    return {
        "total_days": total_days,
        "completed_days": completed_days,
        "completion_rate": round(completion_rate),
        "streak": streak,
        "history": history
    }


def save_daily_habits(user_id, completed):

    # Store the overall daily checklist result.
    db.upsert_habit(
        user_id=user_id,
        day=date.today().isoformat(),
        completed=bool(completed)
    )


def show_habit_tracker(user_id):

    st.markdown(
        """
        <div class="section-heading">
            <div class="section-eyebrow">BUILD BETTER ROUTINES</div>
            <h1>Daily Habit Tracker</h1>
            <p>Small daily actions create extraordinary academic progress.</p>
        </div>
        """,
        unsafe_allow_html=True
    )

    today = date.today()

    st.markdown(
        f"### Today's checklist — {today.strftime('%d %B %Y')}"
    )

    completed_items = []

    for index, habit in enumerate(DAILY_HABITS):

        checked = st.checkbox(
            habit,
            key=f"daily_habit_{today.isoformat()}_{index}"
        )

        completed_items.append(checked)

    completed_count = sum(completed_items)

    progress = completed_count / len(DAILY_HABITS)

    st.progress(progress)

    st.caption(
        f"{completed_count} of {len(DAILY_HABITS)} habits completed"
    )

    if st.button(
        "Save Today's Progress",
        use_container_width=True,
        type="primary"
    ):

        save_daily_habits(
            user_id,
            completed_count == len(DAILY_HABITS)
        )

        st.success("Today's habit progress has been saved!")
        st.rerun()

    st.markdown("---")

    statistics = get_habit_statistics(user_id)

    st.markdown("### Your consistency overview")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Current Streak",
        f"{statistics['streak']} days"
    )

    col2.metric(
        "Successful Days",
        statistics["completed_days"]
    )

    col3.metric(
        "Completion Rate",
        f"{statistics['completion_rate']}%"
    )

    st.markdown("---")

    st.markdown("### 60-Day Habit History")

    history = statistics["history"]

    if history:

        dataframe = pd.DataFrame(history)

        dataframe["Completed"] = dataframe["Completed"].astype(int)

        dataframe["Date"] = pd.to_datetime(
            dataframe["Date"],
            errors="coerce"
        )

        dataframe = dataframe.dropna(subset=["Date"])

        if not dataframe.empty:

            dataframe = dataframe.sort_values("Date")

            st.bar_chart(
                dataframe.set_index("Date")["Completed"]
            )

            display_dataframe = dataframe.copy()

            display_dataframe["Completed"] = (
                display_dataframe["Completed"]
                .map({1: "Yes", 0: "No"})
            )

            display_dataframe["Date"] = (
                display_dataframe["Date"].dt.strftime("%d %b %Y")
            )

            st.dataframe(
                display_dataframe,
                use_container_width=True,
                hide_index=True
            )

    else:

        st.info(
            "Your habit history will appear here after saving "
            "your daily progress."
        )

    st.markdown("---")

    st.markdown("### Consistency reminder")

    if statistics["streak"] >= 7:

        st.success(
            "Amazing consistency! Keep protecting your study routine."
        )

    elif statistics["streak"] >= 3:

        st.info(
            "You're building momentum. Keep going!"
        )

    else:

        st.info(
            "Start with one completed day. Consistency grows "
            "one day at a time."
        )

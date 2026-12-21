
import streamlit as st
import pandas as pd

from database import db


def calculate_productivity_score(user_id):
    """Calculate productivity score from study records."""

    sessions = db.sessions(user_id, days=30)
    distractions = db.distractions(user_id, days=30)

    if not sessions:
        return 0

    total_minutes = sum(
        session["duration"] for session in sessions
    )

    average_focus = sum(
        session["focus_rating"] for session in sessions
    ) / len(sessions)

    distraction_minutes = sum(
        item["minutes"] for item in distractions
    )

    # Focus score: maximum 60 points
    focus_score = (average_focus / 5) * 60

    # Study consistency score: maximum 25 points
    study_score = min(
        25,
        (total_minutes / 1200) * 25
    )

    # Distraction score: maximum 15 points
    total_tracked_time = total_minutes + distraction_minutes

    distraction_score = (
        max(
            0,
            15 * (
                1 - distraction_minutes / total_tracked_time
            )
        )
        if total_tracked_time > 0 else 0
    )

    score = (
        focus_score
        + study_score
        + distraction_score
    )

    return round(min(100, score))


def get_recommendations(user_id):
    """Generate personalized recommendations."""

    sessions = db.sessions(user_id, days=30)
    distractions = db.distractions(user_id, days=30)
    subjects = db.subjects(user_id)
    tasks = db.tasks(user_id)

    recommendations = []

    if not sessions:
        recommendations.append({
            "category": "Getting Started",
            "priority": "High",
            "message": (
                "You haven't recorded any study sessions yet. "
                "Start with a 25-minute Pomodoro session."
            )
        })

        return recommendations

    total_minutes = sum(
        item["duration"] for item in sessions
    )

    average_focus = sum(
        item["focus_rating"] for item in sessions
    ) / len(sessions)

    distraction_minutes = sum(
        item["minutes"] for item in distractions
    )

    # Focus recommendations
    if average_focus < 3:

        recommendations.append({
            "category": "Focus Improvement",
            "priority": "High",
            "message": (
                "Your average focus rating is below 3. "
                "Try 15-minute focused study sessions "
                "with short breaks."
            )
        })

    elif average_focus < 4:

        recommendations.append({
            "category": "Focus Improvement",
            "priority": "Medium",
            "message": (
                "Your focus is improving. "
                "Try keeping your phone away while studying."
            )
        })

    else:

        recommendations.append({
            "category": "Focus Improvement",
            "priority": "Low",
            "message": (
                "Great focus performance! Maintain your "
                "current study environment and routine."
            )
        })

    # Study time recommendations
    if total_minutes < 300:

        recommendations.append({
            "category": "Study Consistency",
            "priority": "High",
            "message": (
                "Your recorded study time is below 5 hours "
                "for the last 30 days. Set a small daily goal "
                "and increase it gradually."
            )
        })

    else:

        recommendations.append({
            "category": "Study Consistency",
            "priority": "Low",
            "message": (
                "Keep maintaining your study consistency. "
                "Review your weekly progress regularly."
            )
        })

    # Distraction recommendations
    if distraction_minutes > 0:

        recommendations.append({
            "category": "Distraction Control",
            "priority": "High" if distraction_minutes > total_minutes else "Medium",
            "message": (
                f"You recorded {distraction_minutes} minutes "
                "of distraction. Try disabling unnecessary "
                "notifications during study time."
            )
        })

    else:

        recommendations.append({
            "category": "Distraction Control",
            "priority": "Low",
            "message": (
                "No distractions have been recorded. "
                "Continue maintaining a focused environment."
            )
        })

    # Subject recommendations
    if subjects and sessions:

        subject_names = {
            subject["id"]: subject["name"]
            for subject in subjects
        }

        subject_minutes = {}

        for session in sessions:

            subject_name = subject_names.get(
                session["subject_id"],
                "Unknown Subject"
            )

            subject_minutes[subject_name] = (
                subject_minutes.get(subject_name, 0)
                + session["duration"]
            )

        least_studied = min(
            subject_minutes,
            key=subject_minutes.get
        )

        recommendations.append({
            "category": "Subject Balance",
            "priority": "Medium",
            "message": (
                f"You have spent the least recorded study time "
                f"on {least_studied}. Consider allocating "
                "additional time to this subject."
            )
        })

    # Task recommendations
    pending_tasks = [
        task for task in tasks
        if not task["completed"]
    ]

    if pending_tasks:

        recommendations.append({
            "category": "Task Management",
            "priority": "Medium",
            "message": (
                f"You have {len(pending_tasks)} pending tasks. "
                "Try completing the most urgent task first."
            )
        })

    else:

        recommendations.append({
            "category": "Task Management",
            "priority": "Low",
            "message": (
                "You have no pending tasks recorded. "
                "Keep planning your upcoming work."
            )
        })

    return recommendations


def get_daily_goal(user_id):
    """Suggest a daily study goal."""

    sessions = db.sessions(user_id, days=30)

    if not sessions:
        return 60

    total_minutes = sum(
        item["duration"] for item in sessions
    )

    average_daily_minutes = total_minutes / 30

    suggested_goal = max(
        30,
        min(480, int(average_daily_minutes * 1.2))
    )

    return suggested_goal


def show_recommendations(user_id):
    """Display the recommendations dashboard."""

    st.subheader("Smart Recommendations")

    st.caption(
        "Your personal productivity coach "
        "analyzes your study habits and suggests improvements."
    )

    # ==================================
    # PRODUCTIVITY SCORE
    # ==================================

    score = calculate_productivity_score(user_id)

    st.markdown("### Your Productivity Score")

    col1, col2 = st.columns([1, 2])

    with col1:

        st.metric(
            "Productivity Score",
            f"{score}/100"
        )

        st.progress(score / 100)

    with col2:

        if score >= 80:
            st.success(
                "Excellent! Your productivity is strong."
            )

        elif score >= 60:
            st.info(
                "Good progress! Keep improving your routine."
            )

        elif score >= 30:
            st.warning(
                "There is room for improvement. "
                "Follow your recommendations."
            )

        else:
            st.info(
                "Start recording study sessions "
                "to measure your productivity."
            )

    st.divider()

    # ==================================
    # DAILY STUDY GOAL
    # ==================================

    goal = get_daily_goal(user_id)

    st.markdown("### Suggested Daily Study Goal")

    st.metric(
        "Recommended Study Time",
        f"{goal} minutes",
        f"{round(goal / 60, 1)} hours"
    )

    st.caption(
        "This goal is a simple estimate based on your "
        "recorded study activity, not a fixed requirement."
    )

    st.divider()

    # ==================================
    # PERSONALIZED RECOMMENDATIONS
    # ==================================

    st.markdown("### Your Personalized Recommendations")

    recommendations = get_recommendations(user_id)

    priority_order = {
        "High": 0,
        "Medium": 1,
        "Low": 2
    }

    recommendations.sort(
        key=lambda item: priority_order.get(
            item["priority"], 3
        )
    )

    for item in recommendations:

        with st.container(border=True):

            col1, col2 = st.columns([3, 1])

            with col1:
                st.markdown(
                    f"**{item['category']}**"
                )

                st.write(item["message"])

            with col2:

                if item["priority"] == "High":
                    st.error("High Priority")

                elif item["priority"] == "Medium":
                    st.warning("Medium Priority")

                else:
                    st.success("Low Priority")

    st.divider()

    # ==================================
    # STUDY SUBJECT BALANCE
    # ==================================

    st.markdown("### Subject-wise Study Balance")

    sessions = db.sessions(user_id, days=30)
    subjects = db.subjects(user_id)

    if sessions and subjects:

        subject_names = {
            subject["id"]: subject["name"]
            for subject in subjects
        }

        subject_data = []

        for session in sessions:

            subject_name = subject_names.get(
                session["subject_id"],
                "Unknown Subject"
            )

            subject_data.append({
                "Subject": subject_name,
                "Minutes": session["duration"]
            })

        df = pd.DataFrame(subject_data)

        chart_data = (
            df.groupby("Subject", as_index=False)["Minutes"]
            .sum()
        )

        st.bar_chart(
            chart_data.set_index("Subject")
        )

    else:

        st.info(
            "Record study sessions for different subjects "
            "to view your study balance."
        )

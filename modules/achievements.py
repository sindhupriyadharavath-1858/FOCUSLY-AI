
import streamlit as st
import pandas as pd
from datetime import date, timedelta
from database import db


ACHIEVEMENTS = [
    {
        "id": "first_session",
        "name": "First Step",
        "icon": "🌱",
        "description": "Complete your first study session.",
        "type": "sessions",
        "target": 1
    },
    {
        "id": "session_10",
        "name": "Focus Builder",
        "icon": "🎯",
        "description": "Complete 10 study sessions.",
        "type": "sessions",
        "target": 10
    },
    {
        "id": "session_50",
        "name": "Focus Champion",
        "icon": "🏆",
        "description": "Complete 50 study sessions.",
        "type": "sessions",
        "target": 50
    },
    {
        "id": "hours_5",
        "name": "Getting Started",
        "icon": "📚",
        "description": "Complete 5 hours of studying.",
        "type": "hours",
        "target": 5
    },
    {
        "id": "hours_25",
        "name": "Knowledge Seeker",
        "icon": "🧠",
        "description": "Complete 25 hours of studying.",
        "type": "hours",
        "target": 25
    },
    {
        "id": "hours_100",
        "name": "Study Legend",
        "icon": "👑",
        "description": "Complete 100 hours of studying.",
        "type": "hours",
        "target": 100
    },
    {
        "id": "streak_3",
        "name": "Consistency Starter",
        "icon": "🔥",
        "description": "Maintain a 3-day habit streak.",
        "type": "streak",
        "target": 3
    },
    {
        "id": "streak_7",
        "name": "Weekly Warrior",
        "icon": "⚡",
        "description": "Maintain a 7-day habit streak.",
        "type": "streak",
        "target": 7
    },
    {
        "id": "streak_30",
        "name": "Unstoppable",
        "icon": "💎",
        "description": "Maintain a 30-day habit streak.",
        "type": "streak",
        "target": 30
    }
]


def calculate_streak(habit_records):

    completed_dates = {
        str(record["day"])[:10]
        for record in habit_records
        if record["completed"]
    }

    current_day = date.today()

    if current_day.isoformat() not in completed_dates:
        current_day -= timedelta(days=1)

    streak = 0

    while current_day.isoformat() in completed_dates:
        streak += 1
        current_day -= timedelta(days=1)

    return streak


def get_achievement_data(user_id):

    sessions = db.sessions(user_id, days=3650)
    habits = db.habit_rows(user_id, days=3650)

    total_sessions = len(sessions)

    total_minutes = sum(
        session["duration"] or 0
        for session in sessions
    )

    total_hours = total_minutes / 60

    current_streak = calculate_streak(habits)

    stats = {
        "sessions": total_sessions,
        "hours": total_hours,
        "streak": current_streak
    }

    earned = []
    locked = []

    for achievement in ACHIEVEMENTS:

        current_value = stats[achievement["type"]]
        target = achievement["target"]

        achievement_data = {
            **achievement,
            "current": current_value,
            "progress": min(current_value / target, 1)
        }

        if current_value >= target:
            earned.append(achievement_data)
        else:
            locked.append(achievement_data)

    return {
        "total_sessions": total_sessions,
        "total_hours": total_hours,
        "current_streak": current_streak,
        "earned": earned,
        "locked": locked,
        "total_achievements": len(ACHIEVEMENTS)
    }


def calculate_reward_level(total_hours):

    if total_hours >= 100:
        return "Diamond Scholar", "💎"

    elif total_hours >= 50:
        return "Platinum Scholar", "🏆"

    elif total_hours >= 25:
        return "Gold Scholar", "🥇"

    elif total_hours >= 10:
        return "Silver Scholar", "🥈"

    return "Bronze Scholar", "🥉"


def show_achievements(user_id):

    st.markdown(
        """
        <div class="section-heading">
            <div class="section-eyebrow">YOUR PROGRESS DESERVES RECOGNITION</div>
            <h1>Achievements & Rewards</h1>
            <p>Every focused session brings you closer to greatness.</p>
        </div>
        """,
        unsafe_allow_html=True
    )

    data = get_achievement_data(user_id)

    level, level_icon = calculate_reward_level(
        data["total_hours"]
    )

    st.markdown(
        f"""
        <div style="
            padding:28px;
            border-radius:20px;
            text-align:center;
            background:linear-gradient(
                135deg,
                rgba(92,25,48,0.95),
                rgba(145,70,91,0.65)
            );
            border:1px solid rgba(219,178,155,0.4);
            margin-bottom:20px;
        ">
            <div style="font-size:48px;">{level_icon}</div>
            <h2 style="color:#F3D6C9;">{level}</h2>
            <p style="color:#F7E7E0;">
                Your study journey is growing stronger.
            </p>
        </div>
        """,
        unsafe_allow_html=True
    )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Study Sessions",
        data["total_sessions"]
    )

    col2.metric(
        "Study Hours",
        f"{data['total_hours']:.1f}"
    )

    col3.metric(
        "Current Streak",
        f"{data['current_streak']} days"
    )

    col4.metric(
        "Badges Earned",
        f"{len(data['earned'])}/{data['total_achievements']}"
    )

    st.markdown("---")

    st.markdown("### Unlocked Achievements")

    if data["earned"]:

        columns = st.columns(3)

        for index, achievement in enumerate(data["earned"]):

            with columns[index % 3]:

                st.markdown(
                    f"""
                    <div style="
                        padding:18px;
                        min-height:175px;
                        margin-bottom:15px;
                        border-radius:16px;
                        background:rgba(185,130,117,0.13);
                        border:1px solid rgba(185,130,117,0.35);
                        text-align:center;
                    ">
                        <div style="font-size:38px;">
                            {achievement['icon']}
                        </div>
                        <h4>{achievement['name']}</h4>
                        <p style="font-size:13px;">
                            {achievement['description']}
                        </p>
                        <strong>UNLOCKED</strong>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

    else:

        st.info(
            "Your first achievement is waiting. Complete a study session!"
        )

    st.markdown("---")

    st.markdown("### Achievements to unlock")

    if data["locked"]:

        for achievement in data["locked"]:

            st.markdown(
                f"**{achievement['icon']} {achievement['name']}**"
            )

            st.caption(achievement["description"])

            st.progress(achievement["progress"])

            if achievement["type"] == "hours":
                progress_text = (
                    f"{achievement['current']:.1f} / "
                    f"{achievement['target']} hours"
                )
            else:
                progress_text = (
                    f"{achievement['current']} / "
                    f"{achievement['target']} "
                    f"{achievement['type']}"
                )

            st.caption(progress_text)

    st.markdown("---")

    st.markdown("### Your achievement journey")

    achievement_table = []

    for achievement in ACHIEVEMENTS:

        achievement_table.append({
            "Achievement": achievement["name"],
            "Description": achievement["description"],
            "Status": (
                "Unlocked"
                if achievement in [
                    item for item in data["earned"]
                ]
                else "Locked"
            )
        })

    st.dataframe(
        pd.DataFrame(achievement_table),
        use_container_width=True,
        hide_index=True
    )

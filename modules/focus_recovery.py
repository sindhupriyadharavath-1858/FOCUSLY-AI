
import streamlit as st
from datetime import datetime


RECOVERY_PLANS = {
    "Feeling distracted": {
        "message": "Your attention is being pulled away. Let's reduce distractions.",
        "steps": [
            "Put your phone on silent mode.",
            "Close unnecessary browser tabs and applications.",
            "Keep only your study materials on the desk.",
            "Choose one small task to complete.",
            "Study with full attention for 15 minutes."
        ]
    },

    "Feeling tired": {
        "message": "Your brain may need a short break before continuing.",
        "steps": [
            "Stand up and stretch your body.",
            "Drink a glass of water.",
            "Take a few slow, deep breaths.",
            "Rest your eyes for two minutes.",
            "Return to studying with a simple topic."
        ]
    },

    "Feeling overwhelmed": {
        "message": "Too many tasks can make studying feel difficult. Let's simplify.",
        "steps": [
            "Write down everything currently worrying you.",
            "Choose the most important task.",
            "Divide that task into smaller steps.",
            "Ignore the remaining tasks temporarily.",
            "Complete just the first small step."
        ]
    },

    "Lack of motivation": {
        "message": "You don't need to feel motivated to take one small step.",
        "steps": [
            "Remember why you started studying.",
            "Select a topic that feels manageable.",
            "Set a small and realistic target.",
            "Start studying for just five minutes.",
            "Reward yourself after completing the target."
        ]
    },

    "Exam stress": {
        "message": "Let's turn your exam stress into a manageable action plan.",
        "steps": [
            "Take three slow, comfortable breaths.",
            "List the topics you need to revise.",
            "Identify one important topic.",
            "Revise the topic for 15 minutes.",
            "Test yourself with a few questions."
        ]
    }
}


def initialize_recovery():

    if "recovery_history" not in st.session_state:
        st.session_state.recovery_history = []

    if "recovery_completed" not in st.session_state:
        st.session_state.recovery_completed = 0


def get_recovery_plan(reason):

    return RECOVERY_PLANS.get(
        reason,
        RECOVERY_PLANS["Feeling distracted"]
    )


def save_recovery_session(reason, duration):

    initialize_recovery()

    st.session_state.recovery_history.append({
        "reason": reason,
        "duration": duration,
        "completed_at": datetime.now().strftime(
            "%d %b %Y, %I:%M %p"
        )
    })

    st.session_state.recovery_completed += 1


def show_focus_recovery(user_id):

    initialize_recovery()

    st.markdown(
        """
        <div class="section-heading">
            <div class="section-eyebrow">RESET YOUR MIND</div>
            <h1>Focus Recovery Assistant</h1>
            <p>Pause. Reset. Refocus. Get back to your goals.</p>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.markdown("### How are you feeling right now?")

    reason = st.selectbox(
        "Choose your current challenge",
        [
            "Feeling distracted",
            "Feeling tired",
            "Feeling overwhelmed",
            "Lack of motivation",
            "Exam stress"
        ]
    )

    plan = get_recovery_plan(reason)

    st.markdown("---")

    st.markdown("### Your personalised recovery plan")

    st.info(plan["message"])

    for index, step in enumerate(plan["steps"], start=1):

        st.markdown(
            f"**Step {index}.** {step}"
        )

    st.markdown("---")

    st.markdown("### Choose your recovery challenge")

    col1, col2 = st.columns(2)

    with col1:

        st.markdown("#### 5-Minute Reset")

        st.write(
            "Take a short mental break and prepare "
            "yourself to study again."
        )

        if st.button(
            "Complete 5-Minute Reset",
            use_container_width=True
        ):

            save_recovery_session(reason, 5)

            st.success(
                "Your 5-minute reset has been recorded. "
                "You're ready to take your next small step!"
            )

            st.balloons()

    with col2:

        st.markdown("#### 15-Minute Focus Challenge")

        st.write(
            "Choose one task and concentrate on it "
            "for a focused 15-minute session."
        )

        if st.button(
            "Complete 15-Minute Challenge",
            use_container_width=True
        ):

            save_recovery_session(reason, 15)

            st.success(
                "Your 15-minute focus challenge has been recorded!"
            )

            st.balloons()

    st.markdown("---")

    st.markdown("### Your recovery progress")

    metric1, metric2 = st.columns(2)

    metric1.metric(
        "Completed Resets",
        st.session_state.recovery_completed
    )

    total_minutes = sum(
        item["duration"]
        for item in st.session_state.recovery_history
    )

    metric2.metric(
        "Recovery Minutes",
        total_minutes
    )

    if st.session_state.recovery_history:

        st.markdown("### Recent recovery activity")

        st.dataframe(
            st.session_state.recovery_history,
            use_container_width=True,
            hide_index=True
        )

    st.markdown("---")

    st.markdown(
        """
        <div style="
            text-align:center;
            padding:22px;
            border-radius:16px;
            background:rgba(185,130,117,0.10);
            border:1px solid rgba(185,130,117,0.25);
        ">
            <h3>One step at a time.</h3>
            <p>Your progress matters more than perfection.</p>
            <strong>FOCUSLY AI</strong>
        </div>
        """,
        unsafe_allow_html=True
    )

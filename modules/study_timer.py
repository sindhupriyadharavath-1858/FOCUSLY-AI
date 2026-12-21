
import streamlit as st
from datetime import datetime
import textwrap

from database import db
from modules.activity_monitor import show_activity_monitor


# =====================================================
# TIMER INITIALIZATION
# =====================================================

def initialize_timer():
    """Initialize timer session variables."""

    defaults = {
        "timer_running": False,
        "timer_started_at": None,
        "timer_duration": 25,
        "timer_subject_id": None,
        "timer_mode": "Pomodoro"
    }

    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


# =====================================================
# START TIMER
# =====================================================

def start_timer(subject_id, duration, mode):
    """Start a study session."""

    st.session_state.timer_running = True
    st.session_state.timer_started_at = datetime.now()
    st.session_state.timer_duration = duration
    st.session_state.timer_subject_id = subject_id
    st.session_state.timer_mode = mode


# =====================================================
# STOP TIMER AND SAVE SESSION
# =====================================================

def stop_timer(user_id, focus_rating=4, notes=""):
    """Stop and save a study session."""

    if not st.session_state.timer_running:
        return False, "No active timer."

    start_time = st.session_state.timer_started_at

    elapsed_seconds = (
        datetime.now() - start_time
    ).total_seconds()

    elapsed_minutes = int(elapsed_seconds / 60)

    if elapsed_minutes < 1:
        return False, "Study for at least one minute before saving."

    db.save_session(
        user_id=user_id,
        subject_id=st.session_state.timer_subject_id,
        started_at=start_time.isoformat(timespec="seconds"),
        duration=elapsed_minutes,
        focus_rating=focus_rating,
        notes=notes
    )

    st.session_state.timer_running = False
    st.session_state.timer_started_at = None
    st.session_state.timer_subject_id = None

    return True, (
        f"{elapsed_minutes} minutes of study saved successfully!"
    )


# =====================================================
# TIMER DISPLAY
# =====================================================


def show_timer_display(minutes, seconds, progress):

    timer_html = f"""
    <div style="text-align:center;
                padding:30px;
                border-radius:20px;
                background:linear-gradient(135deg,#48152D,#25101F);
                border:1px solid #C99578;
                box-shadow:0 8px 30px rgba(0,0,0,0.25);">

        <div style="color:#D9A58E;
                    font-size:16px;
                    letter-spacing:3px;">
            TIME REMAINING
        </div>

        <div style="color:#FFFFFF;
                    font-size:65px;
                    font-weight:bold;
                    padding:12px;">
            {minutes:02d}:{seconds:02d}
        </div>

        <div style="color:#D9A58E;font-size:14px;">
            Stay focused. You've got this!
        </div>

    </div>
    """

    st.html(timer_html)

    st.progress(progress)

# =====================================================
# LIVE TIMER
# =====================================================

@st.fragment(run_every="1s")
def live_timer():

    start_time = st.session_state.timer_started_at

    total_seconds = (
        st.session_state.timer_duration * 60
    )

    elapsed_seconds = (
        datetime.now() - start_time
    ).total_seconds()

    remaining_seconds = max(
        0,
        total_seconds - elapsed_seconds
    )

    minutes = int(remaining_seconds // 60)
    seconds = int(remaining_seconds % 60)

    progress = min(
        1.0,
        elapsed_seconds / total_seconds
    )

    show_timer_display(
        minutes,
        seconds,
        progress
    )

    if remaining_seconds <= 0:
        st.success(
            "Your selected study duration is complete!"
        )


# =====================================================
# MAIN STUDY TIMER
# =====================================================

def show_study_timer(user_id):

    initialize_timer()

    st.subheader("Focus Timer")
    st.caption("Stay focused. Make every minute count.")

    subjects = db.subjects(user_id)

    if not subjects:

        st.warning(
            "Please add a subject before starting your study timer."
        )
        return

    subject_options = {
        subject["name"]: subject["id"]
        for subject in subjects
    }

    # ---------------------------------------------
    # TIMER SETTINGS
    # ---------------------------------------------

    st.markdown("### Study Session Settings")

    mode = st.selectbox(
        "Select Timer Mode",
        ["Pomodoro", "Short Study", "Custom"],
        disabled=st.session_state.timer_running
    )

    if mode == "Pomodoro":
        duration = 25

    elif mode == "Short Study":
        duration = 15

    else:
        duration = st.number_input(
            "Study Duration (minutes)",
            min_value=1,
            max_value=300,
            value=45,
            disabled=st.session_state.timer_running
        )

    subject_name = st.selectbox(
        "Choose Subject",
        list(subject_options.keys()),
        disabled=st.session_state.timer_running
    )

    subject_id = subject_options[subject_name]

    st.divider()

    # ---------------------------------------------
    # ACTIVE STUDY SESSION
    # ---------------------------------------------

    if st.session_state.timer_running:

        st.markdown("### Your Focus Session")

        live_timer()

        st.caption(
            "Your session duration is calculated from "
            "the actual start and stop times."
        )

        st.divider()

        # -----------------------------------------
        # SESSION RATING AND NOTES
        # -----------------------------------------

        st.markdown("### Save Your Study Session")

        rating = st.slider(
            "How focused were you?",
            min_value=1,
            max_value=5,
            value=4,
            key="completed_focus_rating"
        )

        notes = st.text_input(
            "Study notes",
            placeholder="What did you study today?",
            key="completed_study_notes"
        )

        if st.button(
            "Stop & Save Session",
            type="primary",
            use_container_width=True
        ):

            success, message = stop_timer(
                user_id,
                rating,
                notes
            )

            if success:

                st.success(message)

                st.session_state.pop(
                    "completed_focus_rating",
                    None
                )

                st.session_state.pop(
                    "completed_study_notes",
                    None
                )

                st.rerun()

            else:
                st.warning(message)

    # ---------------------------------------------
    # START NEW STUDY SESSION
    # ---------------------------------------------

    else:

        st.markdown("### Ready to Focus?")

        st.write(f"**Selected Subject:** {subject_name}")
        st.write(f"**Study Duration:** {duration} minutes")

        if st.button(
            "Start Focus Session",
            type="primary",
            use_container_width=True
        ):

            start_timer(
                subject_id,
                duration,
                mode
            )

            st.rerun()

        st.info(
            "Tip: Keep your phone away and focus on one task "
            "during your study session."
        )

    # ---------------------------------------------
    # INTELLIGENT DISTRACTION MONITOR
    # ---------------------------------------------

    if st.session_state.timer_running:
        show_activity_monitor(user_id)


import streamlit as st
from pathlib import Path

from database import db

from modules import authentication as auth
from modules.dashboard import show_dashboard
from modules.study_timer import show_study_timer
from modules.distraction import show_distraction
from modules.analytics import show_analytics
from modules.recommendations import show_recommendations
from modules.reports import show_reports
from modules.ai_assistant import show_ai_assistant
from modules.study_planner import show_study_planner
from modules.focus_recovery import show_focus_recovery
from modules.exam_readiness import show_exam_readiness
from modules.habit_tracker import show_habit_tracker
from modules.achievements import show_achievements


# =====================================================
# APPLICATION CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="FOCUSLY AI | Smart Student Time Tracker",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded"
)


# =====================================================
# DATABASE INITIALIZATION
# =====================================================

db.init_db()


# =====================================================
# LOAD CUSTOM CSS
# =====================================================

BASE_DIR = Path(__file__).resolve().parent
CSS_PATH = BASE_DIR / "assets" / "style.css"


def load_css():

    if CSS_PATH.exists():

        with open(CSS_PATH, "r", encoding="utf-8") as file:
            css = file.read()

        st.markdown(
            f"<style>{css}</style>",
            unsafe_allow_html=True
        )

    else:

        st.warning("Custom stylesheet was not found.")


load_css()


# =====================================================
# BRAND COMPONENT
# =====================================================

def show_brand():

    st.markdown(
        """
        <div class="focusly-brand">
            <h1>FOCUSLY AI</h1>
            <p>STUDY SMARTER. ACHIEVE MORE.</p>
        </div>
        """,
        unsafe_allow_html=True
    )


# =====================================================
# LOGIN AND REGISTRATION
# =====================================================

def show_authentication_page():

    show_brand()

    st.markdown(
        """
        <div style="text-align:center; padding:10px;">
            <h1>Welcome to Your Focus Space</h1>
            <p style="color:#C7AEB4;">
                Your personal AI-powered academic productivity platform.
            </p>
        </div>
        """,
        unsafe_allow_html=True
    )

    login_tab, register_tab = st.tabs([
        "Login",
        "Create Account"
    ])

    with login_tab:

        st.markdown("### Welcome back")

        with st.form("login_form"):

            username = st.text_input(
                "Username",
                placeholder="Enter your username"
            )

            password = st.text_input(
                "Password",
                type="password",
                placeholder="Enter your password"
            )

            submitted = st.form_submit_button(
                "Login to FOCUSLY AI",
                use_container_width=True
            )

            if submitted:

                if not username.strip() or not password:

                    st.error("Please enter your username and password.")

                else:

                    if auth.login_user(username.strip(), password):

                        st.success("Login successful!")
                        st.rerun()

                    else:

                        st.error(
                            "Invalid username or password. "
                            "Please try again."
                        )

    with register_tab:

        st.markdown("### Create your account")

        with st.form("register_form"):

            display_name = st.text_input(
                "Full Name",
                placeholder="Enter your name"
            )

            new_username = st.text_input(
                "Choose Username",
                placeholder="Create a username"
            )

            new_password = st.text_input(
                "Create Password",
                type="password"
            )

            confirm_password = st.text_input(
                "Confirm Password",
                type="password"
            )

            registered = st.form_submit_button(
                "Create My Account",
                use_container_width=True
            )

            if registered:

                if not display_name.strip():
                    st.error("Please enter your name.")

                elif not new_username.strip():
                    st.error("Please enter a username.")

                elif len(new_password) < 6:
                    st.error("Password must contain at least 6 characters.")

                elif new_password != confirm_password:
                    st.error("Passwords do not match.")

                else:

                    try:

                        success = auth.register_user(
                            new_username.strip(),
                            new_password,
                            display_name.strip()
                        )

                        if success:

                            st.success(
                                "Account created successfully! "
                                "Please log in."
                            )

                        else:

                            st.error(
                                "This username may already exist."
                            )

                    except Exception as error:

                        st.error(
                            f"Registration failed: {error}"
                        )


# =====================================================
# SUBJECT AND TASK MANAGEMENT
# =====================================================

def show_subjects_tasks(user_id):

    st.markdown(
        """
        <div class="section-heading">
            <div class="section-eyebrow">ACADEMIC ORGANISATION</div>
            <h1>Subjects & Tasks</h1>
            <p>Manage your academic subjects and daily assignments.</p>
        </div>
        """,
        unsafe_allow_html=True
    )

    tab1, tab2, tab3 = st.tabs([
        "My Subjects",
        "Add Subject",
        "My Tasks"
    ])

    with tab1:

        st.markdown("### Your subjects")

        all_subjects = db.subjects(user_id)

        if all_subjects:

            for subject in all_subjects:

                with st.container(border=True):

                    col1, col2, col3 = st.columns([3, 2, 1])

                    with col1:

                        st.markdown(
                            f"**{subject['name']}**"
                        )

                        st.caption(
                            f"Target: {subject['target_hours']} hours"
                        )

                    with col2:

                        exam_date = subject["exam_date"]

                        st.caption(
                            f"Exam date: {exam_date or 'Not added'}"
                        )

                    with col3:

                        if st.button(
                            "Delete",
                            key=f"delete_subject_{subject['id']}"
                        ):

                            db.delete_subject(
                                user_id,
                                subject["id"]
                            )

                            st.success("Subject deleted.")
                            st.rerun()

        else:

            st.info(
                "You haven't added any subjects yet. "
                "Use the Add Subject tab to get started."
            )

    with tab2:

        st.markdown("### Add a new subject")

        with st.form("subject_form"):

            subject_name = st.text_input(
                "Subject Name",
                placeholder="Example: Java Programming"
            )

            subject_color = st.color_picker(
                "Subject Colour",
                "#B98275"
            )

            target_hours = st.number_input(
                "Target Study Hours",
                min_value=1.0,
                max_value=500.0,
                value=5.0,
                step=1.0
            )

            exam_date = st.date_input(
                "Examination Date",
                value=None
            )

            submitted = st.form_submit_button(
                "Add Subject",
                use_container_width=True
            )

            if submitted:

                if not subject_name.strip():

                    st.error("Please enter a subject name.")

                else:

                    try:

                        db.add_subject(
                            user_id=user_id,
                            name=subject_name.strip(),
                            color=subject_color,
                            target_hours=target_hours,
                            exam_date=exam_date
                        )

                        st.success("Subject added successfully!")
                        st.rerun()

                    except Exception:

                        st.error(
                            "Could not add this subject. "
                            "Check whether it already exists."
                        )

    with tab3:

        st.markdown("### Assignment and task management")

        subjects = db.subjects(user_id)

        if subjects:

            subject_options = {
                subject["name"]: subject["id"]
                for subject in subjects
            }

            with st.form("task_form"):

                task_title = st.text_input(
                    "Task Title",
                    placeholder="Example: Complete Java assignment"
                )

                selected_subject = st.selectbox(
                    "Subject",
                    list(subject_options.keys())
                )

                due_date = st.date_input(
                    "Due Date"
                )

                priority = st.selectbox(
                    "Priority",
                    ["Low", "Medium", "High"]
                )

                submitted = st.form_submit_button(
                    "Add Task",
                    use_container_width=True
                )

                if submitted:

                    if not task_title.strip():

                        st.error("Please enter a task title.")

                    else:

                        db.add_task(
                            user_id=user_id,
                            subject_id=subject_options[selected_subject],
                            title=task_title.strip(),
                            due_date=due_date,
                            priority=priority
                        )

                        st.success("Task added successfully!")
                        st.rerun()

        else:

            st.info("Add a subject before creating a task.")

        st.markdown("---")

        st.markdown("### Your assignments")

        all_tasks = db.tasks(user_id)

        if all_tasks:

            for task in all_tasks:

                col1, col2, col3 = st.columns([4, 1, 1])

                with col1:

                    completed = st.checkbox(
                        task["title"],
                        value=bool(task["completed"]),
                        key=f"task_{task['id']}"
                    )

                with col2:

                    st.caption(task["priority"])

                with col3:

                    st.caption(
                        "Completed" if completed else "Pending"
                    )

                if completed != bool(task["completed"]):

                    db.set_task_done(
                        user_id,
                        task["id"],
                        completed
                    )

                    st.rerun()

        else:

            st.info("No tasks added yet.")


# =====================================================
# MAIN SIDEBAR
# =====================================================

def show_sidebar(user):

    with st.sidebar:

        show_brand()

        st.markdown("---")

        display_name = user["display_name"]

        st.markdown(
            f"""
            <div style="
                padding:14px;
                border-radius:13px;
                background:rgba(214,165,143,0.09);
                border:1px solid rgba(214,165,143,0.20);
            ">
                <p style="font-size:12px; color:#D6A58F;">
                    WELCOME BACK
                </p>
                <h3 style="margin:0;">{display_name}</h3>
                <p style="font-size:12px; color:#C7AEB4;">
                    Your focus journey continues.
                </p>
            </div>
            """,
            unsafe_allow_html=True
        )

        st.markdown("---")

        navigation = {
            "🏠 Overview": "dashboard",
            "⏱️ Study Timer": "timer",
            "📚 Subjects & Tasks": "subjects",
            "🧠 Distraction Tracker": "distraction",
            "📊 Analytics": "analytics",
            "✨ Recommendations": "recommendations",
            "🗓️ Smart Study Planner": "planner",
            "🧘 Focus Recovery": "recovery",
            "🎓 Exam Readiness": "exam",
            "🔥 Habit Tracker": "habits",
            "🏆 Achievements": "achievements",
            "🤖 AI Study Assistant": "ai",
            "📄 Reports": "reports"
        }

        selected_label = st.radio(
            "NAVIGATION",
            list(navigation.keys()),
            key="main_navigation",
            label_visibility="collapsed"
        )

        selected_page = navigation[selected_label]

        st.markdown("---")

        st.markdown(
            """
            <div style="
                text-align:center;
                color:#C7AEB4;
                font-size:11px;
                padding:10px;
            ">
                FOCUSLY AI<br>
                YOUR PERSONAL STUDY COMPANION
            </div>
            """,
            unsafe_allow_html=True
        )

        if st.button(
            "🚪 Logout",
            use_container_width=True
        ):

            auth.logout_user()
            st.rerun()

    return selected_page


# =====================================================
# PAGE ROUTER
# =====================================================

def render_page(page, user):

    user_id = user["id"]
    username = user["display_name"]

    if page == "dashboard":

        show_dashboard(user_id)

    elif page == "timer":

        show_study_timer(user_id)

    elif page == "subjects":

        show_subjects_tasks(user_id)

    elif page == "distraction":

        show_distraction(user_id)

    elif page == "analytics":

        show_analytics(user_id)

    elif page == "recommendations":

        show_recommendations(user_id)

    elif page == "planner":

        show_study_planner(user_id)

    elif page == "recovery":

        show_focus_recovery(user_id)

    elif page == "exam":

        show_exam_readiness(user_id)

    elif page == "habits":

        show_habit_tracker(user_id)

    elif page == "achievements":

        show_achievements(user_id)

    elif page == "ai":

        show_ai_assistant(user_id)

    elif page == "reports":

        show_reports(
            user_id,
            username=username
        )


# =====================================================
# APPLICATION ENTRY POINT
# =====================================================

def main():

    if not auth.is_authenticated():

        show_authentication_page()

        return

    user = auth.get_current_user()

    if not user:

        auth.logout_user()
        st.rerun()
        return

    selected_page = show_sidebar(user)

    render_page(selected_page, user)


if __name__ == "__main__":

    main()

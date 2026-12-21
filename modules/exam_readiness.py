
import streamlit as st
import pandas as pd
from datetime import date, datetime
from database import db


TOPIC_STATUSES = [
    "Not Started",
    "In Progress",
    "Completed",
    "Needs Revision"
]


def get_exam_readiness(user_id):

    subjects = db.subjects(user_id)
    topics = db.exam_topics(user_id)

    total_topics = len(topics)

    if total_topics == 0:
        return {
            "total": 0,
            "completed": 0,
            "readiness": 0,
            "weak_topics": [],
            "topics": topics
        }

    completed = sum(
        1 for topic in topics
        if topic["status"] == "Completed"
    )

    confidence_total = sum(
        topic["confidence"] or 0
        for topic in topics
    )

    average_confidence = confidence_total / total_topics

    completion_score = (completed / total_topics) * 60
    confidence_score = (average_confidence / 5) * 40

    readiness = round(
        completion_score + confidence_score
    )

    weak_topics = [
        topic for topic in topics
        if topic["status"] != "Completed"
        or (topic["confidence"] or 0) <= 2
    ]

    return {
        "total": total_topics,
        "completed": completed,
        "readiness": min(readiness, 100),
        "weak_topics": weak_topics,
        "topics": topics
    }


def add_topic(user_id, subject_id, topic, confidence=3):

    if not topic.strip():
        return False

    db.add_exam_topic(
        user_id=user_id,
        subject_id=subject_id,
        topic=topic.strip(),
        status="Not Started",
        confidence=confidence
    )

    return True


def update_topic(topic_id, status, confidence):

    db.update_topic(
        topic_id=topic_id,
        status=status,
        confidence=confidence
    )


def show_exam_readiness(user_id):

    st.markdown(
        """
        <div class="section-heading">
            <div class="section-eyebrow">EXAM PREPARATION INTELLIGENCE</div>
            <h1>Exam Readiness</h1>
            <p>Track your preparation and identify topics that need attention.</p>
        </div>
        """,
        unsafe_allow_html=True
    )

    subjects = db.subjects(user_id)

    if not subjects:

        st.warning(
            "Please add subjects before tracking examination topics."
        )
        return

    readiness_data = get_exam_readiness(user_id)

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Total Topics",
        readiness_data["total"]
    )

    col2.metric(
        "Completed Topics",
        readiness_data["completed"]
    )

    col3.metric(
        "Exam Readiness",
        f"{readiness_data['readiness']}%"
    )

    st.progress(
        readiness_data["readiness"] / 100
    )

    st.markdown("---")

    tab1, tab2, tab3 = st.tabs([
        "Add Topics",
        "Manage Topics",
        "Weak Topics"
    ])

    with tab1:

        st.markdown("### Add a new examination topic")

        with st.form("add_exam_topic_form"):

            subject_options = {
                subject["name"]: subject["id"]
                for subject in subjects
            }

            selected_subject = st.selectbox(
                "Select Subject",
                list(subject_options.keys())
            )

            topic_name = st.text_input(
                "Topic Name",
                placeholder="Enter your examination topic"
            )

            confidence = st.slider(
                "Current Confidence Level",
                1,
                5,
                3
            )

            submitted = st.form_submit_button(
                "Add Topic",
                use_container_width=True
            )

            if submitted:

                if add_topic(
                    user_id,
                    subject_options[selected_subject],
                    topic_name,
                    confidence
                ):

                    st.success("Topic added successfully!")
                    st.rerun()

                else:

                    st.error("Please enter a valid topic name.")

    with tab2:

        st.markdown("### Update your preparation")

        topics = db.exam_topics(user_id)

        if not topics:

            st.info("No examination topics have been added yet.")

        else:

            subject_names = {
                subject["id"]: subject["name"]
                for subject in subjects
            }

            for topic in topics:

                topic_id = topic["id"]

                subject_name = subject_names.get(
                    topic["subject_id"],
                    "Unknown Subject"
                )

                with st.expander(
                    f"{topic['topic']} — {subject_name}"
                ):

                    current_status = topic["status"]

                    status_index = (
                        TOPIC_STATUSES.index(current_status)
                        if current_status in TOPIC_STATUSES
                        else 0
                    )

                    new_status = st.selectbox(
                        "Preparation Status",
                        TOPIC_STATUSES,
                        index=status_index,
                        key=f"status_{topic_id}"
                    )

                    new_confidence = st.slider(
                        "Confidence Level",
                        1,
                        5,
                        int(topic["confidence"] or 3),
                        key=f"confidence_{topic_id}"
                    )

                    if st.button(
                        "Save Changes",
                        key=f"save_{topic_id}"
                    ):

                        update_topic(
                            topic_id,
                            new_status,
                            new_confidence
                        )

                        st.success("Topic updated successfully!")
                        st.rerun()

    with tab3:

        st.markdown("### Topics requiring more attention")

        weak_topics = readiness_data["weak_topics"]

        if weak_topics:

            weak_dataframe = pd.DataFrame([
                {
                    "Topic": topic["topic"],
                    "Status": topic["status"],
                    "Confidence": topic["confidence"]
                }
                for topic in weak_topics
            ])

            st.dataframe(
                weak_dataframe,
                use_container_width=True,
                hide_index=True
            )

            st.warning(
                f"You have {len(weak_topics)} topics that need "
                "more preparation or revision."
            )

        else:

            st.success(
                "Great work! All tracked topics are completed "
                "with good confidence."
            )

    st.markdown("---")

    st.markdown("### Preparation overview")

    all_topics = db.exam_topics(user_id)

    if all_topics:

        chart_data = pd.DataFrame([
            {
                "Status": topic["status"],
                "Topic": topic["topic"]
            }
            for topic in all_topics
        ])

        status_counts = (
            chart_data["Status"]
            .value_counts()
            .reset_index()
        )

        status_counts.columns = ["Status", "Topics"]

        st.bar_chart(
            status_counts.set_index("Status")
        )

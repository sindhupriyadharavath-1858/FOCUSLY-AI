
import streamlit as st
import pandas as pd
import plotly.express as px

from database import db


DISTRACTION_CATEGORIES = [
    "Social Media",
    "Mobile Notifications",
    "Phone Calls",
    "Friends",
    "Family",
    "Gaming",
    "Entertainment",
    "Tiredness",
    "Lack of Motivation",
    "Other"
]


def record_distraction(
    user_id,
    label,
    minutes,
    reason_category,
    intensity,
    notes=""
):
    """Save a distraction record."""

    if not label.strip():
        return False, "Please enter a distraction name."

    if minutes <= 0:
        return False, "Duration must be greater than zero."

    try:
        db.add_distraction(
            user_id=user_id,
            label=label.strip(),
            minutes=int(minutes),
            reason_category=reason_category,
            intensity=int(intensity),
            notes=notes.strip()
        )

        return True, "Distraction recorded successfully!"

    except Exception as error:
        return False, f"Unable to save distraction: {error}"


def get_distraction_insights(user_id):
    """Analyze distraction records."""

    records = db.distractions(user_id, days=30)

    if not records:
        return {
            "total_records": 0,
            "total_minutes": 0,
            "average_intensity": 0,
            "most_common_reason": "None",
            "records": []
        }

    total_minutes = sum(
        item["minutes"] for item in records
    )

    average_intensity = sum(
        item["intensity"] for item in records
    ) / len(records)

    reason_counts = {}

    for item in records:
        reason = item["reason_category"]

        reason_counts[reason] = (
            reason_counts.get(reason, 0) + 1
        )

    most_common_reason = max(
        reason_counts,
        key=reason_counts.get
    )

    return {
        "total_records": len(records),
        "total_minutes": total_minutes,
        "average_intensity": round(average_intensity, 1),
        "most_common_reason": most_common_reason,
        "records": records
    }


def show_distraction(user_id):
    """Display distraction tracking interface."""

    st.subheader("Distraction Intelligence")

    st.caption(
        "Understand what interrupts your focus "
        "and take control of your study time."
    )

    tab1, tab2 = st.tabs([
        "Record Distraction",
        "Distraction Insights"
    ])

    # ==================================
    # TAB 1: RECORD DISTRACTION
    # ==================================

    with tab1:

        st.markdown("### Record a Distraction")

        with st.form("distraction_form"):

            label = st.text_input(
                "Distraction Name",
                placeholder="Example: Instagram notifications"
            )

            reason = st.selectbox(
                "Distraction Category",
                DISTRACTION_CATEGORIES
            )

            minutes = st.number_input(
                "Time Lost (minutes)",
                min_value=1,
                max_value=600,
                value=5
            )

            intensity = st.slider(
                "Distraction Intensity",
                min_value=1,
                max_value=5,
                value=3
            )

            notes = st.text_area(
                "Additional Notes",
                placeholder="Describe what happened..."
            )

            submitted = st.form_submit_button(
                "Save Distraction",
                type="primary",
                use_container_width=True
            )

            if submitted:

                success, message = record_distraction(
                    user_id=user_id,
                    label=label,
                    minutes=minutes,
                    reason_category=reason,
                    intensity=intensity,
                    notes=notes
                )

                if success:
                    st.success(message)
                    st.rerun()
                else:
                    st.error(message)

    # ==================================
    # TAB 2: DISTRACTION INSIGHTS
    # ==================================

    with tab2:

        data = get_distraction_insights(user_id)

        if not data["records"]:

            st.info(
                "No distractions recorded yet. "
                "Start tracking to discover your patterns."
            )

            return

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Total Distractions",
            data["total_records"]
        )

        col2.metric(
            "Time Lost",
            f"{data['total_minutes']} min"
        )

        col3.metric(
            "Average Intensity",
            f"{data['average_intensity']}/5"
        )

        st.divider()

        st.markdown("### Most Common Distraction")

        st.info(data["most_common_reason"])

        df = pd.DataFrame([
            {
                "Category": item["reason_category"],
                "Minutes": item["minutes"],
                "Intensity": item["intensity"],
                "Distraction": item["label"]
            }
            for item in data["records"]
        ])

        col1, col2 = st.columns(2)

        with col1:

            st.markdown("#### Time Lost by Category")

            chart_data = (
                df.groupby("Category", as_index=False)["Minutes"]
                .sum()
            )

            fig = px.bar(
                chart_data,
                x="Category",
                y="Minutes",
                template="plotly_dark",
                title="Distraction Time"
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

        with col2:

            st.markdown("#### Distraction Distribution")

            category_counts = (
                df["Category"]
                .value_counts()
                .reset_index()
            )

            category_counts.columns = [
                "Category",
                "Count"
            ]

            fig = px.pie(
                category_counts,
                names="Category",
                values="Count",
                hole=0.5,
                template="plotly_dark"
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

        st.divider()

        st.markdown("### Distraction History")

        st.dataframe(
            df,
            use_container_width=True,
            hide_index=True
        )

        csv_data = df.to_csv(index=False).encode("utf-8")

        st.download_button(
            "Download Distraction History",
            data=csv_data,
            file_name="focusly_distraction_history.csv",
            mime="text/csv"
        )

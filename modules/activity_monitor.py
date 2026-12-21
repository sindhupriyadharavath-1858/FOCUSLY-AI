
"""
FOCUSLY AI - Windows Activity Monitor

Detects the foreground application and system idle duration.
Does not capture screenshots, keystrokes, window titles or page content.
"""

import ctypes
from ctypes import wintypes
import platform

import psutil


class LASTINPUTINFO(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.UINT),
        ("dwTime", wintypes.DWORD)
    ]


def is_windows():
    """Check whether the current system is Windows."""
    return platform.system() == "Windows"


def get_idle_seconds():
    """
    Return the number of seconds since the last keyboard/mouse input.
    Returns None if Windows monitoring is unavailable.
    """

    if not is_windows():
        return None

    try:
        info = LASTINPUTINFO()
        info.cbSize = ctypes.sizeof(LASTINPUTINFO)

        if not ctypes.windll.user32.GetLastInputInfo(
            ctypes.byref(info)
        ):
            return None

        current_tick = ctypes.windll.kernel32.GetTickCount()

        elapsed_ms = (
            current_tick - info.dwTime
        ) & 0xFFFFFFFF

        return elapsed_ms / 1000

    except Exception:
        return None


def get_foreground_process():
    """
    Return the name of the currently active Windows application.

    Example: chrome.exe

    No window title or application content is collected.
    """

    if not is_windows():
        return None

    try:
        hwnd = ctypes.windll.user32.GetForegroundWindow()

        if not hwnd:
            return None

        process_id = wintypes.DWORD()

        ctypes.windll.user32.GetWindowThreadProcessId(
            hwnd,
            ctypes.byref(process_id)
        )

        if not process_id.value:
            return None

        process = psutil.Process(process_id.value)

        return process.name().lower()

    except (
        psutil.NoSuchProcess,
        psutil.AccessDenied,
        psutil.ZombieProcess,
        Exception
    ):
        return None


def get_activity_status():
    """
    Get a simple snapshot of the current computer activity.
    """

    if not is_windows():
        return {
            "supported": False,
            "process": None,
            "idle_seconds": None
        }

    return {
        "supported": True,
        "process": get_foreground_process(),
        "idle_seconds": get_idle_seconds()
    }

# =====================================================
# FOCUSLY AI - AUTOMATIC DISTRACTION TRACKING
# =====================================================

import streamlit as st
from datetime import datetime

from database import db


DISTRACTION_REASONS = [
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

DEFAULT_APPS = [
    "discord.exe",
    "telegram.exe",
    "whatsapp.exe",
    "steam.exe",
    "epicgameslauncher.exe",
    "vlc.exe",
    "spotify.exe",
    "chrome.exe"
]


def close_active_event():
    active = st.session_state.get("focusly_active_distraction")

    if not active:
        return

    ended_at = datetime.now()
    duration = (ended_at - active["started_at"]).total_seconds()

    st.session_state.focusly_active_distraction = None

    if duration >= 10:
        st.session_state.focusly_pending_distraction = {
            "label": active["label"],
            "seconds": round(duration, 1)
        }


@st.fragment(run_every="2s")
def monitor_activity(user_id, selected_apps, idle_threshold, enabled):

    if "focusly_active_distraction" not in st.session_state:
        st.session_state.focusly_active_distraction = None

    if "focusly_pending_distraction" not in st.session_state:
        st.session_state.focusly_pending_distraction = None

    if not enabled or not st.session_state.get("timer_running", False):
        close_active_event()
        st.caption("Monitoring paused or no active study session.")

    else:
        status = get_activity_status()

        if not status["supported"]:
            st.error("Windows activity monitoring is unavailable.")

        else:
            process = status["process"]
            idle = status["idle_seconds"]

            current_label = None

            if idle is not None and idle >= idle_threshold:
                current_label = "Inactive / Away"

            elif process and process.lower() in selected_apps:
                current_label = f"Application: {process}"

            active = st.session_state.focusly_active_distraction

            if active and active["label"] != current_label:
                close_active_event()
                active = None

            if (
                current_label
                and active is None
                and st.session_state.focusly_pending_distraction is None
            ):
                st.session_state.focusly_active_distraction = {
                    "label": current_label,
                    "started_at": datetime.now()
                }

            active = st.session_state.focusly_active_distraction

            if active:
                seconds = (
                    datetime.now() - active["started_at"]
                ).total_seconds()

                st.warning(
                    f"Potential distraction: {active['label']} "
                    f"({int(seconds)} seconds)"
                )
            else:
                st.success("No selected distraction detected.")

    pending = st.session_state.get("focusly_pending_distraction")

    if pending:
        st.divider()
        st.subheader("What distracted you?")

        st.info(
            f"Detected {pending['label']} for "
            f"{pending['seconds'] / 60:.2f} minutes."
        )

        with st.form("automatic_distraction_form"):

            reason = st.selectbox(
                "Why were you distracted?",
                DISTRACTION_REASONS
            )

            intensity = st.slider(
                "Distraction intensity",
                1, 5, 3
            )

            notes = st.text_area("Additional notes")

            submitted = st.form_submit_button(
                "Save Distraction",
                type="primary"
            )

            if submitted:
                try:
                    db.add_distraction(
                        user_id=user_id,
                        label=pending["label"],
                        minutes=round(pending["seconds"] / 60, 2),
                        reason_category=reason,
                        intensity=intensity,
                        notes=notes.strip()
                    )

                    st.session_state.focusly_pending_distraction = None

                    st.success("Distraction saved successfully!")
                    st.rerun()

                except Exception as error:
                    st.error(f"Unable to save distraction: {error}")


def show_activity_monitor(user_id):

    st.divider()
    st.subheader("Intelligent Distraction Detection")

    enabled = st.checkbox(
        "Enable automatic monitoring",
        value=False,
        key="focusly_monitor_enabled"
    )

    selected_apps = st.multiselect(
        "Select distracting applications",
        DEFAULT_APPS,
        key="focusly_selected_apps"
    )

    custom_apps = st.text_input(
        "Additional application names",
        placeholder="Example: game.exe, app.exe"
    )

    selected_set = {
        app.lower() for app in selected_apps
    }

    selected_set.update({
        app.strip().lower()
        for app in custom_apps.split(",")
        if app.strip()
    })

    idle_threshold = st.select_slider(
        "Inactivity threshold",
        options=[30, 60, 90, 120, 180, 300],
        value=120,
        format_func=lambda x: f"{x} seconds"
    )

    st.caption(
        "Monitoring checks process names and inactivity only. "
        "No screenshots or keystrokes are collected."
    )

    monitor_activity(
        user_id,
        selected_set,
        idle_threshold,
        enabled
    )

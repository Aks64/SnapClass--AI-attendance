import streamlit as st
import numpy as np
import time
from PIL import Image

from src.ui.base_layout import (
    style_background_dashboard,
    style_base_layout
)
from src.components.header import header_dashboard
from src.components.footer import footer_dashboard
from src.pipelines.face_pipeline import (
    predict_attendance,
    get_face_embeddings,
    train_classifier
)
from src.pipelines.voice_pipeline import get_voice_embedding
from src.database.db import (
    get_all_students,
    create_student,
    get_student_subject,
    get_student_attendance,
    unenroll_student_from_subject
)
from src.components.subject_card import subject_card
from src.components.dialog_enroll import enroll_dialog

# =====================================================
# MERGED STUDENT DASHBOARD
# =====================================================
def student_dashboard():
    student_data = st.session_state.get("student_data")
    if not isinstance(student_data, dict):
        st.error("Student information not found.")
        return
        
    student_id = student_data.get("student_id")
    
    # Header Area
    top_c1, top_c2 = st.columns([3, 1], vertical_alignment="center")
    with top_c1:
        header_dashboard()
    with top_c2:
        st.subheader(f"Welcome, {student_data.get('name', 'Student')}")
        if st.button("Logout :material/backspace:", type="secondary", key="student_logout", use_container_width=True):
            st.session_state["student_data"] = None
            st.session_state["user_role"] = None
            st.session_state["is_logged_in"] = False
            st.session_state["show_registration"] = False
            st.session_state["registration_photo"] = None
            st.rerun()

    st.write("") 

    # Main Grid Layout Control
    c1, c2 = st.columns(2)
    with c1:
        st.header("Your Enrolled Subjects")
    with c2:
        if st.button("Enroll in Subject", type="primary", use_container_width=True): # Fixed width parameter
            enroll_dialog()
            
    st.divider()

    # Subjects & Attendance Logs Processing
    with st.spinner("Loading your Enrolled Subjects..."):
        subjects = get_student_subject(student_id) or []
        logs = get_student_attendance(student_id) or []
        
        stats_map = {}
        for log in logs:
            sid = log.get("subject_id")
            if not sid:
                continue
            if sid not in stats_map:
                stats_map[sid] = {"total": 0, "attended": 0}
            
            stats_map[sid]["total"] += 1
            if log.get("is_present"): # Fixed: logs.get to log.get
                stats_map[sid]["attended"] += 1

        if not subjects:
            st.info("You are not currently enrolled in any subjects.")
        else:
            cols = st.columns(2)
            for i, sub_node in enumerate(subjects):
                sub = sub_node.get("subjects", {})
                sid = sub.get("subject_id")
                stats = stats_map.get(sid, {"total": 0, "attended": 0})

                
                with cols[i % 2]:
                    # Combined the icon with the label text to match the 2-value structure (label, value)
                    subject_card(
                        name=sub.get("name", "Unknown"),
                        code=sub.get("subject_code", "N/A"),
                        section=sub.get("section", "N/A"), 
                        stats=[
                            ("✅ Total", stats["total"]),       # "✅ Total" is label, count is value
                            ("📆 Attended", stats["attended"])  # "📆 Attended" is label, count is value
                        ],
                        footer_callback=None
                    )

                    
                    # Unenroll action button rendered natively directly beneath the card layout
                    if st.button("Unenroll from this course", type="tertiary", key=f"unenroll_{sid}_{i}", use_container_width=True):
                        unenroll_student_from_subject(student_id, sid)
                        st.toast(f"Unrolled from {sub.get('name')} successfully")
                        time.sleep(0.5)
                        st.rerun()


    footer_dashboard()

# =====================================================
# STUDENT CAMERA & LOGIN SCREEN
# =====================================================
def student_screen():
    style_background_dashboard()
    style_base_layout()

    # Initialize session state defaults
    defaults = {
        "student_data": None,
        "user_role": None,
        "is_logged_in": False,
        "show_registration": False,
        "registration_photo": None,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value

    # Show dashboard only after a verified login
    if (
        st.session_state.get("is_logged_in") is True 
        and st.session_state.get("user_role") == "student" 
        and isinstance(st.session_state.get("student_data"), dict)
    ):
        student_dashboard()
        return

    # Header and navigation
    top_c1, top_c2 = st.columns([3, 1], vertical_alignment="center")
    with top_c1:
        header_dashboard()
    with top_c2:
        if st.button("Go back to Home :material/backspace:", type="secondary", key="loginbackbtn", use_container_width=True):
            st.session_state["login_type"] = None
            st.rerun()

    st.write("")
    st.header("Login using FaceID")
    st.write("Position your face in the center of the camera.")

    # -------------------------------------------------
    # FACE SCANNING
    # -------------------------------------------------
    photo_source = st.camera_input("Position your face at center", key="student_face_camera")

    if photo_source is not None:
        img = np.array(Image.open(photo_source).convert("RGB"))
        with st.spinner("AI is scanning your face..."):
            detected, all_ids, num_faces = predict_attendance(img)
            
            if num_faces == 0:
                st.warning("Face not found. Please try again.")
            elif num_faces > 1:
                st.warning("Multiple faces found. Please capture only one face.")
            elif detected:
                student_id = next(iter(detected.keys()))
                students = get_all_students() or []
                student = next((s for s in students if str(s.get("student_id")) == str(student_id)), None)
                
                if student is not None:
                    st.session_state["student_data"] = student
                    st.session_state["user_role"] = "student"
                    st.session_state["is_logged_in"] = True
                    st.session_state["show_registration"] = False
                    st.session_state["registration_photo"] = None
                    st.toast(f"Welcome back {student.get('name', 'Student')}!")
                    time.sleep(1)
                    st.rerun()
                else:
                    st.error("The matched student record was not found. Please try again.")
            else:
                # Unknown face: set up registration prompt hooks
                st.session_state["student_data"] = None
                st.session_state["user_role"] = None
                st.session_state["is_logged_in"] = False
                st.session_state["registration_photo"] = photo_source
                st.session_state["show_registration"] = True
                st.warning("Face not recognized. Please register below.")

    # -------------------------------------------------
    # NEW STUDENT REGISTRATION
    # -------------------------------------------------
    if st.session_state.get("show_registration"):
        with st.container(border=True):
            st.header("Register New Profile")
            new_name = st.text_input("Enter your name", placeholder="E.g. Aman Singh", key="registration_name")
            
            st.subheader("Optional: Voice Enrollment")
            st.info("You can record a voice sample for voice-based attendance.")
            audio_data = st.audio_input("Record a short phrase, such as 'I am present, my name is Aman'", key="registration_audio")

            if st.button("Create Account", type="primary", use_container_width=True, key="create_student_account"):
                if not new_name.strip():
                    st.warning("Please enter your name.")
                elif st.session_state.get("registration_photo") is None:
                    st.warning("Please capture your face first.")
                else:
                    with st.spinner("Creating your profile..."):
                        saved_photo = st.session_state["registration_photo"]
                        img = np.array(Image.open(saved_photo).convert("RGB"))
                        encodings = get_face_embeddings(img)
                        
                        if not encodings:
                            st.error("Could not capture facial features. Please take another photo.")
                        else:
                            face_embedding = encodings[0].tolist()
                            voice_embedding = None
                            
                            if audio_data is not None:
                                try:
                                    voice_embedding = get_voice_embedding(audio_data.getvalue())
                                except Exception as e:
                                    st.warning(f"Voice enrollment failed: {e}")
                            
                            try:
                                response = create_student(
                                    new_name.strip(), 
                                    face_embedding=face_embedding, 
                                    voice_embedding=voice_embedding
                                )
                                
                                 
                                if not response:
                                    st.error("Account creation failed. Please try again.")
                                else:
                                    train_classifier()
                                    new_student = None
                                    
                                    if isinstance(response, dict):
                                        new_student = response
                                    elif isinstance(response, list):
                                        new_student = response[0] if response else None
                                    else:
                                        records = get_all_students() or []
                                        for record in records:
                                            stored = record.get("face_embedding")
                                            if stored is None:
                                                continue
                                            try:
                                                stored = np.asarray(stored, dtype=float)
                                                target = np.asarray(face_embedding, dtype=float)
                                                if stored.shape == target.shape and np.allclose(stored, target):
                                                    new_student = record
                                                    break
                                            except (TypeError, ValueError):
                                                continue
                                                
                                    if not isinstance(new_student, dict):
                                        st.success("Account may have been created, but the saved student record could not be retrieved.")
                                    else:
                                        st.session_state["student_data"] = new_student
                                        st.session_state["user_role"] = "student"
                                        st.session_state["is_logged_in"] = True
                                        st.session_state["show_registration"] = False
                                        st.session_state["registration_photo"] = None
                                        st.toast(f"Profile created for {new_name.strip()}!")
                                        time.sleep(1)
                                        st.rerun()
                            except Exception as e:
                                st.error(f"Could not create the profile: {e}")

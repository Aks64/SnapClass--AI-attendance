import streamlit as st
from PIL import Image
from src.database.db import enroll_student_to_subject
from src.database.config import supabase

@st.dialog("Capture or Upload Photos for Attendance")
def add_photos_dialog():
    st.write("Add classroom photos to scan for attendance.")
    
    # Ensure session state variables exist
    if "attendance_images" not in st.session_state:
        st.session_state.attendance_images = []
    if "photo_tab" not in st.session_state:
        st.session_state.photo_tab = "camera"
    if "cam_counter" not in st.session_state:
        st.session_state.cam_counter = 0
    if "upload_counter" not in st.session_state:
        st.session_state.upload_counter = 0

    t1, t2 = st.columns(2)

    with t1:
        type_camera = "primary" if st.session_state.photo_tab == "camera" else "tertiary"
        if st.button("Camera", type=type_camera, use_container_width=True):
            st.session_state.photo_tab = "camera"
            st.rerun(scope="fragment")

    with t2:
        type_upload = "primary" if st.session_state.photo_tab == "upload" else "tertiary"
        if st.button("Upload Photos", type=type_upload, use_container_width=True):
            st.session_state.photo_tab = "upload"
            st.rerun(scope="fragment")

    # Tab 1: Camera Input
    if st.session_state.photo_tab == "camera":
        # Incrementing the key resets the camera widget after a photo is taken
        cam_photo = st.camera_input(
            "Take Snapshot", 
            key=f"dialog_cam_{st.session_state.cam_counter}"
        )
        if cam_photo:
            st.session_state.attendance_images.append(Image.open(cam_photo))
            st.session_state.cam_counter += 1
            st.toast("Photo captured successfully!")
            st.rerun(scope="fragment")

    # Tab 2: File Uploader
    if st.session_state.photo_tab == "upload":
        # Incrementing the key clears the uploader after files are processed
        uploaded_files = st.file_uploader(
            "Choose image files", 
            type=["jpg", "png", "jpeg"], 
            accept_multiple_files=True, 
            key=f"dialog_upload_{st.session_state.upload_counter}"
        )
        if uploaded_files:
            for f in uploaded_files:
                st.session_state.attendance_images.append(Image.open(f))
            st.session_state.upload_counter += 1
            st.toast(f"{len(uploaded_files)} photo(s) uploaded successfully!")
            st.rerun(scope="fragment")

    st.caption(f"Total photos added so far: **{len(st.session_state.attendance_images)}**")
    st.divider()

    # App-level rerun closes the dialog and updates the main page
    if st.button("Done", type="primary", use_container_width=True):
        st.rerun()

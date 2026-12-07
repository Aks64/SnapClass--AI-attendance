import streamlit as st
from src.database.db import create_subject, enroll_student_to_subject 
from src.database.config import supabase
import time

@st.dialog("Enroll in Subject")
def enroll_dialog():
    # Safety Check: Guard against missing session state data before running logic
    if "student_data" not in st.session_state or not st.session_state.student_data:
        st.error("Error: Student profile not found. Please log in again.")
        return

    st.write("Enter the subject code provided by your teacher to enroll")
    join_code = st.text_input("Subject Code", placeholder="Eg. CS101").strip()

    # FIXED: Replaced invalid width="stretch" with valid use_container_width=True
    if st.button("Enroll Now", type="primary", use_container_width=True):
        if join_code:
            res = supabase.table("subjects").select("subject_id, name, subject_code").eq("subject_code", join_code).execute()
            
            if res.data:
                subject = res.data[0]
                student_id = st.session_state.student_data["student_id"]
                
                check = supabase.table("subject_students").select("*").eq("subject_id", subject["subject_id"]).eq("student_id", student_id).execute()
                
                if check.data:
                    st.warning(f"You are already enrolled in {subject['name']}.")
                else:
                    enroll_student_to_subject(student_id, subject["subject_id"])
                    st.success(f"Successfully Enrolled in {subject['name']}! Welcome!")
                    time.sleep(1)
                    st.rerun() 
            else:
                # FIXED: Added fallback condition for invalid or typoed subject codes
                st.error("Invalid subject code. Please double-check with your teacher.")
        else:
            st.warning("Please enter a subject code.")

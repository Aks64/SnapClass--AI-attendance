from datetime import datetime
import pandas as pd
import streamlit as st
from src.database.config import supabase
from src.pipelines.voice_pipeline import process_bulk_audio


@st.dialog("Voice Attendance")
def voice_attendance_dialog(selected_subject_id):
    st.write("Record audio for AI attendance")
    audio_data = st.audio_input("Record classroom audio for attendance")

    if st.button("Analyze Audio", type="primary", use_container_width=True):
        if not audio_data:
            st.warning("Please record audio before analyzing.")
            return

        with st.spinner("Processing audio data..."):
            enrolled_res = (
                supabase.table("subject_students")
                .select("*, students(*)")
                .eq("subject_id", selected_subject_id)
                .execute()
            )
            enrolled_students = enrolled_res.data

            if not enrolled_students:
                st.warning("No students enrolled in this subject.")
                return

            candidates_dict = {
                int(s["students"]["student_id"]): s["students"]["voice_embedding"]
                for s in enrolled_students
                if s.get("students") and s["students"].get("voice_embedding")
            }

            if not candidates_dict:
                st.error("No enrolled students have a voice profile registered.")
                return

            audio_bytes = audio_data.read()
            detected_source = process_bulk_audio(audio_bytes, candidates_dict) or {}

            results, attendance_to_log = [], []
            current_timestamp = datetime.now().strftime("%Y-%m-%dT%H:%M:%S")

            for node in enrolled_students:
                student = node.get("students")
                if not student:
                    continue

                s_id = int(student["student_id"])
                raw_source = detected_source.get(s_id) or detected_source.get(str(s_id))
                is_present = bool(raw_source)

                if isinstance(raw_source, list):
                    source_display = ", ".join(str(x) for x in raw_source)
                elif is_present:
                    source_display = str(raw_source)
                else:
                    source_display = "-"

                results.append({
                    "Name": student["name"],
                    "ID": student["student_id"],
                    "Source": source_display,
                    "Status": "✅ Present" if is_present else "❌ Absent",
                })

                attendance_to_log.append({
                    "student_id": student["student_id"],
                    "subject_id": selected_subject_id,
                    "timestamp": current_timestamp,
                    "is_present": is_present,
                })

            # Save results in session_state so they survive the next button click
            st.session_state.voice_attendance_results = (
                pd.DataFrame(results),
                attendance_to_log,
            )

    # Render results and the Save button OUTSIDE the "Analyze Audio" block
    if st.session_state.get("voice_attendance_results"):
        st.divider()
        df_results, logs = st.session_state.voice_attendance_results
        st.dataframe(df_results, use_container_width=True)

        if st.button("Confirm & Save Attendance", type="primary", use_container_width=True):
            supabase.table("attendance_logs").insert(logs).execute()
            del st.session_state["voice_attendance_results"]
            st.success("Attendance saved!")
            st.rerun()

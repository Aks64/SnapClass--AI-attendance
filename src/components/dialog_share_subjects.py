import streamlit as st 
import segno 
import io 

@st.dialog("Share Class Link") 
def share_subject_dialog(subject_name, subject_code): 
    app_domain = "snapclass-main.streamlit.app" 
    join_url = f"{app_domain}/?join-code={subject_code}" 
    
    st.header("Scan to join") 
    
    # Generate the QR Code
    qr = segno.make(join_url) 
    out = io.BytesIO() 
    qr.save(out, kind="png", scale=10, border=1) 
    
    # CRITICAL FIX: Reset the stream pointer to the beginning
    out.seek(0)
    
    col1, col2 = st.columns(2) 
    with col1: 
        st.markdown("### Copy Link") 
        st.code(join_url, language="text") 
        st.code(subject_code, language="text") 
        st.info("Copy this Link to share on WhatsApp or Email") 
        
    with col2: 
        st.markdown("### Scan to join") 
        # Pass the seeked stream directly or use out.getvalue()
        st.image(out, use_container_width=True, caption="QR Code to Join Class")




     
    
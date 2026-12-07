import streamlit as st

def subject_card(name, code, section, stats=None, footer_callback=None):
    # Initialize the base HTML and properly close CSS strings
    html = f"""
    <div style="background:white; border-left:8px solid #EB459E; padding:25px; border-radius:20px; border:1px solid black; margin-bottom:20px;">
        <h3 style="margin:0; color:#1e293b; font-size:1.5rem;">{name}</h3>
        <p style="color:#64748b; margin:10px 0;">
            Code: <span style="background:#E0E3FF; color:#5865F2; padding:2px 8px; border-radius:5px;">{code}</span> | Section: {section}
        </p>
    """
    
    # Dynamically append stats if they exist
    if stats:
        html += '<div style="display:flex; gap:8px; flex-wrap:wrap; margin-bottom:15px;">'
        for label, value in stats:
            # Used single quotes around the style attribute to prevent Python syntax errors
            html += f'<div style="background:#EB459E10; color:#EB459E; padding:5px 12px; border-radius:12px; font-size:0.9rem;"><b>{value}</b> {label}</div>'
        html += '</div>'
        
    # Close the primary container div
    html += "</div>"
    
    # Render the container safely
    st.markdown(html, unsafe_allow_html=True)
    
    # Execute the footer action if provided
    if footer_callback:
        footer_callback()

import streamlit as st
from components.user_form import render_user_form
from components.document_upload import render_document_upload
from components.live_capture import render_live_capture
from components.verification import render_verification  # ADD THIS IMPORT

# Configure page
st.set_page_config(
    page_title="Facial ID Verification System",
    page_icon="🔐",
    layout="wide",
    initial_sidebar_state="expanded"
)

# API URL
API_URL = "http://localhost:8000"

# Initialize session state
if 'user_registered' not in st.session_state:
    st.session_state.user_registered = False
if 'documents_uploaded' not in st.session_state:
    st.session_state.documents_uploaded = False
if 'photo_captured' not in st.session_state:
    st.session_state.photo_captured = False
if 'user_data' not in st.session_state:
    st.session_state.user_data = None
if 'verification_complete' not in st.session_state:
    st.session_state.verification_complete = False
if 'verification_results' not in st.session_state:
    st.session_state.verification_results = None


def main():
    # Title
    st.title("🔐 Facial ID Verification System")
    st.markdown("---")
    
    # Sidebar for progress tracking
    with st.sidebar:
        st.header("Verification Progress")
        
        progress_steps = {
            "1. User Registration": st.session_state.user_registered,
            "2. Document Upload": st.session_state.documents_uploaded,
            "3. Live Photo Capture": st.session_state.photo_captured,
            "4. Facial Verification": st.session_state.verification_complete
        }
        
        for step, completed in progress_steps.items():
            if completed:
                st.success(f"✅ {step}")
            else:
                st.info(f"⏳ {step}")
        
        st.markdown("---")
        
        if st.session_state.user_registered and st.session_state.user_data:
            st.subheader("User Information")
            st.write(f"**Username:** {st.session_state.user_data.get('username', 'N/A')}")
            st.write(f"**Email:** {st.session_state.user_data.get('email', 'N/A')}")
        
        st.markdown("---")
        
        if st.button("🔄 Reset Session"):
            for key in list(st.session_state.keys()):
                del st.session_state[key]
            st.rerun()
    
    # Main content area
    
    # Step 1: User Registration
    if not st.session_state.user_registered:
        user_data = render_user_form(API_URL)
        if user_data:
            st.session_state.user_registered = True
            st.session_state.user_data = user_data
            st.rerun()
    
    # Step 2: Document Upload
    elif not st.session_state.documents_uploaded:
        st.success(f"✅ Welcome, {st.session_state.user_data['username']}!")
        
        if render_document_upload(API_URL, st.session_state.user_data['email']):
            st.session_state.documents_uploaded = True
            st.rerun()
    
    # Step 3: Live Photo Capture
    elif not st.session_state.photo_captured:
        st.success("✅ Documents uploaded successfully!")
        
        if render_live_capture(API_URL, st.session_state.user_data['email']):
            st.session_state.photo_captured = True
            st.rerun()
    
    # Step 4: Verification - THIS IS THE FIX
    elif not st.session_state.verification_complete:
        st.success("✅ Live photo captured successfully!")
        st.info("📋 Ready to verify your identity")
        
        # Call the verification component
        render_verification(API_URL, st.session_state.user_data['email'])
    
    # All steps completed
    else:
        st.success("🎉 Verification Process Complete!")
        st.balloons()
        
        # Show verification results summary
        if st.session_state.verification_results:
            overall_status = st.session_state.verification_results.get('overall_status', 'unknown')
            
            if overall_status == 'passed':
                st.success("✅ Identity Verification PASSED")
            else:
                st.error("❌ Identity Verification FAILED")
        
        st.markdown("---")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            if st.button("📋 View Uploaded Files", use_container_width=True):
                import requests
                try:
                    response = requests.get(
                        f"{API_URL}/api/v1/document/list/{st.session_state.user_data['email']}"
                    )
                    if response.status_code == 200:
                        data = response.json()['data']
                        
                        st.subheader("Uploaded Documents")
                        for doc in data['uploaded_documents']:
                            st.write(f"📄 {doc['filename']} - {doc['file_size'] / 1024:.2f} KB")
                        
                        st.subheader("Live Photos")
                        for photo in data['live_photos']:
                            st.write(f"📸 {photo['filename']}")
                except Exception as e:
                    st.error(f"Error fetching files: {str(e)}")
        
        with col2:
            if st.button("🔍 View Verification Results", use_container_width=True):
                # Show results again
                st.session_state.verification_complete = False
                st.rerun()
        
        with col3:
            if st.button("🔄 Start New Verification", use_container_width=True):
                for key in list(st.session_state.keys()):
                    del st.session_state[key]
                st.rerun()


if __name__ == "__main__":
    main()
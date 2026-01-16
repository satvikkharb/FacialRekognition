import streamlit as st
import requests
from datetime import datetime


def render_verification(api_url: str, email: str):
    """Render verification interface and results"""
    st.header("🔍 Facial Verification")
    st.write("Click the button below to verify your live photo against uploaded documents")
    
    col1, col2 = st.columns([1, 1])
    
    with col1:
        if st.button("🚀 Start Verification", type="primary", use_container_width=True):
            with st.spinner("Verifying... This may take a moment"):
                try:
                    response = requests.post(
                        f"{api_url}/api/v1/verification/verify",
                        json={"email": email}
                    )
                    
                    if response.status_code == 200:
                        results = response.json()
                        st.session_state.verification_results = results
                        st.session_state.verification_complete = True
                        st.rerun()
                    else:
                        error_detail = response.json().get('detail', 'Unknown error')
                        st.error(f"❌ Verification failed: {error_detail}")
                
                except Exception as e:
                    st.error(f"❌ Error during verification: {str(e)}")
    
    with col2:
        if st.button("📊 Load Previous Results", use_container_width=True):
            try:
                response = requests.get(
                    f"{api_url}/api/v1/verification/results/{email}"
                )
                
                if response.status_code == 200:
                    results = response.json()
                    st.session_state.verification_results = results
                    st.session_state.verification_complete = True
                    st.rerun()
                else:
                    st.warning("No previous verification results found")
            
            except Exception as e:
                st.error(f"❌ Error loading results: {str(e)}")
    
    st.markdown("---")
    
    # Display results if available
    if st.session_state.get('verification_complete') and st.session_state.get('verification_results'):
        display_verification_results(st.session_state.verification_results)


def display_verification_results(results: dict):
    """Display detailed verification results"""
    
    # Overall Status
    st.subheader("📋 Verification Results")
    
    overall_status = results.get('overall_status', 'unknown')
    
    if overall_status == 'passed':
        st.success("✅ VERIFICATION PASSED")
    else:
        st.error("❌ VERIFICATION FAILED")
    
    # Summary Statistics
    st.markdown("### Summary")
    
    col1, col2, col3, col4 = st.columns(4)
    
    summary = results.get('summary', {})
    
    with col1:
        st.metric("Total Documents", summary.get('total_documents', 0))
    
    with col2:
        st.metric("Passed", summary.get('documents_passed', 0), delta_color="normal")
    
    with col3:
        st.metric("Failed", summary.get('documents_failed', 0), delta_color="inverse")
    
    with col4:
        faces_detected = summary.get('faces_detected_in_live_photo', 0)
        st.metric("Live Photo Face", "✓" if faces_detected > 0 else "✗")
    
    # Live Photo Status
    st.markdown("### Live Photo")
    live_photo = results.get('live_photo', 'N/A')
    live_photo_status = results.get('live_photo_status', 'unknown')
    
    if live_photo_status == 'face_detected':
        st.success(f"✅ Face detected in live photo: **{live_photo}**")
    else:
        st.error(f"❌ {live_photo_status}: {live_photo}")
    
    # Document-by-Document Results
    st.markdown("### Document Verification Details")
    
    documents = results.get('documents', [])
    
    if not documents:
        st.info("No documents were verified")
        return
    
    for idx, doc in enumerate(documents, 1):
        with st.expander(f"📄 Document {idx}: {doc['document_name']}", expanded=True):
            doc_status = doc.get('status', 'unknown')
            
            # Status badge
            if doc_status == 'passed':
                st.success("✅ PASSED")
            else:
                st.error("❌ FAILED")
            
            # Document details
            col1, col2 = st.columns(2)
            
            with col1:
                st.write(f"**File Type:** {doc.get('file_type', 'N/A')}")
                st.write(f"**Faces Detected:** {doc.get('faces_detected', 0)}")
            
            with col2:
                if doc.get('error'):
                    st.warning(f"⚠️ **Error:** {doc['error']}")
            
            # Verification details
            verification_details = doc.get('verification_details')
            
            if verification_details:
                st.markdown("**Verification Metrics:**")
                
                metric_col1, metric_col2, metric_col3 = st.columns(3)
                
                with metric_col1:
                    match = verification_details.get('match', False)
                    st.metric("Match", "YES" if match else "NO")
                
                with metric_col2:
                    confidence = verification_details.get('confidence', 0)
                    st.metric("Confidence", f"{confidence}%")
                
                with metric_col3:
                    distance = verification_details.get('distance', 0)
                    st.metric("Distance", f"{distance:.4f}")
                
                # Progress bar for confidence
                confidence_value = verification_details.get('confidence', 0) / 100
                st.progress(confidence_value)
                
                # Threshold info
                threshold = verification_details.get('threshold', 0.6)
                st.caption(f"Match threshold: {threshold} | Lower distance = better match")
    
    # Timestamp
    verification_time = results.get('verification_timestamp', 'N/A')
    st.caption(f"Verification completed at: {verification_time}")
    
    # Download results as JSON
    st.markdown("---")
    
    import json
    results_json = json.dumps(results, indent=2)
    
    st.download_button(
        label="📥 Download Results as JSON",
        data=results_json,
        file_name=f"verification_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
        mime="application/json"
    )
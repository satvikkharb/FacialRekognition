import streamlit as st
import requests


def render_document_upload(api_url: str, email: str):
    """Render document upload interface"""
    st.header("Document Upload")
    st.write("Upload your government-issued ID documents (Aadhar card, Emirates ID, etc.)")
    
    uploaded_files = st.file_uploader(
        "Choose document files",
        type=['pdf', 'png', 'jpg', 'jpeg'],
        accept_multiple_files=True,
        help="Supported formats: PDF, PNG, JPG, JPEG (Max 10MB per file)"
    )
    
    if uploaded_files:
        st.write(f"📄 {len(uploaded_files)} file(s) selected")
        
        for file in uploaded_files:
            st.write(f"- {file.name} ({file.size / 1024:.2f} KB)")
    
    if st.button("Upload Documents", disabled=not uploaded_files, type="primary"):
        if not uploaded_files:
            st.warning("Please select at least one document to upload")
            return False
        
        with st.spinner("Uploading documents..."):
            try:
                # Prepare files for upload
                files = [("files", (file.name, file.getvalue(), file.type)) for file in uploaded_files]
                data = {"email": email}
                
                response = requests.post(
                    f"{api_url}/api/v1/document/upload",
                    files=files,
                    data=data
                )
                
                if response.status_code == 200:
                    uploaded_data = response.json()
                    st.success(f"✅ Successfully uploaded {len(uploaded_data)} document(s)!")
                    
                    with st.expander("View uploaded files"):
                        for doc in uploaded_data:
                            st.write(f"📄 **{doc['filename']}** - {doc['file_size'] / 1024:.2f} KB")
                    
                    return True
                else:
                    error_detail = response.json().get('detail', 'Unknown error')
                    st.error(f"❌ Upload failed: {error_detail}")
                    return False
            
            except Exception as e:
                st.error(f"❌ Error uploading documents: {str(e)}")
                return False
    
    return False
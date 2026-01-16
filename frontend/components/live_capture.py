import streamlit as st
import requests
import base64
from PIL import Image
import io


def render_live_capture(api_url: str, email: str):
    """Render live photo capture interface with camera OR upload option"""
    st.header("📸 Live Photo Capture")
    st.write("Choose one of the following options to provide your live photo")
    
    # Create tabs for different input methods
    tab1, tab2 = st.tabs(["📷 Use Camera", "📁 Upload Photo"])
    
    # Tab 1: Camera Input
    with tab1:
        st.info("💡 **Tip:** Ensure good lighting and face the camera directly")
        camera_photo = st.camera_input("Take a photo using your camera")
        
        if camera_photo:
            # Display captured photo
            st.image(camera_photo, caption="Captured Photo", use_container_width=True)
            
            # Validate image quality warning
            st.warning("⚠️ Make sure your face is clearly visible and well-lit")
            
            if st.button("✅ Submit Camera Photo", type="primary", key="camera_submit"):
                return process_and_upload_photo(camera_photo, email, api_url, "camera")
    
    # Tab 2: File Upload
    with tab2:
        st.info("💡 **Upload a clear, recent photo of yourself**")
        st.markdown("""
        **Requirements:**
        - Clear, front-facing photo
        - Good lighting
        - Face clearly visible
        - Formats: JPG, JPEG, PNG
        """)
        
        uploaded_file = st.file_uploader(
            "Choose a photo file",
            type=['jpg', 'jpeg', 'png'],
            help="Upload a clear photo of your face"
        )
        
        if uploaded_file:
            # Display uploaded photo
            st.image(uploaded_file, caption="Uploaded Photo", use_container_width=True)
            
            if st.button("✅ Submit Uploaded Photo", type="primary", key="upload_submit"):
                return process_and_upload_photo(uploaded_file, email, api_url, "upload")
    
    return False


def process_and_upload_photo(photo_file, email: str, api_url: str, source: str):
    """Process and upload photo to backend"""
    with st.spinner(f"Processing and uploading {source} photo..."):
        try:
            # Convert image to base64
            image = Image.open(photo_file)
            
            # Optional: Enhance image quality
            # Convert to RGB if needed
            if image.mode != 'RGB':
                image = image.convert('RGB')
            
            # Resize if too large (max 1920px width)
            max_width = 1920
            if image.width > max_width:
                ratio = max_width / image.width
                new_size = (max_width, int(image.height * ratio))
                image = image.resize(new_size, Image.Resampling.LANCZOS)
            
            # Save as high-quality JPEG
            buffered = io.BytesIO()
            image.save(buffered, format="JPEG", quality=95)
            img_base64 = base64.b64encode(buffered.getvalue()).decode()
            
            # Send to backend
            response = requests.post(
                f"{api_url}/api/v1/document/live-photo",
                data={
                    "email": email,
                    "image_data": img_base64
                }
            )
            
            if response.status_code == 200:
                photo_data = response.json()
                st.success(f"✅ Photo uploaded successfully!")
                st.write(f"📸 Saved as: {photo_data['filename']}")
                st.balloons()
                return True
            else:
                error_detail = response.json().get('detail', 'Unknown error')
                st.error(f"❌ Photo upload failed: {error_detail}")
                return False
        
        except Exception as e:
            st.error(f"❌ Error processing photo: {str(e)}")
            return False
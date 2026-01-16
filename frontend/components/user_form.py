import streamlit as st
import requests


def render_user_form(api_url: str):
    """Render user registration form"""
    st.header("User Registration")
    st.write("Please enter your details to begin the verification process")
    
    with st.form("user_registration"):
        username = st.text_input(
            "Username",
            placeholder="Enter your username",
            help="At least 3 characters, alphanumeric with hyphens/underscores"
        )
        
        email = st.text_input(
            "Email",
            placeholder="Enter your email address",
            help="A valid email address"
        )
        
        submitted = st.form_submit_button("Register")
        
        if submitted:
            if not username or not email:
                st.error("Please fill in all fields")
                return None
            
            # Validate and register user
            with st.spinner("Registering user..."):
                try:
                    response = requests.post(
                        f"{api_url}/api/v1/user/register",
                        json={"username": username, "email": email}
                    )
                    
                    if response.status_code == 200:
                        user_data = response.json()
                        st.success(f"✅ Registration successful! User folder created at: {user_data['folder_path']}")
                        return user_data
                    else:
                        error_detail = response.json().get('detail', 'Unknown error')
                        st.error(f"❌ Registration failed: {error_detail}")
                        return None
                
                except Exception as e:
                    st.error(f"❌ Error connecting to server: {str(e)}")
                    return None
    
    return None
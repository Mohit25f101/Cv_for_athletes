import streamlit as st
import plotly.express as px
import pandas as pd
import numpy as np
import tracker  # IMPORTING YOUR ENGINE
import os
import json
import time
import tempfile

# --- 1. CONFIG MUST BE FIRST ---
st.set_page_config(page_title="AI Match Intel", layout="wide", page_icon="⚽")

# --- 2. LOAD DATA FUNCTIONS ---
def get_data():
    """
    Logic: If we have processed data in session_state (from upload), use it.
    Otherwise, try to load 'mock_data.json' for testing/demo purposes.
    """
    if 'data' in st.session_state and st.session_state['data'] is not None:
        return st.session_state['data']
    
    # Fallback to mock data if no video uploaded yet
    try:
        with open('mock_data.json', 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        st.error("⚠️ No data available. Please upload a video first!")
        st.stop()

# --- 3. SESSION STATE SETUP ---
if 'page' not in st.session_state:
    st.session_state.page = "Upload Match"
if 'data' not in st.session_state:
    st.session_state.data = None

if 'csv_data' not in st.session_state:
    st.session_state.csv_data = None
# --- 4. SIDEBAR NAVIGATION ---
st.sidebar.title("⚽ Match Intel")

def nav_callback():
    st.session_state.page = st.session_state.nav_selection

page = st.sidebar.radio(
    "Navigate", 
    ["Upload Match", "Live Dashboard", "Player Analysis"], 
    key="nav_selection",
    on_change=nav_callback
)

st.sidebar.markdown("---")
st.sidebar.info("System Status: **Online** 🟢")

# Custom CSS for Pro Look
st.markdown("""
    <style>
    .stMetric {
        background-color: #0E1117;
        padding: 15px;
        border-radius: 5px;
        border: 1px solid #262730;
    }
    </style>
    """, unsafe_allow_html=True)


# --- PAGE 1: UPLOAD ---
# =========================================================
# PAGE 1: UPLOAD & PROCESS
# =========================================================
if st.session_state.page == "Upload Match":
    st.header("📤 Upload Match Footage")
    uploaded_file = st.file_uploader("Drop MP4/MOV here", type=["mp4", "mov"])
    
    if uploaded_file is not None:
        if st.button("🚀 Start AI Processing"):
            with st.spinner("🧠 AI Engine Running... Tracking Players & Calculating Physics..."):
                
                # A. Save Uploaded File Temporarily
                tfile = tempfile.NamedTemporaryFile(delete=False, suffix='.mp4') 
                tfile.write(uploaded_file.read())
                tfile.close() 
                
                video_path = tfile.name
                
                try:
                    # --- CRITICAL FIX HERE ---
                    # Tracker ab (JSON, DataFrame) return karta hai.
                    # Humein unhein alag-alag variables mein pakadna hai.
                    
                    processed_json, processed_df = tracker.process_video_logic(video_path)
                    
                    if processed_json:
                        # C. Store Results in Session State
                        st.session_state.data = processed_json      # Sirf JSON yahan jayega
                        st.session_state.csv_data = processed_df    # DataFrame alag jagah jayega
                        
                        st.success("Analysis Complete!")
                        time.sleep(1)
                        
                        # D. Auto-Navigate to Dashboard
                        st.session_state.page = "Live Dashboard"
                        st.rerun()
                    else:
                        st.error("No players detected. Try a clearer video.")
                        
                except Exception as e:
                    st.error(f"Processing Error: {e}")
                finally:
                    if os.path.exists(video_path):
                        os.remove(video_path)
                        
# --- PAGE 2: DASHBOARD ---
elif st.session_state.page == "Live Dashboard":
    data = get_data() # Gets real data if available
    
    st.header("📊 Team Performance Dashboard")
    
   # Top Row Metrics
    c1, c2, c3 = st.columns(3)
    
    # FIX: Convert string to float, round it, then back to string
    dist_val = float(data['match_summary']['total_distance'].split(' ')[0])
    speed_val = float(data['match_summary']['avg_speed'].split(' ')[0])
    
    c1.metric("Total Distance", f"{round(dist_val, 2)} km", "+2.4%")
    c2.metric("Avg Speed", f"{round(speed_val, 2)} km/h", "-1.2%")
    c3.metric("Possession", data['match_summary']['possession'], "+5%")
    st.markdown("---")

    # Layout: Left (Momentum) | Right (Possession)
    g_col1, g_col2 = st.columns([2, 1]) 

    with g_col1:
        st.subheader("🔥 Match Momentum")
        # Check if momentum data exists
        if 'momentum_data' in data and data['momentum_data']:
            df = pd.DataFrame(data['momentum_data'])
            fig = px.area(df, x='minute', y='value', template="plotly_dark")
            fig.update_traces(line_color='#00FF7F', fill='tozeroy')
            fig.update_layout(
                plot_bgcolor="rgba(0,0,0,0)", 
                paper_bgcolor="rgba(0,0,0,0)",
                xaxis=dict(showgrid=False, title="Time (Frames)"),
                yaxis=dict(showgrid=True, gridcolor='#333333'),
                height=300
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.warning("Not enough data for momentum graph.")

    with g_col2:
        st.subheader("⚽ Possession")
        poss_data = pd.DataFrame({
            "Team": ["Hero Team", "Opponent"],
            "Possession": [55, 45] # Static for now
        })
        fig_pie = px.pie(poss_data, values='Possession', names='Team', hole=0.5, 
                         color_discrete_sequence=['#00FF7F', '#FF4B4B']) 
        fig_pie.update_layout(
            plot_bgcolor="rgba(0,0,0,0)", 
            paper_bgcolor="rgba(0,0,0,0)",
            showlegend=True,
            height=300
        )
        st.plotly_chart(fig_pie, use_container_width=True)

        # ... Dashboard graphs ke baad ...
    st.markdown("---")
    
    # Prepare CSV for download
    csv_data = pd.DataFrame.from_dict(data['players'], orient='index')
    csv = csv_data.to_csv().encode('utf-8')
    
    st.download_button(
        label="📥 Download Match Report (CSV)",
        data=csv,
        file_name='match_analysis.csv',
        mime='text/csv',
    )

# --- PAGE 3: PLAYER ANALYSIS ---
elif st.session_state.page == "Player Analysis":
    data = get_data()
    st.header("👤 Player Deep-Dive")
    
    if not data['players']:
        st.warning("No players found in analysis.")
        st.stop()
        
    # Dropdown populated from data
    player_names = list(data['players'].keys())
    selected_player = st.selectbox("Select Player to Analyze", player_names)
    
    # Get stats for selected player
    p_stats = data['players'][selected_player]
    
    col_left, col_right = st.columns([1, 2])
    
    with col_left:
        st.subheader("Physical Metrics")
        # FIX: Round values explicitly
        dist_p = round(float(p_stats['distance']), 2)
        speed_p = round(float(p_stats['speed']), 2)
        
        st.write(f"**🏃 Distance Covered:** {dist_p} m")
        st.write(f"**⚡ Top Speed:** {speed_p} km/h")
        
        st.write("**🔋 Fatigue Level:**")
        st.progress(p_stats['fatigue'] / 100)
        st.caption(f"{p_stats['fatigue']}% Fatigue Accumulation")
        
    with col_right:
        st.subheader("📍 Tactico Heatmap")
        
        # --- HEATMAP INTEGRATION ---
        # If real data exists, use it. Else fallback to empty.
        if 'heatmap_x' in p_stats and len(p_stats['heatmap_x']) > 0:
            x_data = p_stats['heatmap_x']
            y_data = p_stats['heatmap_y']
        else:
            x_data = [50]
            y_data = [30]
        
        # Create Density Heatmap with Plotly
        fig_heat = px.density_heatmap(
            x=x_data, y=y_data, 
            nbinsx=20, nbinsy=20, 
            color_continuous_scale='ylgn_r', 
            range_x=[0, 100], range_y=[0, 60]
        )
        
        # Draw Pitch Overlay
        fig_heat.update_layout(
            shapes=[
                dict(type="rect", x0=0, y0=0, x1=100, y1=60, line=dict(color="white", width=2), layer="above"),
                dict(type="line", x0=50, y0=0, x1=50, y1=60, line=dict(color="white", width=2), layer="above"),
                dict(type="circle", x0=40, y0=20, x1=60, y1=40, line=dict(color="white", width=2), layer="above"),
                dict(type="rect", x0=0, y0=15, x1=15, y1=45, line=dict(color="white", width=2), layer="above"),
                dict(type="rect", x0=85, y0=15, x1=100, y1=45, line=dict(color="white", width=2), layer="above")
            ],
            plot_bgcolor="#1f5e28",
            paper_bgcolor="rgba(0,0,0,0)",
            xaxis=dict(visible=False, range=[-5, 105]), 
            yaxis=dict(visible=False, range=[-5, 65]),
            margin=dict(l=10, r=10, t=10, b=10),
            height=400
        )
        st.plotly_chart(fig_heat, use_container_width=True)
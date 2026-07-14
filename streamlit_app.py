import sys
import os
import json
import time
import streamlit as st

# Add simulator folder to path for importing
sys.path.append(os.path.join(os.path.dirname(__file__), 'src', 'simulator'))
from env_loader import load_env
load_env()

from engine import InterviewSimulator
from detector import CandidateDetector

# Page configuration
st.set_page_config(
    page_title="Sherlock AI Candidate Detector Dashboard",
    page_icon="🕵️‍♂️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom Premium Styling
st.markdown("""
<style>
    /* Dark Theme Core overrides */
    .stApp {
        background-color: #090d16;
        color: #f3f4f6;
    }
    
    /* Custom CSS containers */
    .main-title {
        font-size: 2.2rem;
        font-weight: 700;
        letter-spacing: 0.5px;
        background: linear-gradient(135deg, #6366f1 0%, #10b981 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0px;
    }
    .sub-title {
        color: #9ca3af;
        font-size: 0.95rem;
        margin-bottom: 1.5rem;
    }
    
    .glass-card {
        background: rgba(17, 24, 39, 0.65);
        backdrop-filter: blur(12px);
        border: 1px solid rgba(255, 255, 255, 0.07);
        border-radius: 12px;
        padding: 1.2rem;
        margin-bottom: 1rem;
        box-shadow: 0 4px 20px rgba(0,0,0,0.3);
    }
    
    .participant-row {
        background: rgba(255, 255, 255, 0.02);
        border: 1px solid rgba(255, 255, 255, 0.07);
        border-radius: 8px;
        padding: 0.8rem 1rem;
        margin-bottom: 0.6rem;
        display: flex;
        justify-content: space-between;
        align-items: center;
        transition: transform 0.2s;
    }
    .participant-row:hover {
        transform: translateY(-1px);
        background: rgba(255, 255, 255, 0.04);
        border-color: rgba(255, 255, 255, 0.12);
    }
    .row-leader {
        border-left: 4px solid #10b981 !important;
        background: rgba(16, 185, 129, 0.03) !important;
    }
    
    .transcript-bubble {
        background: rgba(255, 255, 255, 0.02);
        border: 1px solid rgba(255, 255, 255, 0.07);
        border-radius: 10px;
        padding: 0.6rem 0.9rem;
        margin-bottom: 0.6rem;
    }
    .bubble-candidate {
        background: rgba(99, 102, 241, 0.06);
        border-color: rgba(99, 102, 241, 0.2);
    }
    
    .status-badge {
        font-size: 0.75rem;
        font-weight: 600;
        padding: 0.15rem 0.5rem;
        border-radius: 12px;
        background: rgba(99, 102, 241, 0.15);
        color: #818cf8;
        border: 1px solid rgba(99, 102, 241, 0.25);
    }
</style>
""", unsafe_allow_html=True)

# Main Titles
st.markdown("<h1 class='main-title'>SHERLOCK AI</h1>", unsafe_allow_html=True)
st.markdown("<p class='sub-title'>Real-Time Interview Candidate Identification Dashboard</p>", unsafe_allow_html=True)

# Sidebar configurations
st.sidebar.markdown("### ⚙️ Simulation Controls")

scenarios_dir = os.path.join(os.path.dirname(__file__), 'src', 'simulator', 'scenarios')
available_scenarios = ['macbook_pro', 'nickname', 'silent_observer']

selected_scenario = st.sidebar.selectbox(
    "Select Scenario:",
    available_scenarios,
    format_func=lambda x: x.replace('_', ' ').title() + " Case"
)

playback_speed = st.sidebar.slider(
    "Playback Speed:",
    min_value=1.0,
    max_value=20.0,
    value=5.0,
    step=1.0,
    format="%fx"
)

# Load scenario data
scenario_file = os.path.join(scenarios_dir, f"{selected_scenario}.json")
with open(scenario_file, 'r', encoding='utf-8') as f:
    scenario_data = json.load(f)

# Sidebar metadata summary
metadata = scenario_data["metadata"]
st.sidebar.markdown("---")
st.sidebar.markdown(f"**Target Candidate:** `{metadata.get('candidateName')}`")
st.sidebar.markdown(f"**Target Email:** `{metadata.get('candidateEmail')}`")
st.sidebar.markdown(f"**Interviewers:** `{', '.join(metadata.get('interviewers', []))}`")

# Main Page Layout (3 Columns)
col1, col2, col3 = st.columns([1.1, 1.2, 1.1])

with col1:
    st.markdown("### 👤 Participants List")
    participants_placeholder = st.empty()

with col2:
    st.markdown("### 🎙️ Live Dialogue Stream")
    transcript_placeholder = st.empty()

with col3:
    st.markdown("### 📊 Suspect Analysis")
    analysis_placeholder = st.empty()
    st.markdown("### 📈 Confidence History")
    chart_placeholder = st.empty()

# Footer / Metrics Panel
st.markdown("---")
metrics_placeholder = st.empty()

# Button to trigger simulation run
start_sim = st.sidebar.button("▶ Start Simulation", use_container_width=True)

# Helper to clean multi-line HTML indentation to prevent markdown block parsing
def clean_html(html_str):
    return "\n".join(line.strip() for line in html_str.split("\n"))

# Function to render current predictions and state
def render_dashboard(current_time_ms, events_processed, predictions, active_participants, transcript_lines, history_data=None):
    # 1. Render Participants List
    p_html = "<div class='glass-card'>"
    if not predictions:
        p_html += "<p style='color: #9ca3af; text-align: center; padding: 2rem;'>Start simulation to see participants.</p>"
    else:
        # Find current candidate leader
        leader_id = None
        max_conf = -1.0
        for pid, pred in predictions.items():
            if pred["confidence"] > max_conf:
                max_conf = pred["confidence"]
                leader_id = pid
                
        for pid, pred in predictions.items():
            is_leader = (pid == leader_id and max_conf > 0.0)
            row_class = "participant-row row-leader" if is_leader else "participant-row"
            
            p_obj = active_participants.get(pid, {})
            video_status = "📹 Video ON" if p_obj.get("webcamOn") else "❌ Video OFF"
            mic_status = "🎙️ Speaking" if p_obj.get("isSpeaking") else "🔇 Silent"
            
            p_html += f"""
            <div class='{row_class}'>
                <div>
                    <strong style='font-size: 0.95rem;'>{pred['displayName'] or 'Connecting...'}</strong><br/>
                    <span style='font-size: 0.75rem; color: #9ca3af; font-family: monospace;'>ID: {pid} | {video_status} | {mic_status}</span>
                </div>
                <div style='font-size: 1.1rem; font-weight: 700; color: {"#10b981" if pred["confidence"] > 0.7 else "#f59e0b" if pred["confidence"] > 0.3 else "#9ca3af"};'>
                    {int(pred['confidence']*100)}%
                </div>
            </div>
            """
    p_html += "</div>"
    participants_placeholder.markdown(clean_html(p_html), unsafe_allow_html=True)

    # 2. Render Dialogue Stream
    t_html = "<div class='glass-card' style='height: 380px; overflow-y: auto; display: flex; flex-direction: column-reverse;'>"
    if not transcript_lines:
        t_html += "<p style='color: #9ca3af; text-align: center; padding: 2rem;'>Waiting for dialogue events...</p>"
    else:
        # Find leader name to style candidate bubbles
        leader_id = None
        max_conf = -1.0
        for pid, pred in predictions.items():
            if pred["confidence"] > max_conf:
                max_conf = pred["confidence"]
                leader_id = pid
                
        for line in reversed(transcript_lines):
            is_candidate = (line["pid"] == leader_id)
            bubble_class = "transcript-bubble bubble-candidate" if is_candidate else "transcript-bubble"
            t_html += f"""
            <div class='{bubble_class}'>
                <div style='display: flex; justify-content: space-between; font-size: 0.75rem; margin-bottom: 0.2rem;'>
                    <span style='color: #6366f1; font-weight: 600;'>{line['name']}</span>
                    <span style='color: #9ca3af; font-family: monospace;'>T+{line['time']:.1f}s</span>
                </div>
                <div style='font-size: 0.85rem;'>"{line['text']}"</div>
            </div>
            """
    t_html += "</div>"
    transcript_placeholder.markdown(clean_html(t_html), unsafe_allow_html=True)

    # 3. Render Suspect Analysis
    leader_name = "None"
    leader_conf = 0.0
    leader_id = "No active session"
    signals = {"name": 0.0, "webcam": 0.0, "speaking": 0.0, "semantic": 0.0}
    explanations = ["No active candidate analysis."]

    if predictions:
        # Find max confidence
        max_conf = -1.0
        for pid, pred in predictions.items():
            if pred["confidence"] > max_conf:
                max_conf = pred["confidence"]
                leader_id = pid
        
        if leader_id and max_conf > 0.0:
            leader_pred = predictions[leader_id]
            leader_name = leader_pred["displayName"]
            leader_conf = leader_pred["confidence"]
            signals = leader_pred["signals"]
            explanations = leader_pred["explanations"]

    a_html = f"""
    <div class='glass-card'>
        <div style='text-align: center; margin-bottom: 1rem;'>
            <span style='font-size: 0.75rem; color: #9ca3af; font-weight: 600; letter-spacing: 0.5px;'>IDENTIFIED LEADER</span>
            <h2 style='color: #10b981; font-size: 1.5rem; margin-top: 0.1rem; margin-bottom: 0.1rem;'>{leader_name}</h2>
            <span style='font-size: 0.75rem; color: #9ca3af; font-family: monospace;'>{leader_id}</span>
        </div>
        <div style='background: rgba(255,255,255,0.02); padding: 0.8rem; border-radius: 8px; border: 1px solid rgba(255,255,255,0.05); margin-bottom: 1rem;'>
            <div style='display:flex; justify-content:space-between; font-size:0.8rem; margin-bottom:0.15rem;'>
                <span>Name Matching</span>
                <span>{int(signals['name']*100)}%</span>
            </div>
            <div style='height:4px; background:rgba(255,255,255,0.05); border-radius:2px; overflow:hidden; margin-bottom:0.5rem;'>
                <div style='height:100%; width:{signals['name']*100}%; background-color:#6366f1;'></div>
            </div>
            
            <div style='display:flex; justify-content:space-between; font-size:0.8rem; margin-bottom:0.15rem;'>
                <span>Webcam ON duration</span>
                <span>{int(signals['webcam']*100)}%</span>
            </div>
            <div style='height:4px; background:rgba(255,255,255,0.05); border-radius:2px; overflow:hidden; margin-bottom:0.5rem;'>
                <div style='height:100%; width:{signals['webcam']*100}%; background-color:#8b5cf6;'></div>
            </div>
            
            <div style='display:flex; justify-content:space-between; font-size:0.8rem; margin-bottom:0.15rem;'>
                <span>Conversational Share</span>
                <span>{int(signals['speaking']*100)}%</span>
            </div>
            <div style='height:4px; background:rgba(255,255,255,0.05); border-radius:2px; overflow:hidden; margin-bottom:0.5rem;'>
                <div style='height:100%; width:{signals['speaking']*100}%; background-color:#10b981;'></div>
            </div>
            
            <div style='display:flex; justify-content:space-between; font-size:0.8rem; margin-bottom:0.15rem;'>
                <span>Semantic Analysis</span>
                <span>{int(signals['semantic']*100)}%</span>
            </div>
            <div style='height:4px; background:rgba(255,255,255,0.05); border-radius:2px; overflow:hidden;'>
                <div style='height:100%; width:{signals['semantic']*100}%; background-color:#f59e0b;'></div>
            </div>
        </div>
        <div style='font-size:0.8rem; color:#9ca3af;'>
            <strong style='color:#f3f4f6;'>Explanations:</strong>
            <ul style='margin-top: 0.3rem; padding-left: 1.2rem; list-style-type: square;'>
    """
    for exp in explanations:
        a_html += f"<li style='margin-bottom: 0.2rem;'>{exp}</li>"
    a_html += "</ul></div></div>"
    analysis_placeholder.markdown(clean_html(a_html), unsafe_allow_html=True)

    # 4. Render evaluation stats
    accuracy = "-"
    speed_txt = "-"
    uncertainty_txt = "Low"
    
    # Calculate detection metrics
    detected_time = None
    if predictions:
        for pid, pred in predictions.items():
            if pred["confidence"] >= 0.6:
                # Approximate detection speed
                detected_time = f"{current_time_ms/1000.0:.1f}s"
                break
                
        # Check if finalized
        if events_processed == len(scenario_data["events"]):
            correct = False
            for pid, pred in predictions.items():
                if pred["confidence"] >= 0.6 and metadata.get("candidateName").split(" ")[0].lower() in pred["displayName"].lower():
                    correct = True
            accuracy = "100%" if correct else "0%"
            
            # Finalize speed
            if detected_time:
                speed_txt = detected_time
            else:
                speed_txt = "Not Detected"
                
        if max_conf > 0.8:
            uncertainty_txt = "Resolved"
        elif max_conf > 0.4:
            uncertainty_txt = "Moderate"
        else:
            uncertainty_txt = "High"

    m_html = f"""
    <div style='display: grid; grid-template-columns: repeat(4, 1fr); gap: 1rem; text-align: center;'>
        <div class='glass-card' style='margin-bottom:0;'>
            <div style='font-size: 1.4rem; font-weight: 700; color: #6366f1; font-family: monospace;'>T+{(current_time_ms/1000.0):.1f}s</div>
            <div style='font-size: 0.7rem; color: #9ca3af; text-transform: uppercase;'>Time Elapsed</div>
        </div>
        <div class='glass-card' style='margin-bottom:0;'>
            <div style='font-size: 1.4rem; font-weight: 700; color: #10b981;'>{accuracy}</div>
            <div style='font-size: 0.7rem; color: #9ca3af; text-transform: uppercase;'>Model Accuracy</div>
        </div>
        <div class='glass-card' style='margin-bottom:0;'>
            <div style='font-size: 1.4rem; font-weight: 700; color: #f59e0b;'>{speed_txt}</div>
            <div style='font-size: 0.7rem; color: #9ca3af; text-transform: uppercase;'>Detection Speed</div>
        </div>
        <div class='glass-card' style='margin-bottom:0;'>
            <div style='font-size: 1.4rem; font-weight: 700; color: {"#10b981" if uncertainty_txt == "Resolved" else "#f59e0b" if uncertainty_txt == "Moderate" else "#ef4444"};'>{uncertainty_txt}</div>
            <div style='font-size: 0.7rem; color: #9ca3af; text-transform: uppercase;'>Uncertainty Level</div>
        </div>
    </div>
    """
    metrics_placeholder.markdown(clean_html(m_html), unsafe_allow_html=True)

    # 5. Render Line Chart
    if history_data:
        import pandas as pd
        df = pd.DataFrame(history_data)
        if not df.empty:
            df.set_index("Time (s)", inplace=True)
            chart_placeholder.line_chart(df, height=220)
    else:
        chart_placeholder.empty()

# Render initial state
render_dashboard(0, 0, {}, {}, [], [])

# Execution Loop
if start_sim:
    simulator = InterviewSimulator(scenario_data)
    detector = CandidateDetector(simulator.metadata)
    
    # Configure speed
    simulator.playback_speed = playback_speed
    
    transcript_lines = []
    events_processed = 0
    history_data = []
    
    # Run the simulation loop
    while not simulator.is_complete():
        event = simulator.step()
        if not event:
            break
            
        events_processed += 1
        detector.process_event(event)
        
        # Keep track of transcript lines
        if event["type"] == "TRANSCRIPT_LINE":
            p_preds = detector.get_predictions()
            p_name = p_preds.get(event["data"]["participantId"], {}).get("displayName", event["data"]["participantId"])
            transcript_lines.append({
                "pid": event["data"]["participantId"],
                "name": p_name,
                "text": event["data"]["text"],
                "time": event["timestamp"] / 1000.0
            })
            
        # Get predictions
        predictions = detector.get_predictions()

        # Capture history record
        record = {"Time (s)": event["timestamp"] / 1000.0}
        for pid, pred in predictions.items():
            record[pred["displayName"]] = pred["confidence"] * 100
        history_data.append(record)
        
        # Calculate real-time sleep relative to previous event
        prev_ts = simulator.events[simulator.current_index - 2]["timestamp"] if simulator.current_index > 1 else 0
        delay = (event["timestamp"] - prev_ts) / (1000.0 * playback_speed)
        if delay > 0:
            time.sleep(delay)
            
        # Render updates
        render_dashboard(
            event["timestamp"], 
            events_processed, 
            predictions, 
            detector.participants, 
            transcript_lines,
            history_data
        )
        
    # Final Completion draw
    predictions = detector.get_predictions()
    render_dashboard(
        simulator.events[-1]["timestamp"] if simulator.events else 0,
        events_processed,
        predictions,
        detector.participants,
        transcript_lines,
        history_data
    )
    st.sidebar.success("Simulation Complete!")

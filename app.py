import streamlit as st
import os
import logging
from datetime import datetime

# Basic Logging Configuration
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)
import tempfile
import pandas as pd
import time
import requests
import plotly.express as px
import concurrent.futures
import threading
import ollama
from streamlit.runtime.scriptrunner import add_script_run_ctx
from core.text_extractor import extract_text
from core.ai_engine import analyze_resume
from core.experience_logic import process_experience
from core.duplicate_checker import detect_duplicates
from core.domain_mapper import map_domain
from core.scoring_engine import process_scoring
from core.matcher_engine import match_candidate_to_jd
from core.workflow_engine import generate_email
from core.search_engine import search_candidates
from core.folder_processor import get_files_from_folder
from utils.excel_generator import generate_excel
from utils.diagnostics import run_system_check
from core.persistence import save_talent_data, load_talent_data
from config import SUPPORTED_EXTENSIONS, OLLAMA_MODEL

# State initialized in main() via st.session_state

# Page Configuration - Standard Professional
st.set_page_config(
    page_title="ResumeIQ | Talent Intelligence",
    page_icon="💠",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- PREMIUM ENGAGING LIGHT THEME CSS ---
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700&family=Inter:wght@400;500;600&display=swap');

    :root {
        --primary: #4F46E5;
        --primary-light: #EEF2FF;
        --bg-gray: #F9FAFB;
        --border: #E5E7EB;
        --text-main: #111827;
        --text-sub: #6B7280;
    }

    /* Global Reset */
    html, body, [class*="css"] {
        font-family: 'Plus Jakarta Sans', sans-serif;
        background-color: #FFFFFF !important;
        color: var(--text-main) !important;
    }

    .stApp {
        background: linear-gradient(180deg, #F0F4FF 0%, #FFFFFF 100%) !important;
    }

    /* Sidebar Refinement */
    [data-testid="stSidebar"] {
        background-color: #FFFFFF !important;
        border-right: 1px solid var(--border) !important;
        box-shadow: 4px 0 15px rgba(0,0,0,0.02);
    }

    /* Navigation Styling */
    .stRadio div[role="radiogroup"] label {
        padding: 12px 16px !important;
        border-radius: 12px !important;
        margin-bottom: 4px !important;
        font-weight: 500 !important;
        transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
        border: 1px solid transparent !important;
    }

    .stRadio div[role="radiogroup"] label:hover {
        background-color: var(--primary-light) !important;
        color: var(--primary) !important;
    }

    [data-testid="stSidebar"] [aria-checked="true"] {
        background-color: var(--primary) !important;
        color: #FFFFFF !important;
    }

    /* Card Styling */
    .premium-card {
        background: white;
        padding: 30px;
        border-radius: 20px;
        border: 1px solid var(--border);
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06);
        transition: transform 0.2s, box-shadow 0.2s;
    }

    .premium-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.1), 0 4px 6px -2px rgba(0, 0, 0, 0.05);
    }

    /* Chat Bubbles */
    .bubble {
        padding: 14px 20px;
        border-radius: 18px;
        margin-bottom: 12px;
        line-height: 1.5;
        font-size: 0.95rem;
    }

    .bubble-user {
        background-color: var(--primary);
        color: white;
        border-bottom-right-radius: 4px;
        align-self: flex-end;
    }

    .bubble-ai {
        background-color: #FFFFFF;
        color: var(--text-main);
        border: 1px solid var(--border);
        border-bottom-left-radius: 4px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.05);
    }

    /* Suggestion Pills */
    .stButton > button {
        border-radius: 100px !important;
        padding: 0.5rem 1.25rem !important;
        background-color: #FFFFFF !important;
        color: var(--text-sub) !important;
        border: 1px solid var(--border) !important;
        font-weight: 500 !important;
        transition: all 0.2s !important;
    }

    .stButton > button:hover {
        border-color: var(--primary) !important;
        color: var(--primary) !important;
        background-color: var(--primary-light) !important;
    }

    /* Sidebar Active State Enhancements */
    [data-testid="stSidebar"] [aria-checked="true"] {
        background-color: var(--primary) !important;
        color: #FFFFFF !important;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1) !important;
        transform: scale(1.02);
    }

    [data-testid="stSidebar"] label[data-baseweb="radio"] {
        border: 1px solid transparent !important;
        margin-bottom: 8px !important;
    }

    /* Main Branding */
    .brand-text {
        font-family: 'Plus Jakarta Sans', sans-serif;
        font-weight: 700;
        background: linear-gradient(90deg, #4F46E5, #9333EA);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-size: 1.5rem;
    }

    header, footer { visibility: hidden; }

    /* Performance Progress Styling */
    .stProgress > div > div > div > div {
        background-color: var(--primary) !important;
    }

</style>
""", unsafe_allow_html=True)

def main():
    if 'history' not in st.session_state:
        st.session_state.history = []
    if 'processed_data' not in st.session_state:
        st.session_state.processed_data = load_talent_data()
    if 'queue' not in st.session_state:
        st.session_state.queue = []
    sys_status = run_system_check()
    if 'sys_status' not in st.session_state:
        st.session_state.sys_status = sys_status
    if 'uploader_visible' not in st.session_state:
        st.session_state.uploader_visible = False
    if 'folder_visible' not in st.session_state:
        st.session_state.folder_visible = False
    if 'selected_candidates' not in st.session_state:
        st.session_state.selected_candidates = []
    if 'jobs' not in st.session_state:
        st.session_state.jobs = {
            "active": False, "progress": 0.0, "status": "Inactive", 
            "current_file": "", "stop": False
        }
    if 'parsing_history' not in st.session_state:
        st.session_state.parsing_history = []
    if 'data_changed' not in st.session_state:
        st.session_state.data_changed = True # Initialize as true to ensure first load works

    # Sidebar
    with st.sidebar:
        st.markdown("<div class='brand-text'>💠 ResumeIQ</div>", unsafe_allow_html=True)
        st.markdown("<br>", unsafe_allow_html=True)
        page = st.radio(
            "Navigation", 
            ["📤 Intake Hub", "🤖 AI Assistant", "📊 Talent Hub", "📜 Parsing Tracker", "⚡ Bulk Actions", "🛡️ System Status"],
            index=0,
            key="main_nav"
        )
        st.markdown("---")
        
        # Live Status Widget
        status = st.session_state.sys_status
        if status['all_clear']:
            st.success("🟢 AI Connected")
        else:
            st.error("🔴 AI Offline")
            if st.button("Reconnect"):
                st.session_state.sys_status = run_system_check()
                st.rerun()
        
        # --- JOB MONITOR & DEDUPLICATION ---
        while st.session_state.queue:
            new_res = st.session_state.queue.pop(0)
            # Real-time Deduplication Logic
            existing_emails = {c.get('email') for c in st.session_state.processed_data if c.get('email') and c.get('email') != 'N/A'}
            existing_phones = {c.get('phone') for c in st.session_state.processed_data if c.get('phone') and c.get('phone') != 'N/A'}
            
            is_dup = (new_res.get('email') in existing_emails or new_res.get('phone') in existing_phones)
            
            if not is_dup:
                st.session_state.processed_data.append(new_res)
                save_talent_data(st.session_state.processed_data)
                st.session_state.data_changed = True # Signal that new data has arrived
            else:
                logger.info(f"Deduplicator: Skipped existing candidate {new_res.get('full_name')}")

        if st.session_state.jobs["active"]:
            st.markdown("---")
            st.markdown(f"##### ⚡ Processing: {st.session_state.jobs['status']}")
            st.progress(st.session_state.jobs["progress"])
            if st.session_state.jobs["current_file"]:
                st.caption(f"📄 Analyzing: **{st.session_state.jobs['current_file']}**")
            
            c_r1, c_r2 = st.columns(2)
            with c_r1:
                if st.button("🔄 Sync", key="sync_job"): st.rerun()
            with c_r2:
                if st.button("🛑 Kill", key="global_kill", type="primary"):
                    st.session_state.jobs["stop"] = True

    # Routing
    if page == "📤 Intake Hub":
        render_intake_hub()
    elif page == "🤖 AI Assistant":
        render_assistant_v4()
    elif page == "📊 Talent Hub":
        render_talent_hub_v4()
    elif page == "📜 Parsing Tracker":
        render_parsing_tracker_v4()
    elif page == "⚡ Bulk Actions":
        render_bulk_actions()
    elif page == "🛡️ System Status":
        render_status_v4()

    # --- GLOBAL LIVE REFRESH (Non-blocking) ---
    if st.session_state.jobs["active"]:
        time.sleep(5.0) # Increased to 5s to reduce flicker
        st.rerun()

def render_intake_hub():
    st.markdown("<h2 style='font-weight: 700;'>Intake Hub</h2>", unsafe_allow_html=True)
    st.markdown("<p style='color: #6B7280;'>Ingest and categorize resumes into your talent repository.</p>", unsafe_allow_html=True)
    
    tab1, tab2 = st.tabs(["📂 Batch Upload", "📁 Folder Scan"])
    
    with tab1:
        st.markdown("<div class='premium-card'>", unsafe_allow_html=True)
        st.markdown("### 📤 Resource Integration")
        tag_val = st.text_input("Name this batch (Tag)", value="Global", key="hub_upload_tag")
        files = st.file_uploader("Upload resumes (PDF/DOCX)", type=["pdf", "docx"], accept_multiple_files=True)
        if files:
            col_b1, col_b2 = st.columns([1, 1])
            with col_b1:
                btn_label = "🚀 Processing..." if st.session_state.jobs["active"] else "🚀 Execute Parallel Pipeline"
                if st.button(btn_label, disabled=st.session_state.jobs["active"], key="run_p"):
                    run_pipeline_parallel(files, tag_val)
            with col_b2:
                if st.button("🛑 Terminate", key="term_p", type="primary") if st.session_state.jobs["active"] else None:
                    st.session_state.jobs["stop"] = True
                    st.warning("Termination signal sent... Finishing current file.")
        st.markdown("</div>", unsafe_allow_html=True)
                
    with tab2:
        st.markdown("<div class='premium-card'>", unsafe_allow_html=True)
        st.markdown("### 📁 Recursive Folder Intelligence")
        tag_val_folder = st.text_input("Name this folder collection (Tag)", value="Global", key="hub_folder_tag")
        folder_path = st.text_input("Enter absolute folder path", placeholder="e.g., C:\\Users\\Name\\Documents\\Resumes")
        if folder_path:
            found_files = get_files_from_folder(folder_path, SUPPORTED_EXTENSIONS)
            if found_files:
                st.success(f"Found {len(found_files)} potential resumes.")
                col_f1, col_f2 = st.columns([1, 1])
                with col_f1:
                    f_btn_label = "⏳ Scanning..." if st.session_state.jobs["active"] else "⚡ Deep Scan (Turbo)"
                    if st.button(f_btn_label, disabled=st.session_state.jobs["active"], key="run_f"):
                        run_folder_pipeline_parallel(found_files, tag_val_folder)
                with col_f2:
                    if st.button("🛑 Terminate Scan", key="term_f", type="primary") if st.session_state.jobs["active"] else None:
                        st.session_state.jobs["stop"] = True
                        st.warning("Termination signal sent...")
            else:
                st.warning("No supported files found.")
        st.markdown("</div>", unsafe_allow_html=True)

def render_assistant_v4():
    # Centered Header
    st.markdown("<div style='text-align: center; padding: 40px 0;'>", unsafe_allow_html=True)
    st.markdown("<h1 style='font-size: 2.5rem; font-weight: 800; color: #111827;'>How can I help you?</h1>", unsafe_allow_html=True)
    st.markdown("<p style='color: #6B7280; font-size: 1.1rem;'>Ask me to search, match, or process your resumes.</p>", unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # --- ADVANCED: CONTEXT FILTERING ---
    if st.session_state.processed_data:
        all_tags = sorted(list(set(c.get('tag', 'Global') for c in st.session_state.processed_data)))
        st.markdown("#### 🎯 Active Knowledge Context")
        selected_context = st.selectbox("Focus assistant on:", ["Complete Hub"] + all_tags, index=0, label_visibility="collapsed")
    else:
        selected_context = "Complete Hub"

    # Chat Feed - ONLY RENDER IF HISTORY EXISTS
    if st.session_state.history:
        chat_container = st.container()
        with chat_container:
            for msg in st.session_state.history:
                role_class = "bubble-user" if msg["role"] == "user" else "bubble-ai"
                align = "flex-end" if msg["role"] == "user" else "flex-start"
                st.markdown(f"""
                    <div style='display: flex; flex-direction: column; align-items: {align};'>
                        <div class='bubble {role_class}'>{msg['content']}</div>
                    </div>
                """, unsafe_allow_html=True)
    else:
        # Placeholder when chat is empty
        st.markdown("""
            <div style='text-align: center; padding: 60px; color: #9CA3AF;'>
                <div style='font-size: 3rem; margin-bottom: 1rem;'>💬</div>
                <p>Start a conversation to analyze your talent pool.</p>
            </div>
        """, unsafe_allow_html=True)

    # Global Chat Input
    query = st.chat_input("Tell me what you need...")
    
    if query:
        st.session_state.history.append({"role": "user", "content": query})
        with st.spinner("Analyzing..."):
            response = handle_ai_response(query, selected_context)
            st.session_state.history.append({"role": "assistant", "content": response})
        st.rerun()

def handle_ai_response(q, context):
    """Refined AI Logic: Hybrid Keyword + LLM Reasoning."""
    q_low = q.lower()
    
    # 1. DATA FILTERING
    data = st.session_state.processed_data
    if context != "Complete Hub":
        data = [c for c in data if c.get('tag') == context]

    # Quick Keyword Actions (Priority) - only if query is VERY specific
    if len(q_low.split()) < 4:
        if "upload" in q_low and "resume" in q_low:
            st.session_state.uploader_visible = True
            return "Of course. I've activated the **Upload Center** for you."
        
        if "folder" in q_low and "scan" in q_low:
            st.session_state.folder_visible = True
            return "Folder processing mode enabled. Use the panel above."

    # 2. INTENT CLASSIFICATION VIA KEYWORD (Fast Path)
    if "summarize" in q_low or "tell me about" in q_low:
        name = q_low.replace("summarize", "").replace("tell me about", "").strip()
        target = next((c for c in data if name in c['full_name'].lower()), None)
        if target:
            return f"### 🧠 IQ Summary: {target['full_name']}\n\n**Pitch:** {target.get('elevator_pitch', 'N/A')}\n\n**Role:** {target['working_role']}\n\n**Experience:** {target.get('total_experience_years', 0)} years\n\n**Top Skills:** {', '.join(target.get('technologies', []))[:200]}..."

    # 3. LLM-BASED REASONING (The Brain)
    # If no quick action, or if it sounds like a search/query, use the LLM
    if not data:
        return f"I am currently looking at the **{context}** view, but it's empty. Please ingest some resumes first!"

    with st.spinner("Assistant is thinking..."):
        # Build context summary for the LLM
        talent_summary = ""
        for i, c in enumerate(data[:15]): # Limit to top 15 for context window
            talent_summary += f"- {c['full_name']} | Role: {c['working_role']} | Skills: {', '.join(c.get('technologies', []))}\n"
        
        system_prompt = f"""
        You are 'ResumeIQ Brain', a high-end AI talent acquisition assistant. 
        Your goal is to analyze the current talent context and provide intelligent, conversational insights.
        
        CONTEXT: {context}
        CANDIDATES AVAILABLE:
        {talent_summary}
        
        USER QUERY: {q}
        
        INSTRUCTIONS:
        1. RECOGNITION: If the user is looking for specific skills (e.g. 'React') or roles (e.g. 'QA'), identify the BEST matches from the candidates provided.
        2. COMPARISON: If they ask for 'best' or 'senior', look at 'total_experience_years' and 'resume_score'.
        3. TONE: Be professional, elite, and helpful. Use bolding and lists for readability.
        4. LIMITATIONS: If no candidates match, suggest general advice or ask to scan more folders.
        5. NO HALLUCINATION: Only talk about the candidates listed above.
        6. SPEED: Be concise. Use max 150 words.
        """
        
        try:
            from ollama import Client
            from config import OLLAMA_TIMEOUT
            client = Client(host='http://localhost:11434', timeout=OLLAMA_TIMEOUT)
            
            response = client.generate(
                model=OLLAMA_MODEL,
                prompt=system_prompt,
                options={"temperature": 0.2, "num_predict": 256}
            )
            return response.get('response', "I'm sorry, I couldn't process that request.")
        except Exception as e:
            logger.error(f"Assistant LLM Error: {e}")
            return f"My reasoning engine is offline, but I see {len(data)} candidates in your **{context}**. Try being more specific like 'Summarize [Name]'"

def process_single_file(path, tag, source_name=None, source_type="Individual"):
    """Worker function for parallel processing. Thread-safe: returns history metadata."""
    fname = source_name or os.path.basename(path)
    history_entry = {
        "timestamp": datetime.now().strftime("%H:%M:%S"),
        "type": source_type,
        "file": fname,
        "path": os.path.dirname(path) if source_type == "Folder" else "Direct Upload",
        "status": "Started",
        "details": "Initializing..."
    }
    
    try:
        logger.info(f"--- Starting Analysis: {fname} ---")
        txt = extract_text(path)
        res = analyze_resume(txt, filename=fname)
        if res:
            res = process_experience(res)
            res = process_scoring(res)
            res["industry_domain"] = map_domain(res.get("industry_domain", ""))
            res["source_file"] = fname
            res["tag"] = tag
            res["raw_text"] = txt[:2000]
            
            history_entry["status"] = "Success"
            history_entry["details"] = f"Parsed as {res['full_name']}"
            return res, history_entry
        else:
            history_entry["status"] = "Failed"
            history_entry["details"] = "AI extraction returned no data."
            return None, history_entry
    except Exception as e:
        logger.error(f"Parallel Worker Error ({fname}): {e}")
        history_entry["status"] = "Error"
        history_entry["details"] = str(e)
        return None, history_entry

def run_folder_pipeline_parallel(file_paths, tag):
    """Wrapper to launch the background folder worker."""
    if st.session_state.jobs["active"]:
        st.warning("A processing job is already in progress.")
        return

    st.session_state.jobs["active"] = True
    st.session_state.jobs["progress"] = 0.0
    st.session_state.jobs["stop"] = False
    st.session_state.jobs["status"] = f"Turbo Scanning to '{tag}'..."
    
    # Launch background thread with context
    thread = threading.Thread(
        target=background_pipeline_worker, 
        args=(file_paths, tag, st.session_state.jobs, st.session_state.queue),
        daemon=True
    )
    add_script_run_ctx(thread) # CRITICAL: Allows thread to see Streamlit context
    thread.start()
    st.success("Background Engine started. Switch tabs or chat while I work.")

def background_pipeline_worker(file_paths, tag, job_ref, queue_ref):
    """Deep Background Worker - Independent of Session Context."""
    total = len(file_paths)
    results_added = 0
    
    # Stable Concurrency: Limit to 2 for background reliability
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
        future_to_path = {executor.submit(process_single_file, path, tag, source_type="Folder"): path for path in file_paths}
        pending = set(future_to_path.keys())
        
        while pending:
            # Check for global stop signal AT START of each polling cycle
            if job_ref["stop"]:
                for f in pending: f.cancel()
                job_ref["status"] = "Process Terminated."
                job_ref["active"] = False
                return

            # Update current file display from pending set
            if pending:
                next_future = list(pending)[0]
                job_ref["current_file"] = os.path.basename(future_to_path[next_future])

            # Wait for any future to complete, but timeout every 1s to check stop signal
            done, pending = concurrent.futures.wait(pending, timeout=1.0, return_when=concurrent.futures.FIRST_COMPLETED)
            
            for future in done:
                path = future_to_path[future]
                try:
                    res, history = future.result(timeout=1.0) 
                    if history:
                        st.session_state.parsing_history.insert(0, history)
                    if res:
                        queue_ref.append(res)
                        results_added += 1
                        # Removed: redundant append to processed_data here to prevent duplication
                except Exception as e:
                    logger.error(f"File Error ({os.path.basename(path)}): {e}")
                
                # Update progress after each completion
                finished_count = total - len(pending)
                job_ref["progress"] = finished_count / total
                job_ref["status"] = f"Scanned {finished_count}/{total}"

    # Final Polish
    job_ref["active"] = False
    job_ref["current_file"] = ""
    job_ref["status"] = f"Completed: {results_added} integrated."

def run_pipeline_parallel(files, tag):
    """Direct Upload Worker."""
    if st.session_state.jobs["active"]:
        st.warning("System busy...")
        return

    st.session_state.jobs["active"] = True
    st.session_state.jobs["progress"] = 0.0
    st.session_state.jobs["stop"] = False
    st.session_state.jobs["status"] = f"Turbo Uploading to '{tag}'..."
    
    total = len(files)
    temp_files = []
    for f in files:
        with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(f.name)[1]) as tmp:
            tmp.write(f.getvalue())
            temp_files.append((tmp.name, f.name))

    thread = threading.Thread(
        target=background_upload_worker,
        args=(temp_files, tag, st.session_state.jobs, st.session_state.queue),
        daemon=True
    )
    add_script_run_ctx(thread)
    thread.start()
    st.success(f"Background Upload Engine started for {total} files.")

def background_upload_worker(temp_files, tag, job_ref, queue_ref):
    total = len(temp_files)
    count = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
        future_to_file = {executor.submit(process_single_file, path, tag, name, source_type="Upload"): (path, name) for path, name in temp_files}
        pending = set(future_to_file.keys())
        
        while pending:
            if job_ref["stop"]:
                for f in pending: f.cancel()
                job_ref["status"] = "Upload Terminated."
                job_ref["active"] = False
                break

            done, pending = concurrent.futures.wait(pending, timeout=1.0, return_when=concurrent.futures.FIRST_COMPLETED)
            
            for future in done:
                try:
                    res, history = future.result(timeout=1.0)
                    if history:
                        st.session_state.parsing_history.insert(0, history)
                    if res:
                        queue_ref.append(res)
                        count += 1
                        # Removed: redundant append to processed_data here to prevent duplication
                except Exception as e:
                    logger.error(f"Upload Error: {e}")
                
                finished_count = total - len(pending)
                job_ref["progress"] = finished_count / total
                job_ref["status"] = f"Uploaded {finished_count}/{total}"

    # Final Polish
    job_ref["active"] = False
    job_ref["status"] = f"Completed: {count} added."

    # Cleanup
    for path, _ in temp_files:
        if os.path.exists(path): os.remove(path)
    
    # Synchronization
    job_ref["active"] = False
    job_ref["status"] = f"Upload Complete: {count} added."

def render_talent_hub_v4():
    st.markdown("<h2 style='font-weight: 700;'>Talent Hub</h2>", unsafe_allow_html=True)
    
    if not st.session_state.processed_data:
        st.info("No talent data available. Go to Intake Hub to start scanning!")
        return

    # Run duplicate detection ONLY if data has changed
    if st.session_state.data_changed:
        st.session_state.processed_data = detect_duplicates(st.session_state.processed_data)
        st.session_state.data_changed = False # Reset flag after processing
    
    df_all = pd.DataFrame(st.session_state.processed_data)
    
    # Tag Filter & Management
    all_tags = sorted(df_all['tag'].unique().tolist())
    c_filter, c_manage = st.columns([2, 1])
    with c_filter:
        selected_tag = st.selectbox("🎯 Filter by Tag:", ["All"] + all_tags)
    
    # Filter DF
    df = df_all.copy()
    if selected_tag != "All":
        df = df[df['tag'] == selected_tag]

    with c_manage:
        if st.button("🗑️ Clear This Tag", type="secondary", use_container_width=True):
            if selected_tag != "All":
                st.session_state.processed_data = [c for c in st.session_state.processed_data if c['tag'] != selected_tag]
                save_talent_data(st.session_state.processed_data)
                st.rerun()
            else:
                st.warning("Select a specific tag to clear.")

    # Status Metrics
    c1, c2, c3 = st.columns(3)
    c1.metric("Total Talent", len(df))
    c2.metric("Duplicates", len(df[df['is_duplicate'] == 'Yes']) if 'is_duplicate' in df.columns else 0)
    c3.metric("Avg Score", f"{df['resume_score'].mean():.1f}" if not df.empty else "0.0")
    
    st.markdown("<div class='premium-card'>", unsafe_allow_html=True)
    st.markdown("### 🧬 Elite Talent Matrix")
    
    # Create display dataframe
    display_df = df.copy()
    display_df.insert(0, "S.No", range(1, len(display_df) + 1))
    
    expected_cols = ["S.No", "full_name", "email", "phone", "one_liner", "working_role", "total_experience_years", "resume_score", "is_duplicate"]
    for col in expected_cols:
        if col not in display_df.columns: display_df[col] = "N/A"
    
    st.dataframe(display_df[expected_cols], use_container_width=True, hide_index=True)
    
    # Selection logic for Action Hub
    st.session_state.selected_candidates = st.multiselect(
        "Select Candidates for Action Hub:", 
        options=df['full_name'].tolist(),
        default=[s for s in st.session_state.selected_candidates if s in df['full_name'].tolist()]
    )
    
    # Actions Row
    col_d1, col_d2 = st.columns(2)
    with col_d1:
        if st.button("📥 Download This View (Excel)", use_container_width=True):
            file_path = generate_excel(df.to_dict('records'))
            with open(file_path, "rb") as f:
                st.download_button("Excel Ready! Click to Download", f, file_name=f"ResumeIQ_{selected_tag}_Report.xlsx")
    
    st.markdown("---")
    
    # Deep Dive & Manage
    if not df.empty:
        c_sel, c_del = st.columns([3, 1])
        with c_sel:
            focus_cand = st.selectbox("🔍 Deep Dive & Manage:", options=df['full_name'].tolist())
        with c_del:
            if st.button("❌ Delete Candidate", type="primary", use_container_width=True):
                st.session_state.processed_data = [c for c in st.session_state.processed_data if c['full_name'] != focus_cand]
                save_talent_data(st.session_state.processed_data)
                st.rerun()

        c_data = next((c for c in st.session_state.processed_data if c['full_name'] == focus_cand), None)
        if c_data:
            col_p1, col_p2 = st.columns([1, 2])
            with col_p1:
                st.write(f"**Tag:** `{c_data['tag']}`")
                st.write(f"**Contact:** {c_data['email']} | {c_data['phone']}")
                st.write(f"**Role:** {c_data['working_role']}")
                st.write(f"**Score:** {c_data['resume_score']}/100")
            with col_p2:
                st.markdown("**Core Technical Evaluation**")
                st.success(c_data.get('technical_evaluation', 'Assessment pending...'))
                st.markdown("**Elevator Pitch**")
                st.info(c_data.get('elevator_pitch', 'N/A'))
            
            with st.expander("📄 View Extracted Text Preview"):
                st.text(c_data.get('raw_text', 'No preview available.'))
    
    st.markdown("</div>", unsafe_allow_html=True)

    # Analytics
    if not df.empty:
        st.markdown("### 📊 Talent Distribution")
        col1, col2 = st.columns(2)
        with col1:
            if 'industry_domain' in df.columns:
                fig = px.pie(df, names='industry_domain', hole=0.7, title="Domain Ecosystem", color_discrete_sequence=px.colors.qualitative.Pastel)
                st.plotly_chart(fig, use_container_width=True)
        with col2:
            if 'experience_category' in df.columns:
                fig = px.bar(df['experience_category'].value_counts().reset_index(), x='count', y='experience_category', orientation='h', title="Seniority Distribution", color_discrete_sequence=['#4F46E5'])
                st.plotly_chart(fig, use_container_width=True)
    
    # Master Export
    st.markdown("---")
    st.markdown("### 📘 Master Database Export")
    if st.button("Download Elite Master Report (Excel)", use_container_width=True):
        xl = generate_excel(st.session_state.processed_data)
        with open(xl, "rb") as f:
            st.download_button("Master Report Ready!", f, file_name="Talent_Master_List.xlsx", use_container_width=True)

def render_bulk_actions():
    st.markdown("<h2 style='font-weight: 700;'>Bulk Action Hub</h2>", unsafe_allow_html=True)
    
    if not st.session_state.selected_candidates:
        st.warning("No candidates selected. Go to **Talent Hub** to select profiles.")
        return

    st.info(f"Active Selection: {len(st.session_state.selected_candidates)} candidates")
    
    action_tabs = st.tabs(["📧 Bulk Outreach", "🎯 Global JD Match", "📄 Data Export"])
    
    selected_data = [c for c in st.session_state.processed_data if c['full_name'] in st.session_state.selected_candidates]

    with action_tabs[0]:
        st.markdown("### 📧 AI Bulk Outreach")
        if st.button("Generate Emails for All Selected"):
            with st.spinner("Drafting elite communications..."):
                for cand in selected_data:
                    email = generate_email(cand, "A top-tier role at our premium client")
                    st.markdown(f"**To: {cand['full_name']}**")
                    st.text_area(f"Email for {cand['full_name']}", value=email, height=200)
                    st.markdown("---")

    with action_tabs[1]:
        st.markdown("### 🎯 Interactive JD Matcher")
        jd_input = st.text_area("Paste Job Description here:", placeholder="Paste the requirements...")
        if jd_input and st.button("Calculate Match Scores"):
            with st.spinner("Analyzing fit..."):
                for i, cand in enumerate(st.session_state.processed_data):
                    if cand['full_name'] in st.session_state.selected_candidates:
                        match_res = match_candidate_to_jd(cand, jd_input)
                        st.session_state.processed_data[i]['match_score'] = match_res.get('match_percentage', 0)
                st.success("Match scores updated! Check the Talent Hub or the list below.")
                
                match_df = pd.DataFrame(selected_data)
                if 'match_score' in match_df.columns:
                    st.dataframe(match_df[['full_name', 'working_role', 'match_score']].sort_values(by='match_score', ascending=False))

    with action_tabs[2]:
        st.markdown("### 📄 Elite Data Export")
        if st.button("Generate Master Excel for Selection"):
            xl = generate_excel(selected_data)
            with open(xl, "rb") as f:
                st.download_button("📘 Download Selection Report", f, file_name="Selected_Talent.xlsx", use_container_width=True)

def render_parsing_tracker_v4():
    st.markdown("<h2 style='font-weight: 700;'>Parsing Tracker</h2>", unsafe_allow_html=True)
    st.markdown("### 📜 Real-time Parsing Log")
    if not st.session_state.parsing_history:
        st.info("No parsing activity recorded yet.")
    else:
        hist_df = pd.DataFrame(st.session_state.parsing_history)
        st.dataframe(hist_df, use_container_width=True, hide_index=True)

def render_status_v4():
    st.markdown("<h2 style='font-weight: 700;'>System Diagnostics</h2>", unsafe_allow_html=True)
    
    status = st.session_state.sys_status
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("<div class='premium-card'>", unsafe_allow_html=True)
        st.write("### AI Server")
        st.write(status['server']['message'])
        st.markdown("</div>", unsafe_allow_html=True)
    with c2:
        st.markdown("<div class='premium-card'>", unsafe_allow_html=True)
        st.write("### AI Model")
        st.write(status['model']['message'])
        st.markdown("</div>", unsafe_allow_html=True)

if __name__ == "__main__":
    main()

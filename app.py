import json
import os
from datetime import datetime
import streamlit as st
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from agent.graph_agent import MAX_ITERATIONS, app

# ---------------------------------------------------------------------------
# Page Configuration & Styling
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Diabetes Risk Assessment Agent",
    page_icon="🩺",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .tool-badge {
        display: inline-block;
        padding: 2px 8px;
        border-radius: 12px;
        font-size: 0.78rem;
        font-weight: 600;
        margin-right: 6px;
    }
    .badge-ml { background-color: #dbeafe; color: #1e40af; }
    .badge-vec { background-color: #dcfce7; color: #166534; }
    .badge-graph { background-color: #f3e8ff; color: #6b21a8; }
    .badge-failed { background-color: #fee2e2; color: #991b1b; }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Helper Functions
# ---------------------------------------------------------------------------
TOOL_LABELS = {
    "predict_diabetes_risk": ("ML Classifier (Random Forest)", "badge-ml"),
    "search_diabetes_guidelines": ("Vector RAG (ChromaDB)", "badge-vec"),
    "query_medical_graph": ("Graph RAG (Neo4j AuraDB)", "badge-graph"),
}


def render_badges(tools, failed=()):
    """HTML badges for the tools the agent called; tools whose calls all failed are shown in red."""
    html = ""
    for t in tools:
        if t not in TOOL_LABELS:
            continue
        label, css = TOOL_LABELS[t]
        if t in failed:
            label, css = f"{label}: failed", "badge-failed"
        html += f'<span class="tool-badge {css}">{label}</span>'
    return html


def extract_text_content(content) -> str:
    """Normalizes string or list-block message content from Gemini/Ollama."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for item in content:
            if isinstance(item, dict) and "text" in item:
                parts.append(item["text"])
            elif isinstance(item, str):
                parts.append(item)
        return "\n".join(parts)
    return str(content)


def format_log_export(chat_history: list) -> str:
    """Formats the full session trace into Markdown for the Download Trace Logs button."""
    lines = [
        "# LangGraph Agent Execution Trace Log",
        f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "",
    ]
    for idx, msg in enumerate(chat_history, 1):
        role = msg["role"].upper()
        lines.append(f"## Turn {idx} — {role}")
        lines.append(msg["content"])
        if msg.get("trace"):
            lines.append("\n### Agent Loop Trace")
            for step in msg["trace"]:
                lines.append(f"- **{step['title']}**: {step['summary']}")
                if step.get("details"):
                    lines.append(f"```json\n{step['details']}\n```")
        lines.append("\n---\n")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Session State Initialization
# ---------------------------------------------------------------------------
if "lc_messages" not in st.session_state:
    st.session_state.lc_messages = []
if "ui_messages" not in st.session_state:
    st.session_state.ui_messages = []
if "pending_prompt" not in st.session_state:
    st.session_state.pending_prompt = None

# ---------------------------------------------------------------------------
# Sidebar: Architecture Info, Quick Demo Presets & Log Export
# ---------------------------------------------------------------------------
with st.sidebar:
    st.title("🩺 Agent Control Panel")
    llm_mode = (
        "Local Ollama (qwen3:4b)"
        if os.getenv("USE_LOCAL_LLM", "false").lower() == "true"
        else f"Google Gemini ({os.getenv('GEMINI_MODEL', 'gemini-3.5-flash-lite')})"
    )
    st.caption(f"**Reasoning LLM:** `{llm_mode}`")
    st.caption("**Embeddings:** `Ollama (nomic-embed-text)`")
    st.caption(f"**Max Loop Cap:** `{MAX_ITERATIONS} Iterations`")

    st.divider()
    st.subheader("🧪 One-Click TA Demo Scenarios")
    st.caption("Click any preset below to test specific tool routing:")

    presets = {
        "1️⃣ ML Tool Only (Risk Score)": (
            "Assess my diabetes risk: I am a 52-year-old man, BMI 31.4, HbA1c 6.8%. "
            "I have high blood pressure, no heart disease, and I am a former smoker."
        ),
        "2️⃣ Vector RAG Only (Guidelines)": (
            "What are the ADA diagnostic thresholds for HbA1c and fasting plasma glucose, "
            "and what lifestyle changes help prevent type 2 diabetes?"
        ),
        "3️⃣ Graph RAG Only (Relationships)": (
            "Using the medical knowledge graph: which symptoms and screening tests are linked to "
            "type 2 diabetes, and which risk factors increase the risk of prediabetes?"
        ),
        "4️⃣ Multi-Tool Orchestration (All 3)": (
            "I am a 48-year-old woman with a BMI of 29.5, HbA1c of 6.1% and high blood pressure. "
            "Estimate my diabetes risk, check which screening tests are linked to prediabetes, "
            "and tell me what I should do next."
        ),
        "5️⃣ Missing Information (Agent Asks)": (
            "Can you calculate my diabetes risk? I'm a 40-year-old man and my BMI is 27."
        ),
    }

    for label, prompt_text in presets.items():
        if st.button(label, use_container_width=True):
            st.session_state.pending_prompt = prompt_text

    st.divider()
    st.subheader("📄 Deliverables & Session Tools")

    if st.session_state.ui_messages:
        log_md = format_log_export(st.session_state.ui_messages)
        st.download_button(
            label="⬇️ Download Trace Logs (.md)",
            data=log_md,
            file_name="agent_trace.md",
            mime="text/markdown",
            use_container_width=True,
        )

    if st.button("🗑️ Clear Conversation", use_container_width=True):
        st.session_state.lc_messages = []
        st.session_state.ui_messages = []
        st.session_state.pending_prompt = None
        st.rerun()

    st.divider()
    st.info(
        "**Educational Disclaimer:** This system is an academic AI prototype for "
        "educational decision-support demonstration only and does not provide medical diagnosis."
    )

# ---------------------------------------------------------------------------
# Main Header & System Architecture Overview
# ---------------------------------------------------------------------------
st.title("🩺 Agentic Diabetes Risk Assessment Assistant")
st.caption(
    "LangGraph ReAct Orchestrator • Scikit-Learn ML Classifier • ChromaDB Vector RAG • Neo4j AuraDB Graph RAG"
)

col1, col2, col3 = st.columns(3)
col1.metric("Tool 1: Tabular ML", "Random Forest", "NHANES 2021-2023 (5,675 adults)")
col2.metric("Tool 2: Vector Store", "ChromaDB", "ADA / CDC Guidelines")
col3.metric("Tool 3: Knowledge Graph", "Neo4j AuraDB", "Condition-Symptom-Test Graph")

st.divider()

# ---------------------------------------------------------------------------
# Render Existing Conversation History
# ---------------------------------------------------------------------------
for msg in st.session_state.ui_messages:
    with st.chat_message(msg["role"]):
        if msg.get("tools_used"):
            badges_html = render_badges(msg["tools_used"], msg.get("tools_failed", []))
            st.markdown(badges_html, unsafe_allow_html=True)

        if msg.get("trace"):
            with st.expander(
                f"🔍 View LangGraph Execution Trace ({msg.get('iterations', 1)} iterations)",
                expanded=False,
            ):
                for step in msg["trace"]:
                    st.markdown(f"**{step['title']}** — {step['summary']}")
                    if step.get("details"):
                        st.code(step["details"], language="json")

        st.markdown(msg["content"])

# ---------------------------------------------------------------------------
# Handle New User Input (Chat Box or Sidebar Preset)
# ---------------------------------------------------------------------------
user_input = st.chat_input(
    "Ask about diabetes risk (age, BMI, HbA1c, gender), screening, or prevention guidelines..."
)

if st.session_state.pending_prompt:
    user_input = st.session_state.pending_prompt
    st.session_state.pending_prompt = None

if user_input:
    # 1. Display User Message
    st.session_state.ui_messages.append({"role": "user", "content": user_input})
    st.session_state.lc_messages.append(HumanMessage(content=user_input))
    with st.chat_message("user"):
        st.markdown(user_input)

    # 2. Stream LangGraph Execution Live
    with st.chat_message("assistant"):
        trace_steps = []
        tools_invoked = []
        tools_ok = set()      # tools with at least one successful call
        tools_error = set()   # tools with at least one call that returned status "error"
        final_answer = ""
        total_iterations = 0

        status_box = st.status("🧠 Running LangGraph Agent Loop...", expanded=True)

        try:
            initial_state = {
                "messages": st.session_state.lc_messages,
                "tool_results": [],
                "iteration_count": 0,
            }

            final_state_messages = list(st.session_state.lc_messages)

            for event in app.stream(initial_state, stream_mode="updates"):
                for node_name, node_output in event.items():
                    if "messages" in node_output:
                        final_state_messages.extend(node_output["messages"])

                    # --- LLM Agent Node Step ---
                    if node_name == "agent":
                        total_iterations = node_output.get("iteration_count", total_iterations + 1)
                        ai_msg: AIMessage = node_output["messages"][-1]

                        if ai_msg.tool_calls:
                            call_names = [tc["name"] for tc in ai_msg.tool_calls]
                            for name in call_names:
                                if name not in tools_invoked:
                                    tools_invoked.append(name)

                            summary = f"LLM decided to invoke: `{', '.join(call_names)}`"
                            details = json.dumps(
                                [{"tool": tc["name"], "args": tc["args"]} for tc in ai_msg.tool_calls],
                                indent=2,
                            )
                            status_box.write(f"**Iteration {total_iterations} (`agent`):** {summary}")
                            status_box.code(details, language="json")
                            trace_steps.append(
                                {
                                    "title": f"Iteration {total_iterations} — Agent Decision",
                                    "summary": summary,
                                    "details": details,
                                }
                            )
                        else:
                            final_answer = extract_text_content(ai_msg.content)
                            if total_iterations >= MAX_ITERATIONS:
                                summary = (f"Iteration limit ({MAX_ITERATIONS}) reached: forced final "
                                           "answer summarizing findings and unresolved points.")
                            else:
                                summary = "LLM synthesized final grounded response."
                            status_box.write(f"**Iteration {total_iterations} (`agent`):** {summary}")
                            trace_steps.append(
                                {
                                    "title": f"Iteration {total_iterations} — Final Synthesis",
                                    "summary": summary,
                                    "details": None,
                                }
                            )

                    # --- Tool Execution Node Step ---
                    elif node_name == "tools":
                        for tool_msg in node_output["messages"]:
                            if isinstance(tool_msg, ToolMessage):
                                t_name = tool_msg.name
                                pretty_out = tool_msg.content
                                ok = getattr(tool_msg, "status", None) != "error"
                                try:
                                    parsed = json.loads(tool_msg.content)
                                    pretty_out = json.dumps(parsed, indent=2)
                                    if isinstance(parsed, dict) and parsed.get("status") == "error":
                                        ok = False
                                except Exception:
                                    pass
                                if ok:
                                    tools_ok.add(t_name)
                                    summary = f"Executed `{t_name}` and returned structured JSON."
                                else:
                                    tools_error.add(t_name)
                                    summary = f"Executed `{t_name}` and it returned an error."
                                status_box.write(f"**Tool Output (`{t_name}`):**")
                                status_box.code(pretty_out, language="json")
                                trace_steps.append(
                                    {
                                        "title": f"Tool Execution — {t_name}",
                                        "summary": summary,
                                        "details": pretty_out,
                                    }
                                )

            tools_failed = [t for t in tools_invoked if t in tools_error and t not in tools_ok]
            failed_note = f" ({len(tools_failed)} failed)" if tools_failed else ""
            status_box.update(
                label=f"✅ Completed in {total_iterations} iteration(s) | Tools used: {len(tools_invoked)}{failed_note}",
                state="complete",
                expanded=False,
            )

            # Update persistent LangChain conversation memory
            st.session_state.lc_messages = final_state_messages

            # Render Tool Badges & Final Answer
            if tools_invoked:
                badges_html = render_badges(tools_invoked, tools_failed)
                st.markdown(badges_html, unsafe_allow_html=True)

            st.markdown(final_answer)

            # Save turn to UI history
            st.session_state.ui_messages.append(
                {
                    "role": "assistant",
                    "content": final_answer,
                    "trace": trace_steps,
                    "tools_used": tools_invoked,
                    "tools_failed": tools_failed,
                    "iterations": total_iterations,
                }
            )

        except Exception as e:
            status_box.update(label="❌ Execution Error", state="error", expanded=True)
            st.error(f"Agent execution failed: {e}")
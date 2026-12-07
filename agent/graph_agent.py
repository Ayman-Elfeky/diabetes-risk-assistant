"""
LangGraph agent: an LLM that decides, step by step, which tool to call
(ML risk model, ChromaDB guideline search, Neo4j knowledge graph),
for at most MAX_ITERATIONS decision steps, then gives a final answer.
"""
import json
import operator
from datetime import datetime
from pathlib import Path
from typing import Annotated, TypedDict

from langchain_core.messages import AIMessage, SystemMessage
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode

from agent.llm_config import get_llm
from tools.graph_tool import query_medical_graph
from tools.ml_tool import predict_diabetes_risk
from tools.vector_tool import search_diabetes_guidelines

MAX_ITERATIONS = 5
LOG_FILE = Path("logs/agent_log.txt")      # every run is also appended to this file


class AgentState(TypedDict):
    messages: Annotated[list, add_messages]        # conversation: user, LLM and tool messages
    tool_results: Annotated[list, operator.add]    # every tool result for this question, in order
    iteration_count: int                           # LLM decision steps used so far


tools = [predict_diabetes_risk, search_diabetes_guidelines, query_medical_graph]
llm_with_tools = get_llm().bind_tools(tools)                      # normal steps: may call tools
try:
    llm_final = get_llm().bind_tools(tools, tool_choice="none")   # wrap-up: tools visible, calling forbidden
except Exception:
    llm_final = get_llm()                                         # fallback (e.g. local model)
tool_executor = ToolNode(tools)

SYSTEM_PROMPT = """You are an educational Diabetes Risk Assessment Assistant. You help adults
understand their diabetes risk and related medical guidance. You do not diagnose.

Tools (use only the ones the question needs; you may call several at once):
1. predict_diabetes_risk: estimates the risk class (non-diabetic / prediabetic / diabetic).
   Required: age, bmi, hba1c, gender. Optional: hypertension, heart_disease, smoking_history.
   - If a required value is missing, ask the user for it instead of calling the tool. Never guess.
   - In the answer, give the predicted class, all three probabilities and the ADA HbA1c category.
     If the model raised the risk above the HbA1c category, explain that the model learned from
     NHANES population data: other risk factors (such as age, BMI or high blood pressure) can raise
     its estimate, and the data includes people already treated for diabetes, whose HbA1c is lowered
     by medication, so the model can overestimate risk for someone not on treatment. The ADA category
     from the lab value remains the clinical reference. If an optional value was not given, say which
     default was assumed.
2. search_diabetes_guidelines: guidance on diagnostic thresholds, screening, prevention, exercise,
   nutrition, next steps after a result, and limits of HbA1c.
3. query_medical_graph: exact facts about how conditions, risk factors, symptoms and screening
   tests are connected, including test thresholds. Pass one entity name, e.g. "Prediabetes".

Rules:
- Use only facts and numbers that appear in tool results. Never invent values, thresholds or sources.
- If a tool returns an error or finds nothing, say so plainly and continue with what you have.
- When you have enough information, stop calling tools and answer.
- Do not answer from general knowledge. If the tool results do not cover part of the question,
  say that the available sources do not cover it.
- Label each fact with the tool that returned it in this conversation: [Risk model], [Guidelines]
  or [Knowledge graph]. Never label a fact with a tool that did not return it.
- End with one sentence saying this is educational information, not a diagnosis, and that a
  healthcare professional should confirm any result."""

WRAP_UP = f"""You have reached the maximum of {MAX_ITERATIONS} reasoning steps and cannot call more tools.
Write your final answer now, using only the tool results above:
1. Summarize what was found.
2. Clearly list what remains unresolved or could not be checked.
3. End with the educational disclaimer."""


def text_of(content) -> str:
    """Gemini may return text as a string or as a list of parts; keep only the text."""
    if isinstance(content, str):
        return content.strip()
    return " ".join(p.get("text", "") for p in content
                    if isinstance(p, dict) and p.get("type") == "text").strip()


def short(text: str, limit: int = 300) -> str:
    """Shorten long tool outputs so the console log stays readable."""
    return text if len(text) <= limit else text[:limit] + " ..."


def log(line: str = "") -> None:
    """Print a log line and also append it to logs/agent_log.txt, so no run is lost."""
    print(line)
    try:
        LOG_FILE.parent.mkdir(exist_ok=True)
        with LOG_FILE.open("a", encoding="utf-8") as f:
            f.write(line + "\n")
    except OSError:
        pass                                        # logging must never break the agent


def agent_node(state: AgentState):
    iteration = state.get("iteration_count", 0) + 1
    messages = [SystemMessage(content=SYSTEM_PROMPT)] + state["messages"]

    if iteration == 1 and state["messages"]:                         # new question -> log a header
        question = text_of(state["messages"][-1].content)
        log(f"\n===== {datetime.now():%Y-%m-%d %H:%M:%S} | QUESTION: {question}")

    if iteration >= MAX_ITERATIONS:                                   # limit reached -> forced answer
        response = llm_final.invoke(messages + [SystemMessage(content=WRAP_UP)])
        log(f"\n[Iteration {iteration}] action=forced_final_answer (limit of {MAX_ITERATIONS} reached)")
        log(f"  answer: {short(text_of(response.content))}")
        return {"messages": [response], "iteration_count": iteration}

    response = llm_with_tools.invoke(messages)                       # normal decision step
    reasoning = text_of(response.content)
    if response.tool_calls:
        log(f"\n[Iteration {iteration}] action=call_tools")
        if reasoning:
            log(f"  reasoning: {reasoning}")
        for call in response.tool_calls:
            log(f"  tool input  -> {call['name']}({json.dumps(call['args'])})")
    else:
        log(f"\n[Iteration {iteration}] action=respond (final answer or question to the user)")
        log(f"  answer: {short(reasoning)}")
    return {"messages": [response], "iteration_count": iteration}


def tools_node(state: AgentState):
    result = tool_executor.invoke(state)            # LangGraph's ToolNode runs every requested tool
    new_results = []
    for msg in result["messages"]:                  # one ToolMessage per tool call
        log(f"  tool output <- {msg.name}: {short(str(msg.content))}")
        try:
            output = json.loads(msg.content)
        except (json.JSONDecodeError, TypeError):
            output = msg.content
        new_results.append({"iteration": state["iteration_count"], "tool": msg.name, "output": output})
    return {"messages": result["messages"], "tool_results": new_results}


def should_continue(state: AgentState):
    if state["iteration_count"] >= MAX_ITERATIONS:
        return END
    last = state["messages"][-1]
    if isinstance(last, AIMessage) and last.tool_calls:
        return "tools"
    return END


workflow = StateGraph(AgentState)
workflow.add_node("agent", agent_node)
workflow.add_node("tools", tools_node)              # our wrapper instead of the bare ToolNode
workflow.add_edge(START, "agent")
workflow.add_conditional_edges("agent", should_continue, {"tools": "tools", END: END})
workflow.add_edge("tools", "agent")

app = workflow.compile()

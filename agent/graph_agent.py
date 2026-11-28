import json
from typing import Annotated, TypedDict
from langchain_core.messages import AIMessage, SystemMessage
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode
from agent.llm_config import get_llm
from tools.graph_tool import query_medical_graph
from tools.ml_tool import predict_diabetes_risk
from tools.vector_tool import search_diabetes_guidelines

class AgentState(TypedDict):
    messages: Annotated[list, add_messages]
    iteration_count: int
    
tools = [predict_diabetes_risk, search_diabetes_guidelines, query_medical_graph]
llm = get_llm().bind_tools(tools)

SYSTEM_PROMPT = """You are an educational Diabetes Risk Assessment Assistant.
Select tools dynamically based on what the user needs:
- predict_diabetes_risk: requires age, bmi, hba1c_level, and blood_glucose_level (plus optional hypertension, heart_disease, gender, smoking_history). If core metrics are missing, ask the user before predicting.
- search_diabetes_guidelines: for prevention, lifestyle, and diagnostic threshold explanations.
- query_medical_graph: for structured relationships between conditions, symptoms, risk factors, and screening tests.
Base your response strictly on tool results, never invent values, and include a brief educational disclaimer."""

def agent_node(state: AgentState):
    iteration = state.get("iteration_count", 0) + 1
    messages = [SystemMessage(content=SYSTEM_PROMPT)] + state["messages"]
    
    if iteration > 5:
        wrap_up = SystemMessage(
            content="Maximum 5 iterations reached. Provide a final answer summarizing what was found so far and clearly stating what remains unresolved."
        )
        final_msg = get_llm().invoke(messages + [wrap_up])
        print(f"[Iteration {iteration}] Action: max_iterations_wrapup")
        return {"messages": [final_msg], "iteration_count": iteration}
    
    response = llm.invoke(messages)
    action = "tool_call" if response.tool_calls else "final_answer"
    print(f"[Iteration {iteration} Action: {action} | Tool Calls: {json.dumps(response.tool_calls)}]")
    return {"messages": [response], "iteration_count": iteration}

def should_continue(state: AgentState):
    last_msg = state["messages"][-1]
    if state["iteration_count"] > 5:
        return END
    if isinstance(last_msg, AIMessage) and last_msg.tool_calls:
        return "tools"
    return END

workflow = StateGraph(AgentState)
workflow.add_node("agent", agent_node)
workflow.add_node("tools", ToolNode(tools))
workflow.add_edge(START, "agent")
workflow.add_conditional_edges("agent", should_continue, {"tools": "tools", END: END})
workflow.add_edge("tools", "agent")

app = workflow.compile()

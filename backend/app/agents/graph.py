"""AwareX multi-agent incident analysis workflow (LangGraph).

Eleven cooperating agents process an incident end-to-end:

  vision_analyst → temporal_memory → context_understanding → threat_assessment
    → knowledge_retrieval → reasoning (Gemini) → prediction → response_planning
    → report_generation → notification → dashboard

Design notes:
- Deterministic agents (memory, threat, retrieval) never call the LLM; the
  Reasoning Agent makes ONE structured Gemini call that also yields the
  prediction — a cost-aware "selective attention" design.
- If LangGraph is not installed the same node functions run sequentially,
  so the pipeline never breaks.
- Report/notification/dashboard nodes only mark intent here; the incident
  service executes those side effects (DB writes, PDF, email) — keeping the
  graph pure and testable.
"""

from __future__ import annotations

import logging
from typing import Any, TypedDict

from app.core.config import settings
from app.cv.scene import classify_scene
from app.llm import gemini
from app.rag.knowledge_base import knowledge_base
from app.threat.engine import threat_engine

logger = logging.getLogger(__name__)


class AgentState(TypedDict, total=False):
    # Inputs
    camera_id: int | None
    camera_name: str
    frame_jpeg: bytes | None
    detections: list[dict]
    memory_summary: str
    recent_events: list[dict]
    # Agent outputs
    vision_report: str
    scene_context: str
    context_brief: str
    threat: dict
    sops: list[dict]
    reasoning: dict
    prediction: str
    response_plan: str
    should_report: bool
    should_notify: bool
    dashboard_payload: dict
    agent_trace: list[dict]


def _trace(state: AgentState, agent: str, output: str) -> None:
    state.setdefault("agent_trace", []).append({"agent": agent, "output": output[:1500]})


# ----------------------------------------------------------------- agents

def vision_analyst(state: AgentState) -> AgentState:
    """Agent 1 — describes every visual entity in the current frame."""
    detections = state.get("detections", [])
    if not detections:
        report = "No objects detected in the current frame."
    else:
        by_class: dict[str, int] = {}
        for d in detections:
            by_class[d["class"]] = by_class.get(d["class"], 0) + 1
        parts = [f"{count}× {cls}" for cls, count in sorted(by_class.items(), key=lambda x: -x[1])]
        tracked = [d for d in detections if d.get("track_id") is not None]
        report = (
            f"Detected {len(detections)} objects: {', '.join(parts)}. "
            f"{len(tracked)} carry persistent track IDs."
        )
    state["vision_report"] = report
    state["scene_context"] = classify_scene(detections)
    _trace(state, "Vision Analyst", f"{report} Scene: {state['scene_context']}")
    return state


def temporal_memory_agent(state: AgentState) -> AgentState:
    """Agent 2 — surfaces event memory across frames (provided by TemporalMemory)."""
    summary = state.get("memory_summary") or "No temporal memory available."
    _trace(state, "Temporal Memory", summary)
    return state


def context_understanding(state: AgentState) -> AgentState:
    """Agent 3 — fuses the current frame with historical observations."""
    brief = (
        f"SCENE: {state.get('scene_context', 'unknown')}\n"
        f"CURRENT FRAME: {state.get('vision_report', '')}\n"
        f"MEMORY:\n{state.get('memory_summary', 'none')}"
    )
    state["context_brief"] = brief
    _trace(state, "Context Understanding", brief)
    return state


def threat_assessment(state: AgentState) -> AgentState:
    """Agent 4 — computes the explainable Threat Index from recent events."""
    evaluation = threat_engine.evaluate(state.get("recent_events", []))
    state["threat"] = evaluation
    _trace(state, "Threat Assessment", threat_engine.explain(evaluation))
    return state


def knowledge_retrieval(state: AgentState) -> AgentState:
    """Agent 5 — retrieves relevant SOPs from the knowledge base."""
    threat = state.get("threat", {})
    event_types = {c["event_type"] for c in threat.get("contributions", [])}
    query = " ".join(event_types) or state.get("scene_context", "surveillance")
    sops = knowledge_base.retrieve(query, k=2) if event_types or threat.get("score", 0) > 0 else []
    state["sops"] = sops
    _trace(state, "Knowledge Retrieval",
           f"Query: '{query}' → {[s['name'] for s in sops] or 'no SOPs needed'}")
    return state


async def reasoning_agent(state: AgentState) -> AgentState:
    """Agent 6+7 — Gemini-powered reasoning and prediction (single structured call)."""
    threat = state.get("threat", {})
    sop_text = "\n\n".join(
        f"### SOP {s['name']}\n{s['content'][:1200]}" for s in state.get("sops", [])
    ) or "None retrieved."
    prompt = f"""You are the Reasoning Agent of AwareX, an autonomous surveillance intelligence platform.

## Situation Brief
{state.get('context_brief', '')}

## Threat Engine Output (rule-based, explainable)
Score: {threat.get('score', 0)}/100 — Level: {threat.get('level', 'LOW')}
Contributions: {[c['event_type'] + ' +' + str(c['contribution']) for c in threat.get('contributions', [])[:8]]}

## Relevant Standard Operating Procedures
{sop_text}

A snapshot of the scene is attached (faces may be blurred for privacy).

Respond with a JSON object:
{{
  "summary": "2-3 sentence natural-language incident summary",
  "reasoning": "detailed explanation of the threat assessment, referencing the temporal history and visual evidence",
  "prediction": "the most likely next events based on the observed behaviour pattern",
  "recommendation": "concrete, prioritized actions for security staff, grounded in the SOPs above",
  "confidence": 0.0-1.0,
  "agrees_with_threat_level": true/false,
  "suggested_level": "LOW|MEDIUM|HIGH|CRITICAL"
}}"""

    result = await gemini.generate_json(prompt, image_jpeg=state.get("frame_jpeg"))
    if result is None:
        # Rule-based fallback keeps the platform functional without an API key.
        contributions = threat.get("contributions", [])
        top = ", ".join(c["event_type"] for c in contributions[:3]) or "no notable events"
        result = {
            "summary": f"{state.get('scene_context', 'Scene')} — threat level {threat.get('level', 'LOW')} ({top}).",
            "reasoning": "LLM unavailable; assessment from the explainable threat engine:\n"
                         + threat_engine.explain(threat),
            "prediction": "Insufficient reasoning capability without LLM; continue monitoring.",
            "recommendation": (state.get("sops") or [{}])[0].get("content", "Continue routine monitoring.")[:600],
            "confidence": 0.4,
            "agrees_with_threat_level": True,
            "suggested_level": threat.get("level", "LOW"),
        }
    state["reasoning"] = result
    state["prediction"] = str(result.get("prediction", ""))
    _trace(state, "Reasoning (Gemini)", result.get("reasoning", ""))
    _trace(state, "Prediction", state["prediction"])
    return state


def response_planning(state: AgentState) -> AgentState:
    """Agent 8 — merges LLM recommendation with SOP references into an action plan."""
    reasoning = state.get("reasoning", {})
    plan = str(reasoning.get("recommendation", "Continue monitoring."))
    sop_names = [s["name"] for s in state.get("sops", [])]
    if sop_names:
        plan += f"\n\n(Grounded in SOPs: {', '.join(sop_names)})"
    state["response_plan"] = plan
    _trace(state, "Response Planning", plan)
    return state


def report_generation(state: AgentState) -> AgentState:
    """Agent 9 — flags whether a PDF incident report should be generated."""
    level = state.get("threat", {}).get("level", "LOW")
    state["should_report"] = level in {"MEDIUM", "HIGH", "CRITICAL"}
    _trace(state, "Report Generation", f"PDF report {'queued' if state['should_report'] else 'not required'} (level {level})")
    return state


def notification_agent(state: AgentState) -> AgentState:
    """Agent 10 — decides notification channels by severity."""
    level = state.get("threat", {}).get("level", "LOW")
    state["should_notify"] = level in {"HIGH", "CRITICAL"}
    _trace(state, "Notification", f"Alerts {'dispatching (email/WhatsApp/browser)' if state['should_notify'] else 'suppressed'} at level {level}")
    return state


def dashboard_agent(state: AgentState) -> AgentState:
    """Agent 11 — prepares the real-time dashboard payload."""
    reasoning = state.get("reasoning", {})
    threat = state.get("threat", {})
    state["dashboard_payload"] = {
        "summary": reasoning.get("summary", ""),
        "threat_level": threat.get("level", "LOW"),
        "threat_score": threat.get("score", 0),
        "prediction": state.get("prediction", ""),
        "recommendation": state.get("response_plan", ""),
        "confidence": reasoning.get("confidence", 0),
    }
    _trace(state, "Dashboard", "Real-time payload prepared for broadcast")
    return state


# ----------------------------------------------------------------- graph

_ORDERED_NODES = [
    ("vision_analyst", vision_analyst),
    ("temporal_memory", temporal_memory_agent),
    ("context_understanding", context_understanding),
    ("threat_assessment", threat_assessment),
    ("knowledge_retrieval", knowledge_retrieval),
    ("reasoning_prediction", reasoning_agent),  # name must differ from the 'reasoning' state key
    ("response_planning", response_planning),
    ("report_generation", report_generation),
    ("notification", notification_agent),
    ("dashboard", dashboard_agent),
]

_compiled_graph = None
_use_langgraph = None


def _build_langgraph():
    from langgraph.graph import END, StateGraph

    graph = StateGraph(AgentState)
    for name, fn in _ORDERED_NODES:
        graph.add_node(name, fn)
    graph.set_entry_point(_ORDERED_NODES[0][0])
    for (name_a, _), (name_b, _) in zip(_ORDERED_NODES, _ORDERED_NODES[1:]):
        graph.add_edge(name_a, name_b)
    graph.add_edge(_ORDERED_NODES[-1][0], END)
    return graph.compile()


async def run_incident_analysis(state: AgentState) -> AgentState:
    """Run the full 11-agent workflow over an incident state."""
    global _compiled_graph, _use_langgraph
    if _use_langgraph is None:
        try:
            _compiled_graph = _build_langgraph()
            _use_langgraph = True
            logger.info("LangGraph agent workflow compiled")
        except ImportError:
            _use_langgraph = False
            logger.warning("langgraph not installed — running agents sequentially")

    if _use_langgraph and _compiled_graph is not None:
        result: Any = await _compiled_graph.ainvoke(state)
        return result

    for _, fn in _ORDERED_NODES:
        maybe = fn(state)
        state = await maybe if hasattr(maybe, "__await__") else maybe  # type: ignore[assignment]
    return state

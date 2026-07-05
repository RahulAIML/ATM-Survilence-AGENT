# AwareX — Research Contributions & Future Scope

## Problem statement

Conventional video analytics classifies threats per frame, producing high false-positive rates on
behaviours that are only meaningful *over time* (loitering, object abandonment, escalation), and
offers no explanation an operator can audit. LLM-based approaches invert the problem: they reason
well but are too expensive and slow to run on every frame.

AwareX proposes a **memory-augmented, selectively-attentive multi-agent architecture** that keeps
continuous perception cheap and rule-explainable, and spends LLM reasoning only where it changes
outcomes.

## Contributions

### C1 — Memory-augmented threat reasoning
Temporal memory (per-track position history, dwell time, event timeline) is injected into the LLM
prompt, so reasoning is conditioned on *behaviour over minutes*, not a single frame.
**Evaluation:** ablation — run identical videos with memory ON vs OFF (empty `memory_summary`);
compare threat-level accuracy and false-positive rate against a hand-labelled ground truth
(suggested: 10–15 staged clips covering loitering/abandonment/normal activity).

### C2 — Selective attention (hierarchical CV→LLM escalation)
Detectors + behaviour rules run every Nth frame at negligible cost; the 11-agent LLM workflow is
invoked only when the explainable Threat Index crosses a threshold, with cooldown.
**Evaluation:** tokens and API calls per hour of footage vs a per-frame-LLM baseline; measure
detection latency of true incidents. Expected result: >95% token reduction at equal recall on
staged incidents.

### C3 — Explainable dynamic Threat Index
Weighted, exponentially time-decayed event scoring where every point is attributable
(`threat_breakdown` is persisted per incident). Configurable at runtime; the LLM may *agree or
dissent* (`agrees_with_threat_level`), which itself is an auditable signal.
**Evaluation:** operator study — time-to-understand an alert with breakdown vs without; calibration
plot of Threat Index vs human-judged severity.

### C4 — SOP-grounded response generation (RAG)
Recommendations are grounded in retrieved Standard Operating Procedures rather than free-formed.
**Evaluation:** LLM-as-judge or expert rubric scoring of recommendation actionability/correctness
with RAG ON vs OFF over the same incidents.

### C5 — Privacy-preserving cloud reasoning
Faces are blurred *before* persistence or cloud transmission — a deployable answer to the central
ethical objection to LLM-based surveillance.

## Suggested experimental protocol (for the thesis)

1. Record/collect ~15 short clips (staged): 5 normal, 5 single-behaviour (loiter, run, abandon…), 5 compound escalation scenarios.
2. Label ground-truth threat level per clip segment.
3. Run four configurations: (a) per-frame LLM baseline, (b) AwareX full, (c) AwareX memory-off, (d) AwareX RAG-off.
4. Report: precision/recall per threat level, tokens/hour, mean incident latency, and qualitative agent-trace case studies.

## Future scope

- **Person re-identification** across cameras (OSNet/embedding gallery — `object_tracks.meta` is ready for embedding storage).
- Custom-trained fire/smoke/weapon models (the `CustomYoloDetector` slot exists; train on D-Fire / weapons datasets).
- **Multi-camera fusion** — cross-camera track handoff and global timelines.
- Vision-language models for open-vocabulary event description (replace deterministic scene classifier).
- Learned threat weights (fit from operator feedback rather than hand-set).
- Edge deployment (Jetson) with the LLM tier remaining in the cloud.
- On-line SMS via Twilio programmable messaging (architecture already channel-pluggable).

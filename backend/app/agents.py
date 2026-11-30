import uuid
from datetime import datetime, timezone

from .ai import model_answer
from .detection import risk
from .knowledge import search


def utcnow():
    return datetime.now(timezone.utc).isoformat()


async def run_investigation(db, question, state, alerts, assets):
    """Run the six specialist stages sequentially and retain a complete evidence trace."""
    affected_ids = {alert["asset_id"] for alert in alerts}
    affected_assets = [asset for asset in assets if asset["id"] in affected_ids]

    stages = []

    def stage(name, task, result):
        stages.append({
            "agent": name,
            "task": task,
            "status": "completed",
            "started_at": utcnow(),
            "result": result,
        })

    stage("Sentinel", "Detection review", {
        "active_alert_count": len(alerts),
        "severity_counts": {
            severity: sum(1 for alert in alerts if alert["severity"] == severity)
            for severity in ("critical", "high", "medium", "low")
        },
        "process_state": state["process_state"],
    })

    stage("Atlas", "Asset context", {
        "affected_assets": affected_assets,
        "inventory_count": len(assets),
    })

    stage("Sherlock", "Evidence correlation", [
        {
            "alert_id": alert.get("id"),
            "asset_id": alert["asset_id"],
            "title": alert["title"],
            "severity": alert["severity"],
            "evidence": alert["evidence"],
        }
        for alert in alerts
    ])

    risk_score = risk(state)
    stage("Oracle", "Operational risk", {
        "risk_score": risk_score,
        "process_state": state["process_state"],
        "scenario": state["scenario"],
        "calculation": "deterministic-rule-correlation",
    })

    docs = search(db, question + " water tower PLC Modbus safety", 6)
    stage("Athena", "Knowledge retrieval", [
        {
            "document_id": document["document_id"],
            "filename": document["filename"],
            "score": document["score"],
            "excerpt": document["chunk"][:220],
        }
        for document in docs
    ])

    evidence = {
        "question": question,
        "process_state": state,
        "alerts": alerts,
        "affected_assets": affected_assets,
        "knowledge": docs,
    }
    prompt = (
        "You are a defensive OT security analyst. Answer only from the supplied evidence. "
        "Separate observed facts, hypotheses, unknowns, and confidence. Do not claim malicious "
        "activity without proof. Never advise unapproved controller, PLC, pump, valve, or dosing writes. "
        "Give site-approved, defensive next steps.\n"
        "QUESTION: " + question + "\nEVIDENCE: " + str(evidence)
    )

    answer, provider = await model_answer(prompt)
    if not answer:
        observations = "; ".join(alert["description"] for alert in alerts)
        answer = (
            "Observed process state: " + state["process_state"] + ". "
            + ("Active detections: " + observations + ". " if observations else "No active rule-based detections in this snapshot. ")
            + "These observations do not prove malicious activity. Verify sensor integrity, preserve "
              "timestamped evidence, review authorized configuration changes, and follow the site's "
              "approved safety and incident-response procedures."
        )

    stage("Guardian", "Defensive response plan", [
        "Preserve timestamped process, telemetry, network, and configuration evidence.",
        "Validate critical measurements with independent instruments and approved procedures.",
        "Review authorized engineering access and recent configuration changes.",
        "Coordinate containment and recovery with operations and qualified safety personnel.",
        "Do not make unapproved controller changes or isolate systems when doing so could create physical hazards.",
    ])

    investigation_id = "AEG-INV-" + uuid.uuid4().hex[:12].upper()
    return {
        "investigation_id": investigation_id,
        "created_at": utcnow(),
        "answer": answer,
        "model_provider": provider,
        "risk_score": risk_score,
        "coordination": {
            "mode": "sequential-evidence-pipeline",
            "stage_count": len(stages),
            "all_stages_completed": all(stage["status"] == "completed" for stage in stages),
        },
        "agent_trace": stages,
        "citations": [
            {
                "document_id": document["document_id"],
                "filename": document["filename"],
                "score": document["score"],
                "excerpt": document["chunk"][:280],
            }
            for document in docs
        ],
        "evidence_summary": {
            "active_alert_count": len(alerts),
            "affected_asset_count": len(affected_assets),
            "document_count": len(docs),
        },
    }

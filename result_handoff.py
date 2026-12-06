import json
from urllib.parse import urlsplit

from google.adk import Event, Workflow
from google.adk.workflow import START


ACTIVE = frozenset({"queued", "submitting", "running"})
PUBLIC_FAILURES = frozenset({
    "insufficient_balance", "invalid_input", "content_rejected",
    "cancelled_before_submit", "generation_failed",
})


def project_task(task: dict) -> str:
    """Project one already-authorized task detail before ADK sees it."""
    status = task.get("status")
    if not isinstance(status, str) or status not in ACTIVE | {"succeeded", "failed", "needs_review"}:
        raise ValueError("Unrecognized task status")
    reason = task.get("error_code")
    failure = (
        reason if isinstance(reason, str) and reason in PUBLIC_FAILURES else "unknown"
    ) if status == "failed" else None
    positions = []
    if status == "succeeded":
        outputs = task.get("outputs")
        if not isinstance(outputs, list):
            raise ValueError("Expected outputs from the individual task detail")
        for index, value in enumerate(outputs):
            if not isinstance(value, str):
                continue
            try:
                url = urlsplit(value)
            except ValueError:
                continue
            if url.scheme == "https" and url.hostname and url.username is None and url.password is None:
                positions.append(index)
    return json.dumps({"status": status, "failure": failure, "positions": positions})


def classify(node_input: str):
    data = json.loads(node_input)
    status = data["status"]
    if status == "succeeded":
        route = "handoff" if data["positions"] else "missing"
    elif status == "failed":
        route = "failure"
    elif status == "needs_review":
        route = "reconcile"
    else:
        route = "wait"
    yield Event(output=data, route=route)


def handoff(node_input: dict):
    return {"action": "use_private_result_slots", "positions": node_input["positions"]}


def missing(_node_input: dict):
    return {"action": "review_missing_result"}


def failure(node_input: dict):
    return {"action": "review_failure", "reason": node_input["failure"]}


def reconcile(_node_input: dict):
    return {"action": "reconcile_existing_task"}


def wait(_node_input: dict):
    return {"action": "wait_for_existing_task"}


root_agent = Workflow(
    name="giky_result_handoff",
    edges=[
        (START, classify),
        (classify, {"handoff": handoff, "missing": missing, "failure": failure,
                    "reconcile": reconcile, "wait": wait}),
    ],
)

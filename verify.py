import asyncio

from google.adk.runners import InMemoryRunner
from google.genai import types

from result_handoff import project_task, root_agent


async def execute(task):
    runner = InMemoryRunner(agent=root_agent, app_name="giky_fixture")
    session = await runner.session_service.create_session(app_name="giky_fixture", user_id="fixture")
    payload = project_task(task)
    message = types.Content(role="user", parts=[types.Part(text=payload)])
    events = [event async for event in runner.run_async(
        user_id="fixture", session_id=session.id, new_message=message
    )]
    serialized = "\n".join(event.model_dump_json() for event in events)
    stored = await runner.session_service.get_session(
        app_name="giky_fixture", user_id="fixture", session_id=session.id
    )
    assert "asset.example" not in serialized
    assert "synthetic-private" not in serialized
    assert "asset.example" not in stored.model_dump_json()
    assert "synthetic-private" not in stored.model_dump_json()
    outputs = [event.output for event in events if isinstance(event.output, dict) and "action" in event.output]
    assert len(outputs) == 1, serialized
    return outputs[0]


async def verify():
    outputs = [
        "https://asset.example/result.png?synthetic-private=1",
        "http://asset.example/insecure",
        "https://synthetic-private:fake@asset.example/credentials",
        "https://asset.example/second.png",
    ]
    assert await execute({"status": "succeeded", "outputs": outputs}) == {
        "action": "use_private_result_slots", "positions": [0, 3]
    }
    assert await execute({"status": "succeeded", "outputs": outputs[1:3]}) == {
        "action": "review_missing_result"
    }
    assert await execute({"status": "needs_review", "outputs": outputs}) == {
        "action": "reconcile_existing_task"
    }
    assert await execute({"status": "running", "outputs": outputs}) == {
        "action": "wait_for_existing_task"
    }
    assert await execute({"status": "failed", "outputs": outputs, "error_code": "content_rejected"}) == {
        "action": "review_failure", "reason": "content_rejected"
    }
    assert await execute({"status": "failed", "error_code": "synthetic-private"}) == {
        "action": "review_failure", "reason": "unknown"
    }
    print("Google ADK 2.16.0 verified five native routes and session redaction in isolation.")


asyncio.run(verify())

# Route existing Giky media results with Google ADK

This Google ADK 2.16.0 workflow routes the response from an existing [Giky API](https://gikyapi.com/) media task into a private operational next step. An application already authorized to read one task passes its detail to `project_task` before starting ADK. The projection contains a status, a bounded failure category and positions in the caller's result list. It omits task IDs, private result URLs and unrecognized provider error text.

The workflow uses ADK's native conditional edges. A succeeded task with usable HTTPS outputs returns private result positions. Succeeded with missing results goes to review. A failed task goes to failure review, needs_review stays in reconciliation, and an active task stays in wait. No branch creates, polls or downloads anything. The calling application keeps access to its original task detail and enforces authentication, storage and any delivery rules.

On Python 3.11 or later, install the pinned dependency into a virtual environment and run:

    python -m pip install -r requirements.txt
    python verify.py

The synthetic case uses a succeeded task with valid outputs in positions zero and three. Native in-memory runs cover all five actions and assert that private URL markers never appear in ADK events or the saved session. The example requires no key, provider, model or live request. For actual task statuses and result retrieval, see the [Giky API docs](https://gikyapi.com/docs/).

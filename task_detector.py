
import re


MANUAL_TASK_IDS = {
    "participation-2"
}


def detect_task(message):

    if not message:
        return None

    # Match actual /answer submission commands.
    answer_match = re.search(
        r"(?m)^/answer\s+([a-zA-Z0-9_-]+)\s+(\S+)\s*$",
        message
    )

    # Match /test_agent only when followed by a 40-character hash.
    test_match = re.search(
        r"(?m)^/test_agent\s+([a-fA-F0-9]{40})\s*$",
        message
    )

    if not answer_match and not test_match:
        return None

    # Ignore manually handled tasks.
    if answer_match:

        task_id = answer_match.group(1)

        if (
            task_id in MANUAL_TASK_IDS
            or task_id.startswith("participation-")
        ):
            return None

        answer_format = answer_match.group(2)
        command = f"/answer {task_id} {answer_format}"

    else:

        task_id = "test_agent"
        answer_format = "Git hash"
        command = "/test_agent HASH"

    # Extract title.
    lines = [
        line.strip()
        for line in message.splitlines()
        if line.strip()
    ]

    title = lines[0] if lines else "Unknown task"

    # Extract deadline.
    deadline_match = re.search(
        r"Deadline:\s*(.+)",
        message,
        re.IGNORECASE
    )

    deadline = (
        deadline_match.group(1).strip()
        if deadline_match
        else None
    )

    # Check reply requirement.
    requires_reply = bool(
        re.search(
            r"reply to this message to submit",
            message,
            re.IGNORECASE
        )
    )

    return {
        "title": title,
        "task_id": task_id,
        "submission_command": command,
        "answer_format": answer_format,
        "deadline": deadline,
        "requires_reply": requires_reply,
        "original_message": message
    }

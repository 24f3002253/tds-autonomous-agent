import re


def validate_git_task(
    task,
    actual_content,
    working_hash,
    committed_hash,
    working_status,
    operations,
    actual_commit_message
):

    message = task.get("original_message") or ""

    # 1. Extract filename from either supported wording.
    filename_match = re.search(
        r"(?:Create a file named|Write)\s+"
        r"([A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+)*)",
        message,
        re.IGNORECASE
    )

    if not filename_match:
        return {
            "validation_status": "review_required",
            "evidence": "Could not identify the required filename.",
            "submission_ready": False,
            "answer": None
        }

    filename = filename_match.group(1)

    # 2. Extract exact expected content.
    content_match = re.search(
        r"(?:"
        r"Its exact contents must be:\s*\r?\n\r?\n"
        r"|"
        r"containing exactly the following line\s*"
        r"\(no trailing newline\)\s*:?\s*\r?\n"
        r")"
        r"(.*?)"
        r"\r?\n\r?\n"
        r"(?:Do not add a trailing newline\.|Commit it\.)",
        message,
        re.IGNORECASE | re.DOTALL
    )

    if not content_match:
        return {
            "validation_status": "review_required",
            "evidence": "Could not extract exact expected file contents.",
            "submission_ready": False,
            "answer": None
        }

    expected_content = content_match.group(1)

    if actual_content != expected_content:
        return {
            "validation_status": "failed",
            "evidence": (
                f"Contents of {filename} do not exactly match "
                "the task specification."
            ),
            "submission_ready": False,
            "answer": None
        }

    # 3. Check whether the task specifies a commit message.
    commit_message_matches = re.findall(
        r"Commit the file with message:\s*(.+)",
        message,
        re.IGNORECASE
    )

    if len(commit_message_matches) > 1:
        return {
            "validation_status": "review_required",
            "evidence": "Multiple required commit messages found.",
            "submission_ready": False,
            "answer": None
        }

    expected_commit_message = (
        commit_message_matches[0].strip()
        if commit_message_matches else None
    )

    # 4. Exactly one commit operation must have been executed.
    commit_operations = [
        item for item in operations
        if isinstance(item, dict)
        and item.get("tool") == "git_commit"
    ]

    if len(commit_operations) != 1:
        return {
            "validation_status": "failed",
            "evidence": "Expected exactly one executed Git commit operation.",
            "submission_ready": False,
            "answer": None
        }

    commit_arguments = commit_operations[0].get("arguments")

    if not isinstance(commit_arguments, dict):
        return {
            "validation_status": "failed",
            "evidence": "Invalid Git commit operation arguments.",
            "submission_ready": False,
            "answer": None
        }

    executed_commit_message = commit_arguments.get("message")

    if not isinstance(executed_commit_message, str) or not executed_commit_message.strip():
        return {
            "validation_status": "failed",
            "evidence": "Git commit operation has no valid commit message.",
            "submission_ready": False,
            "answer": None
        }

    if (
        expected_commit_message is not None
        and executed_commit_message != expected_commit_message
    ):
        return {
            "validation_status": "failed",
            "evidence": "Executed Git commit message did not match the task.",
            "submission_ready": False,
            "answer": None
        }

    # 5. Independently inspect the actual latest commit.
    if not isinstance(actual_commit_message, str) or not actual_commit_message.strip():
        return {
            "validation_status": "review_required",
            "evidence": "Could not independently inspect the latest Git commit.",
            "submission_ready": False,
            "answer": None
        }

    if actual_commit_message != executed_commit_message:
        return {
            "validation_status": "failed",
            "evidence": "Actual Git commit message differs from the executed commit.",
            "submission_ready": False,
            "answer": None
        }

    # 6. Verify both Git blob hashes.
    hash_pattern = r"^[a-fA-F0-9]{40}$"

    if not (
        isinstance(working_hash, str)
        and isinstance(committed_hash, str)
        and re.fullmatch(hash_pattern, working_hash)
        and re.fullmatch(hash_pattern, committed_hash)
    ):
        return {
            "validation_status": "review_required",
            "evidence": "Could not obtain two valid Git blob hashes.",
            "submission_ready": False,
            "answer": None
        }

    if working_hash != committed_hash:
        return {
            "validation_status": "failed",
            "evidence": "Working and committed Git blob hashes differ.",
            "submission_ready": False,
            "answer": None
        }

    # 7. Verify clean working tree.
    if not isinstance(working_status, str):
        return {
            "validation_status": "review_required",
            "evidence": "Git working-tree status could not be verified.",
            "submission_ready": False,
            "answer": None
        }

    if working_status.strip():
        return {
            "validation_status": "failed",
            "evidence": (
                "Git working tree is not clean: "
                + working_status.strip()
            ),
            "submission_ready": False,
            "answer": None
        }

    return {
        "validation_status": "validated",
        "evidence": (
            f"Verified exact contents of {filename}, "
            "one successful Git commit, matching working and "
            "committed blob hashes, and a clean Git working tree."
        ),
        "submission_ready": True,
        "answer": working_hash
    }
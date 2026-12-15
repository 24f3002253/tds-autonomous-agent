
import asyncio
import uuid
import task_controller

from database import (
    initialize_database,
    save_task,
    get_all_tasks
)

from task_controller import execute_git_task
from task_tools import (
    read_file,
    git_blob_hash,
    git_committed_blob_hash,
    git_status
)


TASK_ID = f"git-hash-test-{uuid.uuid4().hex[:8]}"


async def main():

    print("=" * 55)
    print("GIT CONTROLLER TEST")
    print("=" * 55)

    initialize_database()

    # ---------------------------------
    # TEST 1: Prepare harmless Git task
    # ---------------------------------

    print("\nTEST 1: Preparing sample task")

    content = "The robots demand a vacation. 255F21F57FE3"




    async def fake_generate_operation_plan(task):
        print("[TEST] Using predefined Git operation plan. No Gemini API call.")

        return {
            "operations": [
                {
                    "tool": "write_file",
                    "arguments": {
                        "filename": "awake.txt",
                        "content": content
                    }
                },
                {
                    "tool": "git_init",
                    "arguments": {}
                },
                {
                    "tool": "git_configure_identity",
                    "arguments": {}
                },
                {
                    "tool": "git_add",
                    "arguments": {
                        "filename": "awake.txt"
                    }
                },
                {
                    "tool": "git_commit",
                    "arguments": {
                        "message": "Complete TDS task"
                    }
                },
                {
                    "tool": "git_blob_hash",
                    "arguments": {
                        "filename": "awake.txt"
                    }
                },
                {
                    "tool": "git_committed_blob_hash",
                    "arguments": {
                        "filename": "awake.txt"
                    }
                },
                {
                    "tool": "git_status",
                    "arguments": {}
                }
            ],
            "validation_notes": "Deterministic test plan."
        }

    task_controller.generate_operation_plan = fake_generate_operation_plan




    task = {
        "task_id": TASK_ID,
        "title": "Agent, are you awake?",
        "original_message": f"""
Create a file named awake.txt.

Its exact contents must be:

{content}

Do not add a trailing newline.

Then:
1. Initialize a Git repository.
2. Configure Git identity locally.
3. Stage awake.txt.
4. Commit the file with message: Complete TDS task
5. Calculate the Git blob hash of awake.txt.
6. Verify the committed blob hash matches the calculated hash.

Return the blob hash as the final answer.
""",
        "submission_command": None,
        "answer_format": "HASH",
        "deadline": None,
        "requires_reply": False
    }

    chat_id = -1001234567890
    message_id = 900002

    saved = save_task(task, chat_id, message_id)

    if not saved:
        print("Task already exists.")
        print("Change TASK_ID in this test file before rerunning.")
        return

    print("PASSED: Task saved.")

    # ---------------------------------
    # TEST 2: Execute Git controller
    # ---------------------------------

    print("\nTEST 2: Execute Git operation planner")

    result = await execute_git_task(
        task,
        chat_id,
        message_id
    )

    print("\nController result:")
    print(result)

    if not result.get("success"):
        print("\nFAILED: Git controller execution.")
        return

    print("\nPASSED: Git operations executed.")

    # ---------------------------------
    # TEST 3: Verify exact file contents
    # ---------------------------------

    print("\nTEST 3: Verify file contents")

    actual_content = read_file(TASK_ID, "awake.txt")

    if actual_content == content:
        print("PASSED: Exact file contents match.")
    else:
        print("FAILED: File contents do not match.")
        print("Actual:", repr(actual_content))
        return

    # ---------------------------------
    # TEST 4: Verify Git blob hashes
    # ---------------------------------

    print("\nTEST 4: Verify Git blob hashes")

    blob_hash = git_blob_hash(TASK_ID, "awake.txt")

    committed_hash = git_committed_blob_hash(
        TASK_ID,
        "awake.txt"
    )

    print("Calculated blob hash:", blob_hash)
    print("Committed blob hash:", committed_hash)

    if blob_hash == committed_hash:
        print("PASSED: Blob hashes match.")
    else:
        print("FAILED: Blob hashes do not match.")
        return

    # ---------------------------------
    # TEST 5: Verify clean Git status
    # ---------------------------------

    print("\nTEST 5: Verify Git status")

    status = git_status(TASK_ID)

    print("Git status:", repr(status))

    if not status:
        print("PASSED: Git working tree is clean.")
    else:
        print("FAILED: Git working tree is not clean.")
        return

    # ---------------------------------
    # TEST 6: Verify database
    # ---------------------------------

    print("\nTEST 6: Verify database record")

    tasks = get_all_tasks()

    matching = [
        item for item in tasks
        if item["task_id"] == TASK_ID
    ]

    if (
            matching
            and matching[0]["status"] == "executed"
            and matching[0]["answer"] == blob_hash
            and matching[0]["validation_status"] == "validated"
            and matching[0]["submission_ready"] == 1
        ):
            print("PASSED: Database record and validation state are correct.")
            print("Stored answer:", matching[0]["answer"])
            print("Validation:", matching[0]["validation_status"])
            print("Submission ready:", matching[0]["submission_ready"])
    else:
            print("FAILED: Database record or validation status incorrect.")
            if matching:
                print(dict(matching[0]))
            return

    print("\n" + "=" * 55)
    print("ALL GIT CONTROLLER TESTS PASSED")
    print("=" * 55)


if __name__ == "__main__":
    asyncio.run(main())

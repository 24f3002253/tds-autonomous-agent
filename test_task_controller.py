
import asyncio
import uuid
import task_controller
import textwrap

from database import (
    initialize_database,
    save_task,
    get_all_tasks
)

from task_controller import execute_task, is_manual_task

async def fake_generate_python_script(task):
    print("[TEST] Using predefined Python script. No Gemini API call.")

    return textwrap.dedent("""\
print("TDS controller test successful")
print("SUM=" + str(sum(range(1, 11))))
""")


async def main():

    print("=" * 55)
    print("TASK CONTROLLER TEST")
    print("=" * 55)

    initialize_database()

    # Replace Gemini generation with a deterministic test script.
    task_controller.generate_python_script = fake_generate_python_script

    # ---------------------------------
    # TEST 1: Manual task protection
    # ---------------------------------

    print("\nTEST 1: Participation Guess protection")

    manual_task = {
        "task_id": "participation-3",
        "title": "Participation Guess 3",
        "original_message": "Submit your participation guess."
    }

    if is_manual_task(manual_task):
        print("PASSED: Manual task rejected.")
    else:
        print("FAILED: Manual task was not rejected.")
        return

    # ---------------------------------
    # TEST 2: Prepare harmless task
    # ---------------------------------

    print("\nTEST 2: Prepare sample task")

    task = {
        "task_id": f"controller-smoke-test-{uuid.uuid4().hex[:8]}",
        "title": "Simple Python calculation",
        "original_message": """
Create a Python solution that:

1. Prints exactly: TDS controller test successful
2. Calculates the sum of integers from 1 to 10.
3. Prints the result as: SUM=55

Use Python only. No external packages are needed.
""",
        "submission_command": None,
        "answer_format": "TEXT",
        "deadline": None,
        "requires_reply": False
    }

    chat_id = -1001234567890
    message_id = 900001

    saved = save_task(
        task,
        chat_id,
        message_id
    )

    if not saved:
        print("Task already exists in the database.")
        print("Use a new task ID before rerunning this test.")
        return

    print("PASSED: Sample task saved.")

    # ---------------------------------
    # TEST 3: Execute controller
    # ---------------------------------

    print("\nTEST 3: Execute task controller")

    result = await execute_task(
        task,
        chat_id,
        message_id
    )

    print("\nController result:")
    print(result)

    # ---------------------------------
    # TEST 4: Validate output
    # ---------------------------------

    print("\nTEST 4: Validate execution output")

    expected = (
        "TDS controller test successful",
        "SUM=55"
    )

    answer = result.get("answer", "")

    if (
        result.get("success")
        and all(line in answer for line in expected)
    ):
        print("PASSED: Expected output received.")
    else:
        print("FAILED: Output did not match expectations.")


    if (
        result.get("validation_status") == "validated"
        and result.get("submission_ready") is True
    ):
        print("PASSED: Correct output independently validated.")
        print("PASSED: Submission readiness correctly granted.")
    else:
        print("FAILED: Unexpected validation result.")
        return
    # ---------------------------------
    # TEST 5: Verify database
    # ---------------------------------

    print("\nTEST 5: Verify database record")

    tasks = get_all_tasks()

    matching = [
        item for item in tasks
        if item["task_id"] == task["task_id"]
    ]

    if matching:
        print("Database status:", matching[0]["status"])
        print("Database answer:", matching[0]["answer"])
        print("PASSED: Task record exists.")
    else:
        print("FAILED: Task record not found.")


    print("Validation status:", matching[0]["validation_status"])
    print("Submission ready:", matching[0]["submission_ready"])

    if (
        matching[0]["status"] == "executed"
        and matching[0]["validation_status"] == "validated"
        and matching[0]["submission_ready"] == 1
    ):
        print("PASSED: Database validation state is correct.")
    else:
        print("FAILED: Incorrect database validation state.")
        return

    print("\n" + "=" * 55)
    print("TEST COMPLETED")
    print("=" * 55)


if __name__ == "__main__":
    asyncio.run(main())

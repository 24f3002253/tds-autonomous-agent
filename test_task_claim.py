
import tempfile
from pathlib import Path

import database


def main():

    with tempfile.TemporaryDirectory() as temp_dir:

        database.DATABASE_NAME = str(
            Path(temp_dir) / "test_tasks.db"
        )

        print("=" * 50)
        print("TASK EXECUTION CLAIM TEST")
        print("=" * 50)

        database.initialize_database()

        task = {
            "task_id": "claim-test-001",
            "title": "Test task",
            "original_message": "Test instructions",
            "requires_reply": False
        }

        chat_id = 12345
        message_id = 100

        # Test 1: Save task.
        saved = database.save_task(
            task, chat_id, message_id
        )

        assert saved is True
        print("PASSED: Task saved.")

        # Test 2: Move task to understood.
        database.update_task_status(
            task["task_id"],
            chat_id,
            message_id,
            "understood"
        )

        print("PASSED: Task marked understood.")

        # Test 3: First claim should succeed.
        first_claim = database.claim_task_execution(
            task["task_id"],
            chat_id,
            message_id
        )

        assert first_claim is not None
        print("PASSED: First execution claim accepted.")

        # Test 4: Second claim must fail.
        second_claim = database.claim_task_execution(
            task["task_id"],
            chat_id,
            message_id
        )

        assert second_claim is None
        print("PASSED: Duplicate execution blocked.")

        # Test 5: Verify final database status.
        tasks = database.get_all_tasks()

        matching_task = next(
            item for item in tasks
            if item["task_id"] == task["task_id"]
        )

        assert matching_task["status"] == "planning"

        print("PASSED: Task status is planning.")

        print("\nALL TASK CLAIM TESTS PASSED.")


if __name__ == "__main__":
    main()

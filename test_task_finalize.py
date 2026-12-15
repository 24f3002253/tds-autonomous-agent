
import tempfile
from pathlib import Path
from datetime import datetime, timezone, timedelta

import database


def main():

    with tempfile.TemporaryDirectory() as temp_dir:

        database.DATABASE_NAME = str(
            Path(temp_dir) / "test_tasks.db"
        )

        database.initialize_database()

        task = {
            "task_id": "finalize-test-001",
            "title": "Finalization test",
            "original_message": "Test execution"
        }

        chat_id = 12345
        message_id = 100

        database.save_task(task, chat_id, message_id)

        database.update_task_status(
            task["task_id"],
            chat_id,
            message_id,
            "understood"
        )

        token = database.claim_task_execution(
            task["task_id"],
            chat_id,
            message_id
        )

        assert token is not None

        print("PASSED: Task claimed.")

        result = database.finalize_task_execution(
            task["task_id"],
            chat_id,
            message_id,
            token,
            "executed",
            "Answer: 55",
            "validated",
            "Independent validation passed.",
            True
        )

        assert result is True

        print("PASSED: Valid worker finalized task.")

        tasks = database.get_all_tasks()

        saved = next(
            item for item in tasks
            if item["task_id"] == task["task_id"]
        )

        assert saved["status"] == "executed"
        assert saved["answer"] == "Answer: 55"
        assert saved["validation_status"] == "validated"
        assert saved["submission_ready"] == 1
        assert saved["claim_token"] is None
        assert saved["execution_lease_until"] is None

        print("PASSED: All final task fields saved.")
        print("PASSED: Claim ownership cleared.")

        # A completed task cannot be finalized again.
        duplicate = database.finalize_task_execution(
            task["task_id"],
            chat_id,
            message_id,
            token,
            "executed",
            "Wrong answer",
            "validated",
            "Stale update",
            True
        )

        assert duplicate is False

        print("PASSED: Duplicate finalization blocked.")

        print("\nALL TASK FINALIZATION TESTS PASSED.")


if __name__ == "__main__":
    main()

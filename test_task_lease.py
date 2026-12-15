
from datetime import datetime, timezone, timedelta
import tempfile
from pathlib import Path

import database


def main():

    with tempfile.TemporaryDirectory() as temp_dir:

        database.DATABASE_NAME = str(
            Path(temp_dir) / "test_lease.db"
        )

        print("=" * 50)
        print("TASK LEASE EXPIRATION TEST")
        print("=" * 50)

        database.initialize_database()

        task = {
            "task_id": "lease-test-001",
            "title": "Lease test",
            "original_message": "Test lease expiration",
        }

        chat_id = 12345
        message_id = 200

        database.save_task(task, chat_id, message_id)

        # First claim.
        first = database.claim_task_execution(
            task["task_id"], chat_id, message_id
        )

        assert first is not None
        print("PASSED: Initial claim accepted.")

        # Immediate duplicate claim.
        second = database.claim_task_execution(
            task["task_id"], chat_id, message_id
        )

        assert second is None
        print("PASSED: Active lease blocks duplicate.")

        # Simulate an expired lease.
        expired_time = (
            datetime.now(timezone.utc) - timedelta(minutes=1)
        ).isoformat()

        with database.get_connection() as connection:
            connection.execute("""
                UPDATE tasks
                SET execution_lease_until = ?
                WHERE task_id = ?
                  AND chat_id = ?
                  AND message_id = ?
            """, (
                expired_time,
                task["task_id"],
                chat_id,
                message_id
            ))

        # Reclaim expired task.
        third = database.claim_task_execution(
            task["task_id"], chat_id, message_id
        )

        assert third is not None
        assert third != first
        print("PASSED: Expired lease reclaimed.")

        # Verify new lease is in the future.
        with database.get_connection() as connection:
            row = connection.execute("""
                SELECT execution_lease_until
                FROM tasks
                WHERE task_id = ?
            """, (task["task_id"],)).fetchone()

        lease_time = datetime.fromisoformat(
            row["execution_lease_until"]
        )

        assert lease_time > datetime.now(timezone.utc)

        print("PASSED: New lease is active.")

        print("\nALL TASK LEASE TESTS PASSED.")


if __name__ == "__main__":
    main()

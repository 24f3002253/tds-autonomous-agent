
import tempfile
from pathlib import Path
from datetime import datetime, timezone, timedelta

import database


def main():

    with tempfile.TemporaryDirectory() as temp_dir:

        database.DATABASE_NAME = str(
            Path(temp_dir) / "test_renewal.db"
        )

        database.initialize_database()

        task = {
            "task_id": "renewal-test-001",
            "title": "Renewal test",
            "original_message": "Test lease renewal"
        }

        chat_id = 12345
        message_id = 300

        database.save_task(task, chat_id, message_id)

        claim_token = database.claim_task_execution(
            task["task_id"], chat_id, message_id
        )

        assert claim_token is not None

        with database.get_connection() as connection:
            connection.execute("""
                UPDATE tasks
                SET execution_lease_until = ?
                WHERE task_id = ?
            """, (
                (
                    datetime.now(timezone.utc)
                    + timedelta(minutes=5)
                ).isoformat(),
                task["task_id"]
            ))

        renewed = database.renew_task_execution_lease(
            task["task_id"], chat_id, message_id, claim_token
        )

        assert renewed is True
        print("PASSED: Active lease renewed.")

        with database.get_connection() as connection:
            row = connection.execute("""
                SELECT execution_lease_until
                FROM tasks
                WHERE task_id = ?
            """, (task["task_id"],)).fetchone()

        lease_time = datetime.fromisoformat(
            row["execution_lease_until"]
        )

        remaining = (
            lease_time - datetime.now(timezone.utc)
        ).total_seconds() / 60

        assert remaining > 29
        print("PASSED: New lease extends approximately 30 minutes.")

        # Expire the lease.
        with database.get_connection() as connection:
            connection.execute("""
                UPDATE tasks
                SET execution_lease_until = ?
                WHERE task_id = ?
            """, (
                (
                    datetime.now(timezone.utc)
                    - timedelta(minutes=1)
                ).isoformat(),
                task["task_id"]
            ))

        expired_renewal = database.renew_task_execution_lease(
            task["task_id"], chat_id, message_id, claim_token
        )

        assert expired_renewal is False
        print("PASSED: Expired lease cannot be renewed.")

        print("\nALL LEASE RENEWAL TESTS PASSED.")



        # Test stale worker cannot renew after another worker reclaims.

        database.claim_task_execution(task["task_id"], chat_id, message_id)

        # Expire the current lease manually.
        with database.get_connection() as connection:
            connection.execute("""
                UPDATE tasks
                SET execution_lease_until = ?
                WHERE task_id = ?
            """, (
                (datetime.now(timezone.utc) - timedelta(minutes=1)).isoformat(),
                task["task_id"]
            ))

        new_token = database.claim_task_execution(
            task["task_id"], chat_id, message_id
        )

        assert new_token is not None
        assert new_token != claim_token

        old_worker_renewal = database.renew_task_execution_lease(
            task["task_id"], chat_id, message_id, claim_token
        )

        assert old_worker_renewal is False

        print("PASSED: Old worker cannot renew reclaimed task.")




if __name__ == "__main__":
    main()

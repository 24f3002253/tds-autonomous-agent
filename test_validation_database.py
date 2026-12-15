
from database import (
    initialize_database,
    save_task,
    update_task_validation,
    get_all_tasks
)

initialize_database()

task = {
    "task_id": "validation-test-001",
    "title": "Validation database test",
    "original_message": "Test task",
    "category": "actionable_task",
    "task_type": "git"
}

chat_id = 999001
message_id = 888001

save_task(task, chat_id, message_id)

success = update_task_validation(
    "validation-test-001",
    chat_id,
    message_id,
    "validated",
    evidence="Synthetic validation test passed.",
    submission_ready=True
)

assert success

tasks = get_all_tasks()

saved = next(
    item for item in tasks
    if item["task_id"] == "validation-test-001"
)

assert saved["validation_status"] == "validated"
assert saved["submission_ready"] == 1
assert saved["validation_evidence"] == (
    "Synthetic validation test passed."
)

print("PASSED: Validation status saved.")
print("PASSED: Validation evidence saved.")
print("PASSED: Submission readiness saved.")
print("\nALL VALIDATION DATABASE TESTS PASSED.")

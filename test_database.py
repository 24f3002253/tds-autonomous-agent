
from database import (
    initialize_database,
    save_task,
    get_all_tasks,
    get_task_count,
    update_task_status
)


initialize_database()


sample_task = {

    "task_id": "awake-test-123",
    "category": "actionable_task",


    "title": "Agent, are you awake?",

    "original_message": "Create a Git repository and calculate a hash.",

    "submission_command": "/answer awake-test-123 HASH",

    "answer_format": "HASH",

    "deadline": "14 Dec, 05:00 am IST",

    "requires_reply": True
}


# First insertion
saved = save_task(
    sample_task,
    chat_id=123456,
    message_id=1001
)

print("First insertion:", saved)


# Duplicate insertion
saved_again = save_task(
    sample_task,
    chat_id=123456,
    message_id=1001
)

print("Duplicate insertion:", saved_again)


# Update task status
update_task_status(
    "awake-test-123",
    123456,
    1001,
    "processing"
)


# Display stored tasks
print("\nStored tasks:")

for task in get_all_tasks():

    print(task)


print("\nTotal tasks:", get_task_count())

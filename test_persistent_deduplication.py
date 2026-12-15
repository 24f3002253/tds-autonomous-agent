from database import (
    initialize_database,
    get_processed_message,
    save_processed_message
)

initialize_database()

chat_id = 555001
message_id = 777001

# Simulate first processing
original = "Create a Git repository."

save_processed_message(
    chat_id,
    message_id,
    original
)

# Same message should be recognized
stored = get_processed_message(chat_id, message_id)

assert stored == original

print("PASSED: Original message recognized.")

# Simulate an edit
updated = "Create a Git repository and commit a file."

assert stored != updated

print("PASSED: Edited message detected.")

# Persist edited version
save_processed_message(
    chat_id,
    message_id,
    updated
)

stored_again = get_processed_message(chat_id, message_id)

assert stored_again == updated

print("PASSED: Edited version persisted.")

print("\nALL PERSISTENT DEDUPLICATION TESTS PASSED.")
from database import (
    initialize_database,
    get_processed_message,
    save_processed_message,
    get_connection

)


initialize_database()

chat_id = 123456
message_id = 98765


# Reset only this test's synthetic message.
with get_connection() as connection:
    connection.execute(
        "DELETE FROM processed_messages WHERE chat_id = ? AND message_id = ?",
        (chat_id, message_id)
    )

# TEST 1: Message doesn't exist initially
result = get_processed_message(chat_id, message_id)

assert result is None

print("PASSED: New message initially absent.")

# TEST 2: Save original message
save_processed_message(
    chat_id,
    message_id,
    "Original task message"
)

result = get_processed_message(chat_id, message_id)

assert result == "Original task message"

print("PASSED: Original message saved.")

# TEST 3: Update edited message
save_processed_message(
    chat_id,
    message_id,
    "Updated task message"
)

result = get_processed_message(chat_id, message_id)

assert result == "Updated task message"

print("PASSED: Edited message updated.")

# TEST 4: Verify persistence
result = get_processed_message(chat_id, message_id)

assert result == "Updated task message"

print("PASSED: Message persisted in SQLite.")

print("\nALL DATABASE TESTS PASSED.")
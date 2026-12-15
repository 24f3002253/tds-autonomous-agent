seen_messages = {}

def should_process(chat_id, message_id, message):

    key = (chat_id, message_id)

    previous = seen_messages.get(key)

    if previous == message:
        return False

    seen_messages[key] = message
    return True


chat_id = 123
message_id = 456

assert should_process(chat_id, message_id, "Task A") is True
print("PASSED: New message")

assert should_process(chat_id, message_id, "Task A") is False
print("PASSED: Duplicate message")

assert should_process(chat_id, message_id, "Updated Task A") is True
print("PASSED: Edited message")

assert should_process(chat_id, message_id, "Updated Task A") is False
print("PASSED: Repeated edited message")

print("\nALL TESTS PASSED")
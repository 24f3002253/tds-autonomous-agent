
from database import (
    initialize_database,
    get_last_scanned_message_id,
    update_last_scanned_message_id
)
import uuid

def main():

    print("=" * 55)
    print("RECOVERY DATABASE TEST")
    print("=" * 55)

    initialize_database()

    test_chat_id = -int(uuid.uuid4().int % 1_000_000_000)
    first_message_id = 100
    second_message_id = 150

    print("\nTEST 1: Initial cursor")

    cursor = get_last_scanned_message_id(test_chat_id)

    assert cursor == 0

    print("PASSED:", cursor)

    print("\nTEST 2: Save cursor")

    update_last_scanned_message_id(
        test_chat_id,
        first_message_id
    )

    cursor = get_last_scanned_message_id(test_chat_id)

    assert cursor == first_message_id

    print("PASSED:", cursor)

    print("\nTEST 3: Advance cursor")

    update_last_scanned_message_id(
        test_chat_id,
        second_message_id
    )

    cursor = get_last_scanned_message_id(test_chat_id)

    assert cursor == second_message_id

    print("PASSED:", cursor)

    print("\nTEST 4: Prevent cursor regression")

    update_last_scanned_message_id(
        test_chat_id,
        120
    )

    cursor = get_last_scanned_message_id(test_chat_id)

    assert cursor == second_message_id

    print("PASSED:", cursor)

    print("\nALL RECOVERY DATABASE TESTS PASSED")


if __name__ == "__main__":
    main()

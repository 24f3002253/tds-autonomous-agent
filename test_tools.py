
from task_tools import (
    write_file,
    read_file,
    git_init,
    git_configure_identity,
    git_add,
    git_commit,
    git_blob_hash,
    git_committed_blob_hash,
    git_status
)
import uuid
TASK_ID = "tool-test-git-" + uuid.uuid4().hex[:8]
FILENAME = "awake.txt"

CONTENT = "The robots demand a vacation. 255F21F57FE3"


def main():

    print("=" * 55)
    print("CONTROLLED TOOL TEST")
    print("=" * 55)

    # 1. Write file
    print("\n1. Writing file...")

    result = write_file(
        TASK_ID,
        FILENAME,
        CONTENT
    )

    print(result)

    # 2. Read and verify exact content
    print("\n2. Reading file...")

    actual_content = read_file(
        TASK_ID,
        FILENAME
    )

    print("Content:", actual_content)
    print("Exact match:", actual_content == CONTENT)

    assert actual_content == CONTENT

    # 3. Initialize Git
    print("\n3. Initializing Git...")

    print(git_init(TASK_ID))

    # 4. Configure local identity
    print("\n4. Configuring Git identity...")

    print(git_configure_identity(TASK_ID))

    # 5. Stage file
    print("\n5. Staging file...")

    print(git_add(TASK_ID, FILENAME))

    # 6. Commit
    print("\n6. Committing file...")

    print(git_commit(TASK_ID))

    # 7. Calculate blob hash
    print("\n7. Calculating blob hash...")

    blob_hash = git_blob_hash(
        TASK_ID,
        FILENAME
    )

    print("Blob hash:", blob_hash)

    # 8. Verify committed blob hash
    print("\n8. Verifying committed blob hash...")

    committed_hash = git_committed_blob_hash(
        TASK_ID,
        FILENAME
    )

    print("Committed hash:", committed_hash)

    assert blob_hash == committed_hash
    assert len(blob_hash) == 40

    # 9. Check repository status
    print("\n9. Checking Git status...")

    status = git_status(TASK_ID)

    print("Git status:", status or "Clean")

    assert status == ""

    print("\n" + "=" * 55)
    print("ALL TOOL TESTS PASSED")
    print("=" * 55)


if __name__ == "__main__":
    main()


import asyncio
from unittest.mock import AsyncMock, patch

from task_controller import execute_routed_task


CHAT_ID = 12345
MESSAGE_ID = 100


async def run_test(name, task, expected_status, expected_route):

    print("\n" + "=" * 55)
    print(name)
    print("=" * 55)

    with (
        patch(
            "task_controller.execute_git_task",
            new_callable=AsyncMock
        ) as git_mock,
        patch(
            "task_controller.execute_task",
            new_callable=AsyncMock
        ) as python_mock,
        patch(
            "task_controller.update_task_status"
        ) as status_mock
    ):

        git_mock.return_value = {
            "success": True,
            "status": "validated"
        }

        python_mock.return_value = {
            "success": True,
            "status": "executed"
        }

        result = await execute_routed_task(
            task, CHAT_ID, MESSAGE_ID
        )

        git_called = git_mock.called
        python_called = python_mock.called

        if expected_route == "git":
            route_ok = git_called and not python_called

        elif expected_route == "python":
            route_ok = python_called and not git_called

        else:
            route_ok = not git_called and not python_called

        status_ok = result["status"] == expected_status

        if route_ok and status_ok:
            print("PASSED")
            return True

        print("FAILED")
        print("Result:", result)
        print("Git called:", git_called)
        print("Python called:", python_called)

        return False


async def main():

    results = []

    results.append(await run_test(
        "TEST 1: Git task",
        {
            "task_id": "git-test-001",
            "category": "actionable_task",
            "task_type": "git",
            "title": "Git challenge"
        },
        "validated",
        "git"
    ))

    results.append(await run_test(
        "TEST 2: Python task",
        {
            "task_id": "python-test-001",
            "category": "actionable_task",
            "task_type": "python",
            "title": "Python challenge"
        },
        "executed",
        "python"
    ))

    results.append(await run_test(
        "TEST 3: Unknown task type",
        {
            "task_id": "unknown-test-001",
            "category": "actionable_task",
            "task_type": "unknown",
            "title": "Unsupported challenge"
        },
        "review_required",
        None
    ))

    results.append(await run_test(
        "TEST 4: Participation Guess",
        {
            "task_id": "participation-3",
            "category": "manual_task",
            "task_type": None,
            "title": "Participation Guess 3"
        },
        "manual_task",
        None
    ))

    results.append(await run_test(
        "TEST 5: Missing classification",
        {
            "task_id": "missing-type-001",
            "task_type": None,
            "title": "Unclassified task"
        },
        "review_required",
        None
    ))

    print("\n" + "=" * 55)
    print("ROUTER TEST SUMMARY")
    print("=" * 55)

    print("Total:", len(results))
    print("Passed:", sum(results))
    print("Failed:", len(results) - sum(results))

    if all(results):
        print("\nALL ROUTER TESTS PASSED")
    else:
        print("\nSOME ROUTER TESTS FAILED")


if __name__ == "__main__":
    asyncio.run(main())

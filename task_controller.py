
import re


from llm_client import generate_python_script
from task_tools import write_file
from docker_runner import run_python_task
from workspace_manager import create_task_workspace
from database import (
    update_task_status,
    update_task_validation,
    claim_task_execution,
    finalize_task_execution,
    get_deadline_state
)

from git_answer_validator import validate_git_task


from llm_client import generate_operation_plan

from task_tools import (
    write_file,
    read_file,
    git_init,
    git_configure_identity,
    git_add,
    git_commit,
    git_blob_hash,
    git_committed_blob_hash,
    git_status,
    git_last_commit_message
)
from answer_validator import validate_python_output



# Exact allowlist of supported operations.
APPROVED_TOOLS = {
    "write_file": {
        "function": write_file,
        "required": {"filename", "content"}
    },
    "read_file": {
        "function": read_file,
        "required": {"filename"}
    },
    "git_init": {
        "function": git_init,
        "required": set()
    },
    "git_configure_identity": {
        "function": git_configure_identity,
        "required": set()
    },
    "git_add": {
        "function": git_add,
        "required": {"filename"}
    },
    "git_commit": {
        "function": git_commit,
        "required": {"message"}
    },
    "git_blob_hash": {
        "function": git_blob_hash,
        "required": {"filename"}
    },
    "git_committed_blob_hash": {
        "function": git_committed_blob_hash,
        "required": {"filename"}
    },
    "git_status": {
        "function": git_status,
        "required": set()
    }
}








def build_submission_command(task, answer):

    command = task.get("submission_command")

    if not command or answer is None or str(answer).strip() == "":
        raise ValueError(
            "Missing submission command or answer."
        )

    placeholder = re.compile(
        r"(?i)(?:\bANSWER\b|\bHASH\b|"
        r"<answer>|<hash>|\{answer\}|\{hash\})\s*$"
    )

    if not placeholder.search(command.strip()):
        raise ValueError(
            "Submission command has no recognized answer placeholder."
        )

    return placeholder.sub(
        lambda match: str(answer),
        command.strip()
    )









def validate_operation(operation):

    if not isinstance(operation, dict):
        raise ValueError("Invalid operation.")

    tool_name = operation.get("tool")
    arguments = operation.get("arguments", {})

    if tool_name not in APPROVED_TOOLS:
        raise ValueError(f"Tool not approved: {tool_name}")

    if not isinstance(arguments, dict):
        raise ValueError("Operation arguments must be an object.")

    specification = APPROVED_TOOLS[tool_name]
    required = specification["required"]

    if set(arguments.keys()) != required:
        raise ValueError(
            f"Invalid arguments for {tool_name}. "
            f"Expected exactly: {required}"
        )

    if not all(isinstance(value, str) for value in arguments.values()):
        raise ValueError("All operation arguments must be strings.")

    return tool_name, arguments





async def execute_git_task(task, chat_id, message_id, claim_token=None):

    task_id = task.get("task_id")

    # SAFETY 1: Manual task protection
    if is_manual_task(task):
        return {
            "success": False,
            "status": "manual_task"
        }

    # SAFETY 2: Require task ID
    if not task_id:
        return {
            "success": False,
            "status": "review_required"
        }

    # SAFETY 3: Claim execution
    if claim_token is None:

        claim_token = claim_task_execution(
            task_id,
            chat_id,
            message_id
        )

    if claim_token is None:
        print("[CONTROLLER] Git task already claimed or unavailable.")

        return {
            "success": False,
            "status": "claim_rejected"
        }

    try:

        create_task_workspace(task_id)

        print("[CONTROLLER] Generating Git operation plan...")

        plan = await generate_operation_plan(task)
        operations = plan.get("operations", [])

        if not operations:
            raise ValueError("No supported operations generated.")

        if len(operations) > 20:
            raise ValueError("Operation limit exceeded.")

        # STEP 1: Validate entire plan before executing anything.
        validated_operations = []

        for operation in operations:
            tool_name, arguments = validate_operation(operation)
            validated_operations.append((tool_name, arguments))

        # STEP 2: Execute validated operations.
        results = []

        for index, (tool_name, arguments) in enumerate(
            validated_operations, start=1
        ):

            print(f"[CONTROLLER] Operation {index}: {tool_name}")

            function = APPROVED_TOOLS[tool_name]["function"]

            result = function(task_id, **arguments)

            results.append({
                "tool": tool_name,
                "arguments": arguments,
                "result": result
            })

        # STEP 3: Independently inspect repository.
        message = task.get("original_message") or ""

        filename_match = re.search(
            r"(?:Create a file named|Write)\s+"
            r"([A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+)*)",
            message,
            re.IGNORECASE
        )
        if filename_match:

            filename = filename_match.group(1)

            actual_content = read_file(task_id, filename)
            working_hash = git_blob_hash(task_id, filename)
            committed_hash = git_committed_blob_hash(task_id, filename)
            working_status = git_status(task_id)
            actual_commit_message = git_last_commit_message(task_id)

        else:

            actual_content = None
            working_hash = None
            committed_hash = None
            working_status = None
            actual_commit_message = None

        # STEP 4: Independently validate task requirements.
        validation = validate_git_task(
            task=task,
            actual_content=actual_content,
            working_hash=working_hash,
            committed_hash=committed_hash,
            working_status=working_status,
            operations=results,
            actual_commit_message=actual_commit_message
        )

        validation_status = validation["validation_status"]
        evidence = validation["evidence"]
        answer = validation["answer"]
        submission_ready = validation["submission_ready"]

        print(f"[VALIDATION] Status: {validation_status}")
        print(f"[VALIDATION] Evidence: {evidence}")

        # STEP 5: Atomically finalize.
        finalized = finalize_task_execution(
            task_id,
            chat_id,
            message_id,
            claim_token,
            "executed",
            answer,
            validation_status,
            evidence,
            submission_ready
        )

        if not finalized:

            print("[CONTROLLER] Git claim lost before finalization.")

            return {
                "success": False,
                "status": "claim_lost"
            }

        return {
            "success": True,
            "status": "executed",
            "validation_status": validation_status,
            "answer": answer,
            "submission_ready": submission_ready,
            "operations": results,
            "validation_notes": plan.get("validation_notes"),
            "validation_evidence": evidence
        }

    except Exception as error:

        print(f"[CONTROLLER] Git execution failed: {error}")

        finalized = finalize_task_execution(
            task_id,
            chat_id,
            message_id,
            claim_token,
            "execution_failed",
            str(error),
            "failed",
            f"Git task execution failed: {error}",
            False
        )

        if not finalized:

            return {
                "success": False,
                "status": "claim_lost",
                "error": str(error)
            }

        return {
            "success": False,
            "status": "execution_failed",
            "error": str(error)
        }





def is_manual_task(task):

    text = " ".join([
        str(task.get("title") or ""),
        str(task.get("task_id") or ""),
        str(task.get("original_message") or "")
    ]).lower()

    patterns = [
        r"\bparticipation\s+guess(?:\s*#?\s*\d+)?\b",
        r"\bparticipation-\d+\b"
    ]

    return any(
        re.search(pattern, text)
        for pattern in patterns
    )



async def execute_task(task, chat_id, message_id, claim_token=None):

    task_id = task.get("task_id")

    # SAFETY 1: Manual task protection
    if is_manual_task(task):
        print("[SAFETY] Participation Guess excluded.")
        return {
            "success": False,
            "status": "manual_task"
        }

    # SAFETY 2: Require a real task ID
    if not task_id:
        return {
            "success": False,
            "status": "review_required",
            "error": "Missing task ID."
        }

    # SAFETY 3: Claim task if the router has not already claimed it.
    if claim_token is None:

        claim_token = claim_task_execution(
            task_id,
            chat_id,
            message_id
        )

    if claim_token is None:
        print("[CONTROLLER] Task already claimed or unavailable.")

        return {
            "success": False,
            "status": "claim_rejected"
        }

    try:

        print("\n[CONTROLLER] Creating task workspace...")

        create_task_workspace(task_id)

        # STEP 1: Generate Python solution
        print("[CONTROLLER] Asking Gemini for Python solution...")

        script = await generate_python_script(task)

        # STEP 2: Save script
        print("[CONTROLLER] Saving generated script...")

        write_file(
            task_id,
            "solution.py",
            script
        )

        # STEP 3: Execute inside Docker
        print("[CONTROLLER] Executing in restricted Docker...")

        result = run_python_task(
            task_id,
            "solution.py"
        )

        if not result.get("success"):

            error = result.get(
                "error",
                result.get("stderr", "Execution failed.")
            )

            finalized = finalize_task_execution(
                task_id,
                chat_id,
                message_id,
                claim_token,
                "execution_failed",
                error,
                "failed",
                f"Python execution failed: {error}",
                False
            )

            if not finalized:
                return {
                    "success": False,
                    "status": "claim_lost"
                }

            return {
                "success": False,
                "status": "execution_failed",
                "result": result
            }

        # STEP 4: Validate actual execution output
        answer = result.get("stdout", "").strip()

        print("[CONTROLLER] Independently validating output...")

        validation = validate_python_output(task, answer)

        validation_status = validation["validation_status"]
        evidence = validation["evidence"]
        submission_ready = validation["submission_ready"]

        print("[VALIDATION] Status:", validation_status)
        print("[VALIDATION] Evidence:", evidence)

        # STEP 5: Atomically finalize task
        finalized = finalize_task_execution(
            task_id,
            chat_id,
            message_id,
            claim_token,
            "executed",
            answer,
            validation_status,
            evidence,
            submission_ready
        )

        if not finalized:
            print("[CONTROLLER] Claim lost before finalization.")

            return {
                "success": False,
                "status": "claim_lost"
            }

        print("\n[CONTROLLER] Execution completed.")
        print("[CONTROLLER] Output:")
        print(answer)

        return {
            "success": True,
            "status": "executed",
            "answer": answer,
            "result": result,
            "validation_status": validation_status,
            "validation_evidence": evidence,
            "submission_ready": submission_ready
        }

    except Exception as error:

        print("[CONTROLLER ERROR]", error)

        finalized = finalize_task_execution(
            task_id,
            chat_id,
            message_id,
            claim_token,
            "execution_failed",
            str(error),
            "failed",
            f"Task execution failed: {error}",
            False
        )

        if not finalized:
            return {
                "success": False,
                "status": "claim_lost",
                "error": str(error)
            }

        return {
            "success": False,
            "status": "execution_failed",
            "error": str(error)
        }



async def execute_routed_task(task, chat_id, message_id):

    task_id = task.get("task_id")

    # SAFETY 1: Never execute manually handled tasks.
    if is_manual_task(task):
        print("[ROUTER] Manual task. Skipping execution.")

        return {
            "success": False,
            "status": "manual_task"
        }

    # SAFETY 2: Require a valid task ID.
    if not task_id:
        return {
            "success": False,
            "status": "review_required",
            "reason": "Missing task ID."
        }

    # SAFETY 3: Only actionable tasks can be executed.
    if task.get("category") != "actionable_task":

        update_task_status(
            task_id, chat_id, message_id, "review_required"
        )

        return {
            "success": False,
            "status": "review_required",
            "reason": "Task is not classified as actionable."
        }

    task_type = task.get("task_type")

    print("\n[ROUTER] Task ID:", task_id)
    print("[ROUTER] Task type:", task_type)

    # ROUTE 1: Git task
    if task_type == "git":

        print("[ROUTER] Sending task to Git controller.")

        return await execute_git_task(
            task, chat_id, message_id
        )

    # ROUTE 2: Python task
    elif task_type == "python":

        print("[ROUTER] Sending task to Python controller.")

        return await execute_task(
            task, chat_id, message_id
        )

    # ROUTE 3: Unsupported or unknown task
    else:

        print("[ROUTER] Unsupported task type.")
        print("[ROUTER] Human review required.")

        update_task_status(
            task_id, chat_id, message_id, "review_required"
        )

        return {
            "success": False,
            "status": "review_required",
            "reason": f"Unsupported task type: {task_type}"
        }


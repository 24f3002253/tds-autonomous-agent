# TDS Autonomous Telegram Agent

**An Azure-hosted autonomous Telegram agent for IITM Tools in Data Science (TDS) Project 2**

The TDS Autonomous Telegram Agent is a Python-based automation system designed to monitor designated Telegram chats, identify actionable assignment tasks, process supported tasks, execute operations in an isolated environment where applicable, validate generated results, and submit eligible answers automatically.

The system runs continuously on an Ubuntu-based Microsoft Azure Virtual Machine (VM), independently of the user's personal computer.

It combines Telegram automation, deterministic task detection, AI-assisted classification, task execution, result validation, persistent state management, and automated submission workflows.

---

# Table of Contents

1. [Project Overview](#1-project-overview)
2. [Why This Project Exists](#2-why-this-project-exists)
3. [Project Objectives](#3-project-objectives)
4. [High-Level Architecture](#4-high-level-architecture)
5. [Technology Stack](#5-technology-stack)
6. [How the Agent Works](#6-how-the-agent-works)
7. [Task Detection and Classification](#7-task-detection-and-classification)
8. [Task Execution Engine](#8-task-execution-engine)
9. [Validation System](#9-validation-system)
10. [Automated Submission](#10-automated-submission)
11. [Database and Persistence](#11-database-and-persistence)
12. [Telegram Integration](#12-telegram-integration)
13. [AI Integration](#13-ai-integration)
14. [Project Structure](#14-project-structure)
15. [Environment Configuration](#15-environment-configuration)
16. [Local Installation](#16-local-installation)
17. [Azure VM Deployment](#17-azure-vm-deployment)
18. [Running the Agent](#18-running-the-agent)
19. [Managing the systemd Service](#19-managing-the-systemd-service)
20. [Monitoring and Logs](#20-monitoring-and-logs)
21. [Testing](#21-testing)
22. [Git and GitHub](#22-git-and-github)
23. [Security Considerations](#23-security-considerations)
24. [Failure Recovery and Reliability](#24-failure-recovery-and-reliability)
25. [Troubleshooting](#25-troubleshooting)
26. [Current Capabilities and Limitations](#26-current-capabilities-and-limitations)
27. [Future Improvements](#27-future-improvements)

---

# 1. Project Overview

The TDS Autonomous Telegram Agent is an always-on automation system built to monitor Telegram-based assignment activity for IITM TDS Project 2.

In a traditional workflow, a student must:

1. Keep Telegram open.
2. Monitor messages from the assignment bot and group.
3. Identify newly announced tasks.
4. Understand the instructions.
5. Write and execute the required code or commands.
6. Check whether the result is correct.
7. Submit the answer before the deadline.

This agent automates supported parts of that workflow.

Instead of depending on a continuously running laptop, the application runs on an Azure VM. The VM maintains the Python process, Telegram connection, task database, and execution environment.

When a supported task arrives, the agent attempts to process it through its automated workflow.

**The central design principle is that execution and correctness are separate responsibilities.** A task should not become eligible for submission merely because a script finished running. Its result must also pass the applicable validation checks.

# 2. Why This Project Exists

Telegram-based assignments can introduce operational challenges:

- Tasks may arrive at unpredictable times.
- Some tasks have short deadlines.
- Messages can arrive while the student is unavailable.
- Manually monitoring multiple Telegram conversations is inconvenient.
- Repeating file creation, command execution, and submission workflows consumes time.
- Temporary API or network failures can interrupt automated processing.

The project addresses these challenges through a persistent, server-hosted automation system.

The objective is to move from a manually operated Telegram workflow to an automated pipeline that can monitor, process, and submit supported tasks without requiring the user's laptop to remain switched on.

# 3. Project Objectives

The project is designed around the following objectives:

| Objective | Description |
|---|---|
| Continuous monitoring | Monitor configured Telegram chats from an Azure VM. |
| Message recovery | Recover messages after interruptions using persistent message tracking. |
| Task identification | Distinguish actionable tasks from status messages and irrelevant content. |
| Deterministic processing | Handle known task formats without unnecessary AI classification. |
| AI-assisted understanding | Use Gemini for supported messages requiring classification or interpretation. |
| Automated execution | Execute supported Git and Python workflows. |
| Independent validation | Check execution results before making them submission-ready. |
| Persistent state | Store tasks and processing information in SQLite. |
| Automatic submission | Submit validated, eligible answers when enabled. |
| Duplicate protection | Prevent repeated submission attempts for the same task. |
| Remote operation | Run independently of the user's local computer. |

# 4. High-Level Architecture

The system follows a modular architecture.

```text
                 TELEGRAM
                     |
          +----------+----------+
          |                     |
       TDS Bot                TDS Group
          |                     |
          +----------+----------+
                     |
                     v
           TELEGRAM CLIENT
                Telethon
                     |
                     v
          MESSAGE PROCESSING
                     |
                     v
          MESSAGE FILTERING
                     |
          +----------+----------+
          |                     |
    Known status          New message
     messages                  |
       ignored                 v
                    TASK DETECTION
                             |
                 +-----------+-----------+
                 |                       |
            Deterministic          AI-assisted
              detection           classification
                 |                       |
                 +-----------+-----------+
                             |
                             v
                       TASK ROUTER
                             |
                 +-----------+-----------+
                 |                       |
              Git Tasks              Python Tasks
                 |                       |
                 +-----------+-----------+
                             |
                             v
                       EXECUTION
                             |
                             v
                       VALIDATION
                             |
                 +-----------+-----------+
                 |                       |
              Failed                 Validated
                 |                       |
            Review Required               v
                                  SUBMISSION CHECKS
                                           |
                                           v
                                   DEADLINE CHECK
                                           |
                                           v
                                  DUPLICATE CHECK
                                           |
                                           v
                                  TELEGRAM SUBMISSION
                                           |
                                           v
                                  DATABASE UPDATE
```

The architecture separates the responsibilities of monitoring, classification, execution, validation, and submission.

This separation makes the system easier to debug, test, and extend.

# 5. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Main application language. |
| Telethon | Telegram client and message interaction. |
| SQLite | Persistent task and processing database. |
| Google Gemini | AI-assisted task classification and interpretation. |
| Git | Repository and Git task operations. |
| Docker | Isolated execution for supported Python workflows. |
| systemd | Linux service management and background execution. |
| Ubuntu | Azure VM operating system. |
| Microsoft Azure | Cloud hosting infrastructure. |
| GitHub | Source-code version control and remote backup. |
| python-dotenv | Loading configuration from environment variables. |

# 6. How the Agent Works

The complete processing lifecycle consists of several stages.

## Stage 1: Telegram monitoring

The Telegram client establishes a connection using Telethon.

It monitors the configured TDS bot and group.

When a new message arrives, the application receives the message and passes it to the message-processing pipeline.

## Stage 2: Message filtering

Not every Telegram message represents a task.

The system filters messages such as:

- Known bot status messages.
- Previously processed messages.
- Clarifications that are not actionable tasks.
- Known assignment progress notifications.
- Participation Guess messages that require manual handling.

This prevents the agent from wasting resources classifying every message.

## Stage 3: Task identification

Messages that survive filtering are evaluated using deterministic detection rules and, where needed, AI-assisted classification.

The result is a structured task representation.

## Stage 4: Task persistence

Before attempting execution, the agent saves an actionable task in SQLite.

This is important because a task should not exist only in temporary application memory.

The database provides a record that can be revisited after a process restart.

## Stage 5: Execution

The task router selects the appropriate execution workflow.

Supported Git tasks are processed through the Git controller.

Supported Python tasks are processed through the Python execution controller.

Unsupported or ambiguous tasks should not be treated as automatically executable.

## Stage 6: Validation

The output is checked using the applicable validator.

Only a result that passes validation and satisfies submission-readiness conditions should proceed to automatic submission.

## Stage 7: Submission

If automatic submission is enabled, the agent checks the deadline and submission state before interacting with Telegram.

The database records the submission outcome.

---

# 7. Task Detection and Classification

Task detection is responsible for deciding whether an incoming message represents an actionable assignment.

The project uses two approaches.

## 7.1 Deterministic detection

Some task formats are predictable.

For these tasks, regular expressions and explicit rules can identify the task without calling an AI model.

For example, a Git challenge may instruct the agent to:

- Create a temporary Git repository.
- Write a file with exact content.
- Calculate a Git blob hash.
- Return the hash using a Telegram command.

A deterministic detector can recognize the supported format and route it directly to the Git workflow.

Benefits:

- Faster processing.
- Reduced API dependency.
- Predictable output.
- No unnecessary classification cost.
- Less exposure to temporary AI service failures.

## 7.2 AI-assisted classification

Not every message follows a known deterministic format.

For other messages, Gemini can assist with understanding the task.

The classifier identifies relevant information, such as:

- Whether the message is actionable.
- The task category.
- The task type.
- Required execution details.
- Expected output.
- Relevant instructions.

The classifier's result is passed to the task router.

AI classification does not itself prove that a task can be safely executed or that its answer is correct.

## 7.3 Manual task protection

Certain assignment activities should not be automated.

Participation Guess tasks are deliberately protected and require manual handling.

The system should also avoid automatically executing unsupported or ambiguous tasks.

---

# 8. Task Execution Engine

The execution engine converts an identified task into actual operations.

The task router determines which controller should handle the task.

## 8.1 Git task execution

Git tasks may involve:

- Creating a repository.
- Creating files.
- Writing exact file contents.
- Committing changes.
- Calculating Git object hashes.
- Comparing generated results against expected results.

### Example: Git blob hash

A Git blob hash is calculated from the file's contents using Git's object hashing format.

The general structure is:

```text
blob <content-length>\0<file-content>
```

The hash is calculated using SHA-1 for the traditional Git object format.

A command such as:

```bash
git hash-object filename.txt
```

returns the Git blob hash.

An important detail is that the exact file content matters.

For example, these two files are different:

```text
Hello World
```

and:

```text
Hello World\n
```

The second contains a trailing newline, which changes the hash.

The project's file-writing tools are designed to preserve exact content where the task requires it.

## 8.2 Python task execution

Python tasks are routed through the Python controller.

The workflow may involve:

1. Understanding the requested operation.
2. Preparing an execution plan.
3. Running supported code.
4. Capturing the result.
5. Checking the output.
6. Updating the task's validation state.

Docker is used for supported isolated Python execution workflows.

Isolation reduces the risk of arbitrary task code affecting the host environment, although it does not eliminate all security risks.

## 8.3 Unsupported tasks

The execution engine should not assume that every task can be handled.

If a task cannot be routed to a supported execution workflow, it should be marked for review rather than being submitted with an unverified answer.

---

# 9. Validation System

Validation is one of the most important components of the architecture.

A successful execution does not necessarily mean a correct answer.

For example:

- A Python program may execute successfully but calculate the wrong result.
- A Git command may succeed but create a file with incorrect content.
- A generated answer may not follow the required submission format.

The validation system checks the result independently of the fact that execution completed.

## 9.1 Validation states

The project uses validation states such as:

| State | Meaning |
|---|---|
| `not_checked` | Validation has not been performed. |
| `validated` | The applicable validation checks passed. |
| `failed` | Validation failed. |
| `review_required` | The result requires human review. |

## 9.2 Submission readiness

A task must satisfy the database's submission-readiness conditions before submission.

The important distinction is:

```text
Execution completed
        !=
Result validated
        !=
Submission authorized
```

These are separate states.

## 9.3 Independent checks

Depending on the task type, validation can include:

- Exact output comparison.
- Expected-line checks.
- File-content checks.
- Git blob hash comparison.
- Mathematical or algorithmic checks for supported operations.

The current validators are task-specific. They should not be interpreted as universal proof of correctness for arbitrary Python or Git tasks.

---

# 10. Automated Submission

Automatic submission is responsible for sending validated answers to the appropriate Telegram conversation.

The submission process should not be triggered simply because a task was detected.

Before submission, the system checks:

1. The task has an identifier.
2. The task has a validated answer.
3. The task is marked submission-ready.
4. The deadline is still valid.
5. The task has not already been submitted.
6. The database allows the submission attempt.

## 10.1 Submission lifecycle

```text
Task detected
     |
     v
Task saved
     |
     v
Task executed
     |
     v
Result validated
     |
     v
Submission ready
     |
     v
Deadline verified
     |
     v
Duplicate protection
     |
     v
Telegram send
     |
     v
Submission state updated
```

## 10.2 Duplicate-submission protection

The database uses a submission-claim mechanism.

The submission process attempts to acquire permission to submit before sending the answer.

This prevents multiple workers from independently submitting the same task.

## 10.3 Submission states

The application tracks submission outcomes, including states representing:

- Not submitted.
- Submission in progress.
- Successfully sent.
- Uncertain outcome.

An uncertain outcome is particularly important.

For example, the Telegram message might have been sent successfully, but the application may lose its connection before receiving confirmation.

Blindly retrying such an operation can create duplicate submissions.

The system therefore needs to distinguish between a confirmed failure and an uncertain result.

## 10.4 Configuration

Automatic submission is controlled through:

```env
ENABLE_AUTOMATIC_SUBMISSION=true
```

When enabled, eligible validated tasks can proceed through the submission workflow.

When disabled, the system can execute and validate tasks without automatically sending the final answer.

---

# 11. Database and Persistence

SQLite is used to preserve task and processing state.

A persistent database is necessary because the agent is intended to operate continuously and may restart after interruptions.

The database is responsible for tracking information such as:

- Detected tasks.
- Task identifiers.
- Telegram chat and message identifiers.
- Task status.
- Execution results.
- Validation status.
- Submission readiness.
- Submission state.
- Processed message identifiers.
- Last scanned Telegram message identifier.

## 11.1 Why persistence matters

Consider this situation:

1. A task arrives.
2. The agent detects it.
3. The application saves it.
4. The Azure process restarts.
5. The agent starts again.

Without persistence, the task might be lost.

With SQLite, the application can inspect previously stored tasks and determine whether they need further processing.

## 11.2 Message recovery

The Telegram client maintains a persistent message cursor.

This helps the application recover messages after an interruption instead of relying exclusively on newly arriving events.

Recovery and deduplication are important because Telegram messages may be encountered again during a recovery scan.

## 11.3 Database safety

The database is an operational file and should not be committed to GitHub.

The repository's `.gitignore` excludes SQLite database files.

---

# 12. Telegram Integration

Telethon is used to interact with Telegram.

The agent authenticates using Telegram API credentials and a persisted Telegram session.

The application monitors the configured bot and group.

## 12.1 Important Telegram configuration

```env
TELEGRAM_API_ID=your_api_id
TELEGRAM_API_HASH=your_api_hash
TDS_BOT_USERNAME=your_bot_username
TDS_GROUP_NAME=your_group_name
```

The actual variable names must match those used by the application's configuration module.

## 12.2 Telegram session

Telethon creates a session file that preserves authentication information.

This avoids requiring a fresh interactive login every time the application starts.

The session file is sensitive.

Never publish it to GitHub or share it with anyone.

## 12.3 Reply-based submissions

Some assignment tasks require replying to a particular Telegram message.

The application stores the relevant chat and message identifiers so the submission can be associated with the original task.

---

# 13. AI Integration

Google Gemini is used for AI-assisted message classification and task interpretation.

The deterministic processing layer handles supported known formats without requiring an AI call.

This hybrid architecture provides a useful balance between predictable processing and flexible language understanding.

## 13.1 Why use a hybrid architecture?

A purely AI-based system can be affected by:

- API outages.
- Rate limits.
- Quota restrictions.
- Model availability.
- Non-deterministic responses.

A deterministic system is more reliable for known, structured task formats.

Therefore:

```text
Known supported task
        |
        v
Deterministic detector
        |
        v
Direct task routing

Unknown or less structured message
        |
        v
AI-assisted classification
        |
        v
Task routing or manual review
```

## 13.2 Gemini configuration

```env
GEMINI_API_KEY=your_api_key
GEMINI_MODEL=your_configured_model
```

The selected model must be available to the configured API account.

A temporary Gemini error should not automatically be interpreted as proof that a task is irrelevant.

The application should preserve enough information to retry or review tasks when classification fails.

---

# 14. Project Structure

The following is a conceptual map of the application's main modules. The exact repository contents may include additional support and test files.

| File or directory | Responsibility |
|---|---|
| `main.py` | Application entry point. |
| `config.py` | Reads environment configuration and automation flags. |
| `telegram_client.py` | Telegram connection, message monitoring, filtering, recovery and task intake. |
| `database.py` | SQLite initialization, task persistence, status updates and submission protection. |
| `llm_client.py` | Gemini integration and AI-assisted classification. |
| `task_controller.py` | Task routing and execution coordination. |
| `task_tools.py` | Supported file and Git operations. |
| `answer_validator.py` | Validation for supported Python task outputs. |
| `git_answer_validator.py` | Validation for supported Git task results. |
| `requirements.txt` | Python dependencies. |
| `.env` | Private runtime credentials and settings. |
| `.gitignore` | Excludes secrets and generated files from Git. |
| `README.md` | Project documentation. |
| `workspace/` | Runtime execution workspace, where applicable. |
| `venv/` | Python virtual environment. |

The test suite includes standalone scripts for the detector, task router, task controller, and Git controller.

---

# 15. Environment Configuration

The agent uses environment variables to separate credentials and runtime settings from application code.

Create a private `.env` file in the project directory.

Example:

```env
TELEGRAM_API_ID=your_telegram_api_id
TELEGRAM_API_HASH=your_telegram_api_hash

TDS_BOT_USERNAME=your_bot_username
TDS_GROUP_NAME=your_group_name

GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=your_gemini_model

ENABLE_AUTOMATIC_EXECUTION=true
ENABLE_AUTOMATIC_SUBMISSION=true
```

**Important:** This is an illustrative template. Use the exact variable names expected by the current `config.py`. Do not replace working production settings with placeholder values.

## 15.1 Automation flags

| Setting | Purpose |
|---|---|
| `ENABLE_AUTOMATIC_EXECUTION` | Controls automatic task execution. |
| `ENABLE_AUTOMATIC_SUBMISSION` | Controls automatic Telegram answer submission. |

For example:

```env
ENABLE_AUTOMATIC_EXECUTION=true
ENABLE_AUTOMATIC_SUBMISSION=false
```

This allows supported tasks to be executed without automatically submitting their results.

To enable both:

```env
ENABLE_AUTOMATIC_EXECUTION=true
ENABLE_AUTOMATIC_SUBMISSION=true
```

Changing `.env` does not necessarily update an already-running process. Restart the systemd service after changing runtime configuration.

---

# 16. Local Installation

The application is designed to run with Python and its required dependencies.

The following commands illustrate a standard Ubuntu installation.

## 16.1 Install system dependencies

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip git
```

Install Docker separately if the supported Python execution workflow requires it.

## 16.2 Clone the repository

```bash
git clone https://github.com/24f3002253/tds-autonomous-agent.git

cd tds-autonomous-agent
```

## 16.3 Create a virtual environment

```bash
python3 -m venv venv
```

Activate it:

```bash
source venv/bin/activate
```

## 16.4 Install Python dependencies

```bash
pip install --upgrade pip

pip install -r requirements.txt
```

## 16.5 Configure credentials

Create the `.env` file:

```bash
nano .env
```

Add the required credentials and configuration values.

Save and exit.

The `.env` file must remain private.

## 16.6 Start the application

```bash
python main.py
```

The application should initialize its database, establish the Telegram connection, and begin monitoring the configured chats.

---

# 17. Azure VM Deployment

The production application runs on an Ubuntu-based Microsoft Azure Virtual Machine.

The project directory on the VM is:

```text
/home/azureuser/tds-autonomous-agent
```

The Linux user is:

```text
azureuser
```

The application is managed using systemd.

## 17.1 Connect to Azure

From Windows PowerShell:

```powershell
ssh azureuser@YOUR_AZURE_VM_IP
```

If the VM requires an SSH private key:

```powershell
ssh -i "$HOME\Downloads\your-ssh-key.pem" azureuser@YOUR_AZURE_VM_IP
```

Use the actual private-key path configured on your computer.

## 17.2 Navigate to the application

```bash
cd ~/tds-autonomous-agent
```

## 17.3 Check the Python environment

```bash
./venv/bin/python --version
```

## 17.4 Check the systemd service

```bash
sudo systemctl status tds-agent
```

A healthy running service should show:

```text
Active: active (running)
```

The exact output will vary.

## 17.5 Check service configuration

The systemd unit is responsible for launching the application in the background.

Inspect it using:

```bash
sudo systemctl cat tds-agent
```

Verify that it uses the intended project directory, virtual environment and startup command.

## 17.6 Enable startup at boot

To configure the service to start automatically when the VM boots:

```bash
sudo systemctl enable tds-agent
```

This does not start a stopped Azure VM. The VM itself must be running.

## 17.7 Start or restart the service

```bash
sudo systemctl start tds-agent
```

Or:

```bash
sudo systemctl restart tds-agent
```

## 17.8 Check service activity

```bash
sudo systemctl is-active tds-agent
```

Expected result:

```text
active
```

---

# 18. Running the Agent

There are two main ways to run the application.

## 18.1 Direct execution

```bash
cd ~/tds-autonomous-agent

./venv/bin/python main.py
```

This is useful for development and debugging.

However, the terminal process is attached to the current session unless another process manager is used.

## 18.2 systemd execution

The production deployment uses:

```bash
sudo systemctl start tds-agent
```

The application continues running in the background.

The user can disconnect SSH without stopping the service.

This is what allows the agent to continue operating while the user's personal laptop is switched off.

**Important distinction:** The Azure VM must remain powered on. Closing PowerShell, disconnecting SSH, or shutting down the personal laptop does not stop a service running on the VM.

---

# 19. Managing the systemd Service

Common service-management commands:

### Check status

```bash
sudo systemctl status tds-agent
```

### Start

```bash
sudo systemctl start tds-agent
```

### Stop

```bash
sudo systemctl stop tds-agent
```

### Restart

```bash
sudo systemctl restart tds-agent
```

### Enable startup on VM boot

```bash
sudo systemctl enable tds-agent
```

### Disable startup on VM boot

```bash
sudo systemctl disable tds-agent
```

### Check whether the service is active

```bash
sudo systemctl is-active tds-agent
```

### Check whether it is enabled

```bash
sudo systemctl is-enabled tds-agent
```

Avoid stopping or restarting the service during an active task unless necessary.

---

# 20. Monitoring and Logs

The Linux journal provides information about the application's operation.

## 20.1 Follow live logs

```bash
sudo journalctl -u tds-agent -f
```

This displays new log messages as they arrive.

Press `Ctrl+C` to stop following logs. This does not stop the agent.

## 20.2 View recent logs

```bash
sudo journalctl -u tds-agent -n 100 --no-pager
```

## 20.3 View logs from the last ten minutes

```bash
sudo journalctl -u tds-agent --since "10 minutes ago" --no-pager
```

## 20.4 View logs since the current boot

```bash
sudo journalctl -u tds-agent -b --no-pager
```

## 20.5 Check recent errors

```bash
sudo journalctl -u tds-agent -p err -n 50 --no-pager
```

## 20.6 What to look for

Useful log events include:

- Application startup.
- Telegram connection.
- Monitoring initialization.
- Message recovery.
- Task detection.
- Classification results.
- Task persistence.
- Execution results.
- Validation outcomes.
- Submission attempts.
- Submission confirmations.
- API errors.
- Deadline failures.

Logs are essential for understanding what happened while the user was offline.

---

# 21. Testing

Testing is necessary to ensure that individual modules behave correctly.

The project includes standalone test scripts for important components.

Run tests from the project root.

```bash
cd ~/tds-autonomous-agent
```

## 21.1 Task detection

```bash
./venv/bin/python test_detector.py
```

This checks supported deterministic task detection and verifies that certain non-actionable messages are not treated as tasks.

## 21.2 Task routing

```bash
./venv/bin/python test_task_router.py
```

This checks routing for supported task categories and manual-task protection.

## 21.3 Task controller

```bash
./venv/bin/python test_task_controller.py
```

This exercises supported execution and validation workflows.

Docker must be available for tests that require Docker execution.

## 21.4 Git controller

```bash
./venv/bin/python test_git_controller.py
```

This checks supported Git operations and hash-related validation.

## 21.5 Test limitations

Passing standalone tests does not prove that the entire production application works end-to-end.

In particular, separate testing is still needed for:

- Real Telegram message delivery.
- Live task detection.
- Production API availability.
- Deadline handling.
- Telegram submission.
- Submission acknowledgment.
- Recovery after an actual VM or process interruption.

Tests should be run after relevant code changes and before deploying updates.

---

# 22. Git and GitHub

Git is used for source-code version control.

The project is published in a private GitHub repository.

**Repository:** https://github.com/24f3002253/tds-autonomous-agent

**Main branch:** `main`

## 22.1 Check repository status

```bash
git status
```

## 22.2 View commit history

```bash
git log --oneline
```

## 22.3 Check configured remote

```bash
git remote -v
```

## 22.4 Pull the latest changes

```bash
git pull origin main
```

## 22.5 Stage changes

```bash
git add .
```

## 22.6 Commit changes

```bash
git commit -m "Describe the changes"
```

## 22.7 Publish changes

```bash
git push origin main
```

## 22.8 Sensitive files

The following files and directories should not be committed:

- `.env`
- Telegram session files.
- SQLite databases.
- Python virtual environments.
- Python cache files.
- Runtime workspaces.
- Logs containing sensitive information.

Check ignored files with:

```bash
git check-ignore .env
git check-ignore tds_agent.session
```

A GitHub repository is a source-code backup, not a backup of the live Azure runtime database or Telegram session.

---

# 23. Security Considerations

The application handles sensitive credentials and interacts with an external messaging platform.

Security must therefore be considered at every stage.

## 23.1 Credential management

Never hardcode the following into Python source code:

- Telegram API ID and hash.
- Gemini API key.
- Telegram session information.
- Other authentication credentials.

Use a private `.env` file and appropriate file permissions.

For example:

```bash
chmod 600 .env
```

## 23.2 GitHub security

Before pushing changes:

```bash
git status
git diff --cached
```

Verify that no credentials, database files or session files are staged.

If a secret is accidentally committed, deleting it in a later commit is not sufficient. Rotate the exposed credential and address the repository history.

## 23.3 Execution isolation

Supported Python execution uses Docker-based isolation.

This is a security boundary, but Docker should not be treated as an absolute guarantee against malicious code.

Use restricted permissions, avoid unnecessary privileged containers, and keep the host and Docker installation updated.

## 23.4 Automatic submission

Automatic submission should be enabled only when the execution and validation workflow is understood and sufficiently tested.

The system should never submit an answer solely because an AI model produced it.

---

# 24. Failure Recovery and Reliability

The agent is designed to maintain useful state across interruptions.

However, cloud deployment does not eliminate all failure scenarios.

## 24.1 Process restart

systemd manages the application process.

Inspect the service unit to verify its configured restart policy.

## 24.2 VM restart

If the VM restarts, an enabled systemd service can start automatically after boot.

```bash
sudo systemctl is-enabled tds-agent
```

## 24.3 Telegram interruption

The application uses message recovery and persistent message tracking to help resume processing.

Recovery depends on Telegram availability, access to the relevant messages and the application's saved cursor.

## 24.4 AI API failure

Gemini can become temporarily unavailable due to quota restrictions, model availability or network problems.

A robust system should preserve actionable messages and support retries or manual review rather than silently discarding them.

## 24.5 Database persistence

SQLite preserves task and submission information across normal process restarts.

The database itself should be backed up securely as part of operational maintenance.

## 24.6 Submission uncertainty

A network failure during submission may leave the application uncertain whether Telegram accepted the message.

Such cases require reconciliation rather than blindly repeating the submission.

---

# 25. Troubleshooting

## Problem: The service is inactive

Check:

```bash
sudo systemctl status tds-agent
```

Inspect logs:

```bash
sudo journalctl -u tds-agent -n 100 --no-pager
```

If the cause is understood and fixed:

```bash
sudo systemctl restart tds-agent
```

## Problem: Telegram connection fails

Check:

- Telegram API credentials.
- Session-file availability.
- Internet connectivity.
- Telegram authentication status.
- Application logs.

Do not delete the session file as a first troubleshooting step.

## Problem: Gemini API error

Check:

- API key validity.
- Model availability.
- API quota.
- Network connectivity.
- Configured model name.

A model that is unavailable to an account cannot be fixed simply by restarting the application.

## Problem: Task is detected but not executed

Inspect:

- Task classification.
- Task category.
- Task type.
- Automation configuration.
- Deadline state.
- Execution logs.
- Database task status.

## Problem: Task executes but is not submitted

Inspect:

- Validation status.
- Submission readiness.
- Deadline state.
- Submission status.
- Automatic submission configuration.
- Telegram send errors.

A task that fails validation should not be force-submitted.

## Problem: GitHub push fails

Check:

```bash
git remote -v
git status
```

GitHub HTTPS authentication requires an appropriate Personal Access Token or another supported authentication method. A normal GitHub account password is not accepted for Git operations.

Never put the token in source code or commit it to the repository.

---

# 26. Current Capabilities and Limitations

The system is designed to handle supported task formats, not every possible assignment.

## Implemented capabilities

- Telegram monitoring using Telethon.
- Persistent task and message state.
- Known-message filtering.
- Deterministic detection of supported challenge formats.
- AI-assisted task classification.
- Task routing.
- Supported Git execution.
- Supported Python execution.
- Task-specific result validation.
- Deadline checks.
- Submission-readiness checks.
- Duplicate-submission protection.
- Optional automatic submission.
- Azure systemd deployment.
- GitHub source-code publication.

## Important limitations

1. Not all assignment formats are supported.
2. AI-generated interpretations may be incorrect.
3. Validators only establish correctness for the cases they are designed to check.
4. Docker execution does not eliminate every security risk.
5. Telegram, Gemini, network and Azure availability can affect operation.
6. A service being active does not prove that every task will be completed.
7. A successful Telegram send operation should not automatically be interpreted as proof that an assignment was graded or accepted.
8. Recovery and uncertain-submission handling need ongoing testing.

The project should be evaluated through real end-to-end tests, not just configuration flags or successful startup logs.

---

# 27. Future Improvements

Potential areas for further development include:

- Broader deterministic task detection.
- More comprehensive Python and Git validators.
- Better retry and backoff mechanisms for temporary API failures.
- Structured task execution audit logs.
- A web dashboard for monitoring tasks.
- Alerts for failed, expired or review-required tasks.
- More robust reconciliation of uncertain submissions.
- Automated database backups.
- Health checks and uptime monitoring.
- Resource monitoring for the Azure VM.
- End-to-end integration tests using a dedicated test environment.
- More comprehensive execution isolation.

---

# Conclusion

The TDS Autonomous Telegram Agent demonstrates how multiple software engineering concepts can be combined into a practical automation system.

It integrates:

- Event-driven messaging.
- API integration.
- AI-assisted classification.
- Deterministic task detection.
- Task orchestration.
- Git and Python execution.
- Validation.
- Database persistence.
- Cloud infrastructure.
- Linux process management.
- Automated submission workflows.

The application is hosted on Microsoft Azure and managed using systemd, allowing it to operate independently of the user's personal computer.

Its most important architectural feature is the separation of task detection, execution, validation and submission. This provides a foundation for safer automation than a simple AI chatbot that generates an answer and immediately sends it.

**Project repository:** https://github.com/24f3002253/tds-autonomous-agent

**Deployment platform:** Microsoft Azure

**Runtime:** Python on Ubuntu

**Service manager:** systemd

**Database:** SQLite

**Telegram integration:** Telethon

**AI integration:** Google Gemini

**Source control:** Git and GitHub

---

*Documentation describes the intended architecture and the currently implemented supported workflows. Always verify the actual runtime configuration, installed dependencies and test results before making production changes.*

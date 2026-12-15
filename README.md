# TDS Autonomous Telegram Agent

An Azure-hosted Telegram agent for monitoring the IITM TDS Project 2
bot and group, persisting tasks, executing supported work, validating
results and submitting eligible answers.

## Components

- Telethon: Telegram monitoring and message recovery.
- SQLite: persistent task, message and submission state.
- Deterministic filters: known status and supported challenge formats.
- Task controllers: supported Git and Python execution workflows.
- Validators: independent checks before a task becomes submission-ready.
- systemd: background service and restart management.

## Configuration

Configure credentials in a private `.env` file. Never commit it.

Important settings:
- TELEGRAM_API_ID
- TELEGRAM_API_HASH
- TDS_BOT_USERNAME
- TDS_GROUP_NAME
- GEMINI_API_KEY
- GEMINI_MODEL
- ENABLE_AUTOMATIC_EXECUTION
- ENABLE_AUTOMATIC_SUBMISSION

## Safety

- Participation Guess tasks remain manual.
- Expired and unverified deadlines block submission.
- Submission requires validated results and submission readiness.
- Database state prevents duplicate submission attempts.
- Unsupported tasks require review.
- Secrets, sessions, databases and workspaces are excluded from Git.

## Run

    ./venv/bin/python main.py

## Service

    sudo systemctl status tds-agent
    sudo systemctl restart tds-agent
    sudo journalctl -u tds-agent -f

## Tests

Run the standalone test scripts supplied in this repository.
Not every possible task is supported. Execution alone does not
establish correctness; the independent validator must accept the result.

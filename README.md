# Job Mail Automator

A lightweight, zero-dependency Python CLI + optional local web UI for sending tailored job application emails via **Gmail SMTP** with anti-spam pacing and atomic CSV tracking.

## Features
- **Safe by Default (`--dry-run`):** Previews every recipient, subject line, and resume attachment size before sending a single email.
- **Self-Test Mode (`--test-self`):** Sends the first pending email to your own inbox so you can verify formatting and PDF attachment.
- **Anti-Spam Prime-Number Pacing:** Waits 60–120s between emails using a non-repeating prime progression + jitter to protect Gmail sender reputation.
- **Atomic CSV Updates:** Writes `status=sent` and `sent_at` after every individual email so interrupted runs never double-send.
- **Zero External Dependencies:** Pure Python 3 standard library (`smtplib`, `email`, `csv`, `ssl`).

## Quickstart
1. **Create a Gmail App Password:** Enable 2-Step Verification on your Google account and generate a 16-char App Password at `https://myaccount.google.com/apppasswords`.
2. **Prepare your queue & resumes:**
   - Copy `examples/hiring_emails_queue.example.csv` to `hiring_emails_queue.csv`.
   - Put your resume PDF(s) in `resumes/` (or pass `--resume-dir`).
3. **Preview, test, and send:**
   ```bash
   # Preview pending emails (sends nothing)
   python send_applications.py --csv examples/hiring_emails_queue.example.csv

   # Set your credentials (PowerShell)
   $env:SENDER_NAME="Your Name"
   $env:SENDER_EMAIL="your.email@gmail.com"
   $env:GMAIL_APP_PASSWORD="xxxx xxxx xxxx xxxx"

   # Send 1 test email to yourself
   python send_applications.py --test-self

   # Send up to 25 pending emails with 60-120s pacing
   python send_applications.py --send --limit 25
   ```

## License
MIT

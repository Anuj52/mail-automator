# Mail Automator

A lightweight, zero-dependency Python CLI for sending personalized bulk/targeted emails via **Gmail SMTP** with anti-spam prime-number pacing, dry-run preview, optional PDF attachments, and atomic CSV state tracking.

---

## Use Cases

Because everything is driven by a simple CSV file and plain Python, you can use **Mail Automator** for any personalized email workflow:

1. **Cold Outreach & Sales / Partnerships**
   - Send personalized pitches to founders, agencies, or B2B leads with optional pitch-deck PDFs attached per row, while pacing sends to protect your sender reputation.
2. **Job Applications (Tailored Resumes per Role)**
   - Match each row to a specific role-tailored resume PDF (e.g., `ML_Resume.pdf`, `Backend_Resume.pdf`) and track exactly when each application was sent.
3. **Academic & Research Collaboration**
   - Reach out to professors, labs, or grant reviewers with individualized research notes and attached CVs or preprints.
4. **Client, Vendor & Invoice Follow-Ups**
   - Send plain-text follow-ups (leave `resume_file` blank) to clients or vendors without risking duplicate sends.
5. **Event Invites & Community Updates**
   - Send personalized invites or speaker outreach to small batches with 60–120s human-like spacing.

---

## Key Features
- **Safe by Default (`--dry-run`):** Previews every recipient, subject line, and PDF attachment size before sending anything.
- **Self-Test Mode (`--test-self`):** Sends the first pending email to your own inbox so you can verify formatting and attachments.
- **Anti-Spam Prime-Number Pacing:** Waits 60–120s between emails using a non-repeating prime progression + jitter so Gmail never flags robotic bursts.
- **Atomic CSV Tracking:** Writes `status=sent` and `sent_at` after every single email — if your internet drops mid-batch, re-running skips already-sent rows automatically.
- **Zero External Dependencies:** Pure Python 3 standard library (`smtplib`, `email`, `csv`, `ssl`).

---

## How to Use (Step-by-Step)

### 1. Create a Gmail App Password (1 Minute)
1. Enable **2-Step Verification** on your Google account.
2. Generate a 16-character App Password at https://myaccount.google.com/apppasswords.

### 2. Prepare Your CSV Queue
Copy `examples/hiring_emails_queue.example.csv` to `hiring_emails_queue.csv` and fill in your rows:

| Column | Description |
| :--- | :--- |
| `num` | Sequential row number (`1`, `2`, `3`, ...) |
| `status` | `pending` (script updates to `sent` or `failed` automatically) |
| `company` | Company / Organization / Recipient group name |
| `role` | Role, topic, or campaign label |
| `to_emails` | One or more recipient emails separated by `;` |
| `subject` | Email subject line |
| `body` | Plain-text email body |
| `resume_file` | Optional PDF filename inside `--resume-dir` (leave empty for plain-text email) |
| `sent_at` | Auto-filled timestamp when sent |
| `error` | Auto-filled error message if a send fails |

### 3. Preview, Test & Send

```powershell
# 1. Preview pending emails (sends nothing)
python send_applications.py --csv examples/hiring_emails_queue.example.csv

# 2. Set your sender credentials (PowerShell)
$env:SENDER_NAME="Your Name"
$env:SENDER_EMAIL="your.email@gmail.com"
$env:GMAIL_APP_PASSWORD="xxxx xxxx xxxx xxxx"

# 3. Send 1 test email to yourself first
python send_applications.py --test-self

# 4. Send a batch (e.g. up to 25 emails, 60-120s apart)
python send_applications.py --send --limit 25

# Optional: Send only rows 10 to 20 with custom delay (45-90s)
python send_applications.py --send --start 10 --end 20 --delay-min 45 --delay-max 90
```

## License
MIT

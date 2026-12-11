"""
Job Mail Automator (Gmail SMTP + Atomic CSV Tracker)
Open-source Python CLI for sending tailored job application emails with
anti-spam prime-number pacing, dry-run preview, self-test mode, and atomic CSV state updates.

Zero external dependencies (Python 3 stdlib only).

Setup:
1. Enable 2-Step Verification on your Google account.
2. Create a 16-char Gmail App Password: https://myaccount.google.com/apppasswords
3. Set environment variables (or copy .env.example):
     $env:SENDER_NAME="Your Name"
     $env:SENDER_EMAIL="your.email@gmail.com"
     $env:GMAIL_APP_PASSWORD="xxxx xxxx xxxx xxxx"
"""

import argparse
import csv
import getpass
import os
import random
import smtplib
import ssl
import sys
import time
from datetime import datetime
from email.message import EmailMessage
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_CSV = Path(os.environ.get("QUEUE_CSV", BASE_DIR / "hiring_emails_queue.csv"))
RESUME_DIR = Path(os.environ.get("RESUME_DIR", BASE_DIR / "resumes"))
SENDER_EMAIL = os.environ.get("SENDER_EMAIL", "your.email@gmail.com").strip()
SENDER_NAME = os.environ.get("SENDER_NAME", "Your Name").strip()


def load_queue(csv_path: Path) -> tuple[list[str], list[dict]]:
    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        fieldnames = list(reader.fieldnames or [])
        rows = list(reader)
    return fieldnames, rows


def save_queue(csv_path: Path, fieldnames: list[str], rows: list[dict]) -> None:
    tmp_path = csv_path.with_suffix(".tmp")
    with tmp_path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    tmp_path.replace(csv_path)


def build_message(row: dict, resume_path: Path | None, override_to: str | None = None) -> EmailMessage:
    msg = EmailMessage()
    msg["From"] = f"{SENDER_NAME} <{SENDER_EMAIL}>"
    to_list = [e.strip() for e in row["to_emails"].split(";") if e.strip()]
    if override_to:
        msg["To"] = override_to
        msg["Subject"] = f"[TEST #{row['num']}] {row['subject']}"
    else:
        msg["To"] = ", ".join(to_list)
        msg["Subject"] = row["subject"]

    msg.set_content(row["body"])

    if resume_path is not None:
        pdf_bytes = resume_path.read_bytes()
        msg.add_attachment(
            pdf_bytes,
            maintype="application",
            subtype="pdf",
            filename=resume_path.name,
        )
    return msg


def connect_smtp(context: ssl.SSLContext, sender_email: str, app_password: str):
    """Connect and authenticate to Gmail SMTP (tries port 465 SSL, falls back to 587 STARTTLS)."""
    try:
        srv = smtplib.SMTP_SSL("smtp.gmail.com", 465, context=context, timeout=30)
        srv.login(sender_email, app_password)
        return srv
    except (smtplib.SMTPServerDisconnected, OSError, TimeoutError):
        srv = smtplib.SMTP("smtp.gmail.com", 587, timeout=30)
        srv.ehlo()
        srv.starttls(context=context)
        srv.ehlo()
        srv.login(sender_email, app_password)
        return srv


def main() -> int:
    parser = argparse.ArgumentParser(description="Automate tailored job application emails via Gmail SMTP.")
    parser.add_argument("--csv", type=Path, default=DEFAULT_CSV, help="Path to queue CSV file")
    parser.add_argument("--resume-dir", type=Path, default=RESUME_DIR, help="Folder containing resume PDFs")
    parser.add_argument("--send", action="store_true", help="Actually send emails (omit for safe --dry-run preview)")
    parser.add_argument("--test-self", action="store_true", help="Send the first pending email ONLY to yourself to preview")
    parser.add_argument("--start", type=int, default=1, help="Start entry # (inclusive)")
    parser.add_argument("--end", type=int, default=9999, help="End entry # (inclusive)")
    parser.add_argument("--limit", type=int, default=25, help="Max emails to send in one run (default: 25)")
    parser.add_argument("--delay-min", type=int, default=60, help="Min seconds between emails (default: 60)")
    parser.add_argument("--delay-max", type=int, default=120, help="Max seconds between emails (default: 120)")
    args = parser.parse_args()

    if not args.csv.exists():
        print(f"ERROR: Queue CSV not found at {args.csv}")
        return 1

    fieldnames, rows = load_queue(args.csv)
    pending = [
        r for r in rows
        if r.get("status", "").strip().lower() == "pending"
        and args.start <= int(r["num"]) <= args.end
    ]

    if not pending:
        print("No pending emails match your filter.")
        return 0

    batch = pending[: (1 if args.test_self else args.limit)]

    missing_files = []
    for r in batch:
        rf = r.get("resume_file", "").strip()
        if not rf:
            continue
        pdf_path = args.resume_dir / rf
        if not pdf_path.exists():
            missing_files.append((r["num"], str(pdf_path)))
    if missing_files:
        print("ERROR: Missing resume PDF files:")
        for num, path in missing_files:
            print(f"  #{num}: {path}")
        return 1

    if not args.send and not args.test_self:
        print(f"=== DRY RUN PREVIEW ({len(batch)} pending emails ready; {len(pending)} total pending) ===")
        for r in batch:
            rf = r.get("resume_file", "").strip()
            if rf:
                pdf_path = args.resume_dir / rf
                att_info = f"{pdf_path.name} ({pdf_path.stat().st_size:,} bytes) [OK]"
            else:
                att_info = "None (plain text) [OK]"
            print(
                f"  #{int(r['num']):02d} | {r['company']} ({r['role']}) -> {r['to_emails']}\n"
                f"       Subject : {r['subject']}\n"
                f"       Attach  : {att_info}"
            )
        print("\nNothing was sent. Run with --test-self to test 1 email to yourself, or --send to send the batch.")
        return 0

    if SENDER_EMAIL == "your.email@gmail.com":
        print("ERROR: Set SENDER_EMAIL environment variable to your Gmail address before sending.")
        return 1

    app_password = os.environ.get("GMAIL_APP_PASSWORD", "").replace(" ", "").strip()
    if not app_password:
        app_password = getpass.getpass(f"Enter 16-char Gmail App Password for {SENDER_EMAIL}: ").replace(" ", "").strip()
    if not app_password:
        print("ERROR: Gmail App Password is required.")
        return 1

    context = ssl.create_default_context()
    sent_count = 0
    failed_count = 0

    try:
        server = connect_smtp(context, SENDER_EMAIL, app_password)
    except smtplib.SMTPAuthenticationError as exc:
        print(
            f"ERROR: Gmail rejected the login ({exc}).\n"
            "Make sure GMAIL_APP_PASSWORD has your active 16-char App Password "
            "(create one at https://myaccount.google.com/apppasswords)."
        )
        return 1
    except Exception as exc:
        print(f"ERROR: Could not connect/login to Gmail SMTP (ports 465 & 587 failed): {exc}")
        return 1

    print(f"Authenticated as {SENDER_EMAIL}.\n")
    try:
        for idx, r in enumerate(batch, start=1):
            rf = r.get("resume_file", "").strip()
            pdf_path = (args.resume_dir / rf) if rf else None
            override = SENDER_EMAIL if args.test_self else None
            msg = build_message(r, pdf_path, override_to=override)
            target_display = override or r["to_emails"]

            try:
                try:
                    server.send_message(msg)
                except (smtplib.SMTPServerDisconnected, OSError):
                    server = connect_smtp(context, SENDER_EMAIL, app_password)
                    server.send_message(msg)
                now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                if args.test_self:
                    print(f"[TEST SENT] #{r['num']} ({r['company']}) -> {SENDER_EMAIL} (CSV status left as pending)")
                else:
                    r["status"] = "sent"
                    r["sent_at"] = now
                    r["error"] = ""
                    save_queue(args.csv, fieldnames, rows)
                    print(f"[SENT {idx}/{len(batch)}] #{r['num']} {r['company']} -> {target_display}")
                sent_count += 1
            except Exception as exc:
                failed_count += 1
                if not args.test_self:
                    r["status"] = "failed"
                    r["error"] = str(exc)
                    save_queue(args.csv, fieldnames, rows)
                print(f"[FAILED] #{r['num']} {r['company']} -> {target_display}: {exc}")

            if idx < len(batch) and not args.test_self:
                primes = [61, 67, 71, 73, 79, 83, 89, 97, 101, 103, 107, 109, 113]
                valid_primes = [p for p in primes if args.delay_min <= p <= args.delay_max]
                if valid_primes:
                    base_s = valid_primes[(idx - 1) % len(valid_primes)]
                    cycle = (idx - 1) // len(valid_primes)
                    jitter = random.choice([-3, -1, 2, 4]) if cycle > 0 else 0
                    sleep_s = max(args.delay_min, min(args.delay_max, base_s + jitter))
                else:
                    sleep_s = random.randint(args.delay_min, args.delay_max)
                print(f"   Waiting {sleep_s}s ({sleep_s / 60:.2f} min) before next email...")
                time.sleep(sleep_s)
    finally:
        try:
            server.quit()
        except Exception:
            pass

    print(f"\nDone! Sent: {sent_count} | Failed: {failed_count}")
    return 0 if failed_count == 0 else 2


if __name__ == "__main__":
    sys.exit(main())

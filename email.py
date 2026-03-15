import smtplib, csv, time, logging, os
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from datetime import datetime

# ── Logging setup ──
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.FileHandler("email_log.txt"), logging.StreamHandler()]
)
log = logging.getLogger(__name__)

# ── Config (fill your details) ──
CONFIG = {
    "sender"      : "your_email@gmail.com",
    "app_password": "xxxx xxxx xxxx xxxx",   # Gmail App Password
    "smtp_host"   : "smtp.gmail.com",
    "smtp_port"   : 587,
    "retries"     : 3,
    "retry_delay" : 5,
}

SUBJECT    = "Hello {name}, here's your report!"
BODY       = "Hi {name},\n\nPlease find the attached report.\n\nRegards,\nTeam"
ATTACHMENT = None          # Set file path e.g. "report.pdf" or None
CSV_FILE   = "recipients.csv"


def build_email(to, name):
    msg = MIMEMultipart()
    msg["From"], msg["To"], msg["Subject"] = CONFIG["sender"], to, SUBJECT.format(name=name)
    msg.attach(MIMEText(BODY.format(name=name), "plain"))
    if ATTACHMENT and os.path.exists(ATTACHMENT):
        with open(ATTACHMENT, "rb") as f:
            part = MIMEBase("application", "octet-stream")
            part.set_payload(f.read())
        encoders.encode_base64(part)
        part.add_header("Content-Disposition", f"attachment; filename={os.path.basename(ATTACHMENT)}")
        msg.attach(part)
    return msg


def send_email(msg, to):
    for attempt in range(1, CONFIG["retries"] + 1):
        try:
            with smtplib.SMTP(CONFIG["smtp_host"], CONFIG["smtp_port"]) as s:
                s.starttls()
                s.login(CONFIG["sender"], CONFIG["app_password"])
                s.sendmail(CONFIG["sender"], to, msg.as_string())
            log.info(f"✅ Sent to {to}")
            return "SUCCESS"
        except smtplib.SMTPAuthenticationError:
            log.error("❌ Auth failed! Check email/app password.")
            return "AUTH_ERROR"
        except Exception as e:
            log.warning(f"⚠️  Attempt {attempt}/{CONFIG['retries']} failed: {e}")
            if attempt < CONFIG["retries"]:
                time.sleep(CONFIG["retry_delay"])
    return "FAILED"


def main():
    if not os.path.exists(CSV_FILE):
        return log.error(f"'{CSV_FILE}' not found!")

    with open(CSV_FILE, newline="", encoding="utf-8") as f:
        recipients = list(csv.DictReader(f))

    log.info(f"📋 {len(recipients)} recipient(s) loaded")
    results, success = [], 0

    for i, row in enumerate(recipients, 1):
        name, email = row["name"].strip(), row["email"].strip()
        log.info(f"[{i}/{len(recipients)}] Sending to {name} <{email}>")
        status = send_email(build_email(email, name), email)
        results.append({"name": name, "email": email, "status": status,
                         "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")})
        if status == "SUCCESS": success += 1
        time.sleep(1)

    log.info(f"\n✅ Success: {success} | ❌ Failed: {len(recipients)-success}")

    # Save report
    report = f"report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    with open(report, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["name","email","status","time"])
        writer.writeheader(); writer.writerows(results)
    log.info(f"📄 Report saved: {report}")


if __name__ == "__main__":
    main()
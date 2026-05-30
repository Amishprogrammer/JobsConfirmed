from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import pandas as pd
import smtplib
from jc_scripts.core.logger import log

def load_template(path="email_template.html") -> str:
    """Load the email template from file."""
    with open(path, "r", encoding="utf-8") as f:
        return f.read()

def send_all_jobs_in_one_mail(
    sender_email: str,
    sender_password: str,
    recipients: list,
    excel_file: str,
    template_file: str = "email_template.html",
    smtp_server="smtp.gmail.com",
    smtp_port=587
):
    template = load_template(template_file)
    df = pd.read_excel(excel_file)
    job_rows = ""
    for _, row in df.iterrows():
        job_rows += f"""
        <tr>
          <td>{row['Job Title']}</td>
          <td>{row['Company']}</td>
          <td><a href="{row['Job Link']}">View Job</a></td>
          <td>{row['Location']}</td>
        </tr>
        """
    html_body = template.replace("{{job_rows}}", job_rows)
    msg = MIMEMultipart("alternative")
    msg["From"] = sender_email
    msg["Bcc"] = ", ".join(recipients)
    msg["Subject"] = f"Job Opportunities - {len(df)} new jobs available"
    msg.attach(MIMEText(html_body, "html"))
    server = None
    try:
        server = smtplib.SMTP(smtp_server, smtp_port)
        server.starttls()
        server.login(sender_email, sender_password)
        server.sendmail(sender_email, recipients, msg.as_string())
        log.info(f"✅ Sent one email to {len(recipients)} people with {len(df)} jobs")
    except Exception as e:
        log.warning(f"❌ Failed to send: {e}")
    finally:
        if server is not None:
            try:
                server.quit()
            except Exception:
                pass

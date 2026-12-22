"""SMTP Email Notification and Health Report Service for CNC Sentinel AI Platform."""

import os
import time
import html
import logging
import re
import smtplib
import socket
import ssl
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timezone
from typing import Dict, Any, Tuple, Optional

logger = logging.getLogger(__name__)

# In-memory email alert cooldown tracker: {machine_id: last_sent_timestamp}
_last_email_sent: Dict[str, float] = {}
_last_email_severity: Dict[str, str] = {}
_smtp_connection_test: Optional[Tuple[str, str]] = None


def is_email_enabled() -> bool:
    """Check if SMTP email integration is enabled via EMAIL_ENABLED or SMTP_ENABLED environment variable."""
    val = os.getenv("EMAIL_ENABLED", os.getenv("SMTP_ENABLED", "false")).strip().lower()
    return val in ("true", "1", "yes", "on")


def get_smtp_config() -> Tuple[str, int, str, str, str, str, bool, int]:
    """Retrieve SMTP server settings, credentials, and configuration safely from environment."""
    host = os.getenv("SMTP_HOST", "smtp.gmail.com").strip()
    try:
        port = int(os.getenv("SMTP_PORT", "587"))
    except ValueError:
        port = 0

    username = os.getenv("SMTP_USERNAME", "").strip()
    password = os.getenv("SMTP_PASSWORD", "").strip()
    from_email = os.getenv("SMTP_FROM_EMAIL", username).strip() or username
    recipient = os.getenv("ALERT_RECIPIENT_EMAIL", "").strip()

    use_tls_val = os.getenv("SMTP_USE_TLS", "true").strip().lower()
    use_tls = use_tls_val in ("true", "1", "yes", "on")

    try:
        cooldown = int(os.getenv("EMAIL_COOLDOWN_SEC", "300"))
    except ValueError:
        cooldown = 300

    return host, port, username, password, from_email, recipient, use_tls, cooldown


def is_smtp_configured() -> bool:
    """Check if required SMTP credentials are present in the environment."""
    host, port, username, password, from_email, _, _, _ = get_smtp_config()
    tls_setting = os.getenv("SMTP_USE_TLS", "true").strip().lower()
    return bool(
        host
        and 1 <= port <= 65535
        and username
        and password
        and _is_valid_email(from_email)
        and tls_setting in ("true", "1", "yes", "on", "false", "0", "no", "off")
    )


def _is_valid_email(address: str) -> bool:
    """Perform conservative syntax validation without adding a runtime dependency."""
    return bool(re.fullmatch(r"[^@\s]+@[^@\s.]+(?:\.[^@\s.]+)+", address))


def _smtp_error_message(error: Exception) -> str:
    if isinstance(error, smtplib.SMTPRecipientsRefused):
        return "SMTP server refused the recipient. Verify the recipient address and sender permissions."
    if isinstance(error, smtplib.SMTPAuthenticationError):
        return "SMTP authentication failed. Check SMTP_USERNAME and SMTP_PASSWORD (use a Gmail app password if required)."
    if isinstance(error, (socket.timeout, TimeoutError)):
        return "SMTP connection timed out. Check the host, port, and network access."
    if isinstance(error, smtplib.SMTPConnectError):
        return "Could not connect to the configured SMTP server."
    if isinstance(error, (smtplib.SMTPException, OSError)):
        return "SMTP connection or protocol failed. Check the server, port, and TLS settings."
    return "SMTP connection failed due to an unexpected error."


def _open_authenticated_smtp():
    host, port, username, password, _, _, use_tls, _ = get_smtp_config()
    server = None
    try:
        if port == 465:
            server = smtplib.SMTP_SSL(
                host,
                port,
                timeout=10.0,
                context=ssl.create_default_context(),
            )
        else:
            server = smtplib.SMTP(host, port, timeout=10.0)
            if use_tls:
                server.ehlo()
                server.starttls(context=ssl.create_default_context())
                server.ehlo()
        server.login(username, password)
        return server
    except (smtplib.SMTPException, OSError, TimeoutError):
        if server is not None:
            server.close()
        raise


def check_smtp_connection() -> Tuple[bool, str]:
    """Verify SMTP connectivity and authentication without sending an email."""
    global _smtp_connection_test
    if not is_smtp_configured():
        _smtp_connection_test = (
            "not_configured",
            "SMTP is not configured. Set a valid host, port, sender, username, and password.",
        )
        return False, _smtp_connection_test[1]

    server = None
    try:
        server = _open_authenticated_smtp()
        _smtp_connection_test = ("connected", "SMTP connection and authentication verified. No email was sent.")
        success = True
    except (smtplib.SMTPException, OSError, TimeoutError) as error:
        message = _smtp_error_message(error)
        logger.warning("SMTP connection test failed: %s", message)
        _smtp_connection_test = ("failed", message)
        success = False
    finally:
        if server is not None:
            server.close()
    return success, _smtp_connection_test[1]


def get_email_status() -> Dict[str, Any]:
    """Return safe public Email integration status without exposing credentials."""
    host, port, _, _, _, recipient, use_tls, cooldown = get_smtp_config()
    enabled = is_email_enabled()
    configured = is_smtp_configured()

    redacted_recipient = None
    if recipient and "@" in recipient:
        parts = recipient.split("@")
        name = parts[0]
        domain = parts[1]
        masked_name = name[0] + "***" + (name[-1] if len(name) > 1 else "")
        redacted_recipient = f"{masked_name}@{domain}"
    elif recipient:
        redacted_recipient = "***@***"

    connection_status = "not_tested"
    connection_message = "SMTP connection has not been tested."
    if _smtp_connection_test is not None and configured and _smtp_connection_test[0] != "not_configured":
        connection_status, connection_message = _smtp_connection_test

    if not configured:
        connection_status = "not_configured"
        connection_message = "SMTP is not configured."
        status_label = "Not Configured"
    elif not enabled:
        status_label = "Email Sending Disabled"
    elif connection_status == "connected":
        status_label = "SMTP Connection Verified"
    elif connection_status == "failed":
        status_label = "SMTP Connection Failed"
    else:
        status_label = "Configured (Not Tested)"

    return {
        "enabled": enabled,
        "configured": configured,
        "smtp_host": host,
        "smtp_port": port,
        "recipient_redacted": redacted_recipient,
        "use_tls": use_tls,
        "cooldown_sec": cooldown,
        "connection_status": connection_status,
        "connection_message": connection_message,
        "status_label": status_label,
    }


def send_email_message(
    subject: str,
    html_content: str,
    text_content: str,
    recipient_override: Optional[str] = None,
    force: bool = False,
) -> Tuple[bool, str]:
    """Send HTML/Text email via SMTP transport.

    Args:
        subject: Email subject line.
        html_content: Rich HTML body.
        text_content: Plain text fallback body.
        recipient_override: Optional explicit target email address.
        force: If True, bypasses EMAIL_ENABLED check (useful for user-triggered test emails/reports).

    Returns:
        Tuple[success: bool, status_message: str]
    """
    _, _, username, _, from_email, default_recipient, _, _ = get_smtp_config()
    target_recipient = (recipient_override or default_recipient).strip()

    if not is_smtp_configured():
        return False, "Email notifications unavailable — SMTP not configured."

    if not force and not is_email_enabled():
        return False, "Email notifications disabled in configuration."

    if not _is_valid_email(target_recipient):
        return False, "Valid alert recipient email address is required."

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = from_email or username
    msg["To"] = target_recipient

    part1 = MIMEText(text_content, "plain", "utf-8")
    part2 = MIMEText(html_content, "html", "utf-8")
    msg.attach(part1)
    msg.attach(part2)

    server = None
    try:
        server = _open_authenticated_smtp()
        refused = server.send_message(msg)
        if refused:
            return False, "SMTP server refused the recipient. Verify the recipient address and sender permissions."
        return True, f"SMTP server accepted the message for {target_recipient}. Inbox delivery is not confirmed."
    except (smtplib.SMTPException, OSError, TimeoutError) as error:
        message = _smtp_error_message(error)
        logger.warning("Email send failed: %s", message)
        return False, message
    finally:
        if server is not None:
            server.close()


def send_test_email_notification(recipient_email: str) -> Tuple[bool, str]:
    """Send a clearly identified test email without claiming to contain live telemetry."""
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    text_content = (
        "CNC SENTINEL AI — TEST EMAIL\n"
        "This is a user-requested test of SMTP email sending.\n"
        f"Generated: {timestamp}\n"
        "No machine telemetry or health assessment is included."
    )
    html_content = (
        "<!doctype html><html><body>"
        "<h1>CNC Sentinel AI — Test Email</h1>"
        "<p>This is a user-requested test of SMTP email sending.</p>"
        f"<p>Generated: {html.escape(timestamp)}</p>"
        "<p>No machine telemetry or health assessment is included.</p>"
        "</body></html>"
    )
    return send_email_message(
        subject="[CNC SENTINEL AI] Test Email",
        html_content=html_content,
        text_content=text_content,
        recipient_override=recipient_email,
        force=True,
    )


def send_machine_email_alert(
    machine_id: str,
    equipment_type: str,
    severity: str,
    scenario: str = "SIMULATION",
    temp: float = 0.0,
    vibration: float = 0.0,
    current: float = 0.0,
    rpm: int = 0,
    failure_probability: Optional[float] = None,
    health_index: Optional[float] = None,
    suspected_issue: str = "Threshold Exceedance",
    recommended_action: str = "Perform physical sensor check and spindle inspection.",
    timestamp_str: Optional[str] = None,
    recipient_override: Optional[str] = None,
    force: bool = False,
) -> Tuple[bool, str]:
    """Send structured HTML machine alert email with cooldown logic.

    Returns:
        Tuple[success: bool, status_message: str]
    """
    if not is_smtp_configured():
        return False, "Email notifications unavailable — SMTP not configured."
    if not force and not is_email_enabled():
        return False, "Email notifications disabled in configuration."

    now = time.time()
    _, _, _, _, _, _, _, cooldown_sec = get_smtp_config()

    severity_upper = severity.upper()
    last_sent = _last_email_sent.get(machine_id, 0.0)
    prev_sev = _last_email_severity.get(machine_id, "NORMAL")

    # Cooldown logic: allow if past cooldown window OR escalated from WARNING to CRITICAL
    is_escalation = (prev_sev == "WARNING" and severity_upper == "CRITICAL")
    is_recovery = (severity_upper == "RECOVERY" or (prev_sev in ["WARNING", "CRITICAL"] and severity_upper == "NORMAL"))

    if not force and (now - last_sent < cooldown_sec) and not is_escalation and not is_recovery:
        return False, f"Email suppressed for machine {machine_id} by cooldown ({int(cooldown_sec - (now - last_sent))}s remaining)."

    if not timestamp_str:
        timestamp_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    prob_str = f"{failure_probability * 100:.1f}%" if failure_probability is not None else "N/A"
    health_str = f"{health_index:.1f}%" if health_index is not None else "N/A"
    frontend_url = os.getenv("FRONTEND_BASE_URL", "http://localhost:3000")

    severity_color = "#ef4444" if severity_upper == "CRITICAL" else "#f59e0b" if severity_upper == "WARNING" else "#10b981"

    subject = f"[CNC SENTINEL AI ALERT] {severity_upper}: Equipment Anomaly on {machine_id}"

    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
      <meta charset="utf-8">
      <style>
        body {{ font-family: 'Segoe UI', Arial, sans-serif; background-color: #0f172a; color: #f8fafc; margin: 0; padding: 20px; }}
        .container {{ max-width: 600px; margin: 0 auto; background-color: #1e293b; border-radius: 12px; border: 1px solid #334155; overflow: hidden; }}
        .header {{ background: linear-gradient(135deg, #4f46e5 0%, #06b6d4 100%); padding: 24px; text-align: center; }}
        .header h1 {{ margin: 0; font-size: 24px; color: #ffffff; letter-spacing: 0.5px; }}
        .header p {{ margin: 4px 0 0 0; font-size: 13px; color: #e0e7ff; }}
        .banner {{ background-color: {severity_color}22; border-left: 4px solid {severity_color}; padding: 16px 20px; margin: 20px; border-radius: 6px; }}
        .banner-title {{ font-size: 16px; font-weight: 700; color: {severity_color}; margin-bottom: 4px; }}
        .banner-desc {{ font-size: 14px; color: #cbd5e1; }}
        .content {{ padding: 0 20px 20px 20px; }}
        .table {{ width: 100%; border-collapse: collapse; margin-top: 16px; font-size: 13px; }}
        .table th {{ background-color: #0f172a; color: #94a3b8; text-align: left; padding: 10px 12px; border-bottom: 1px solid #334155; }}
        .table td {{ padding: 10px 12px; border-bottom: 1px solid #334155; color: #f1f5f9; }}
        .action-box {{ background-color: #0f172a; border: 1px solid #334155; padding: 16px; border-radius: 8px; margin-top: 20px; }}
        .action-title {{ font-size: 13px; font-weight: 700; color: #38bdf8; text-transform: uppercase; margin-bottom: 6px; }}
        .btn {{ display: inline-block; background-color: #4f46e5; color: #ffffff; text-decoration: none; padding: 12px 24px; border-radius: 6px; font-weight: 600; font-size: 14px; margin-top: 20px; text-align: center; }}
        .footer {{ background-color: #0f172a; padding: 16px; text-align: center; font-size: 11px; color: #64748b; border-top: 1px solid #334155; }}
      </style>
    </head>
    <body>
      <div class="container">
        <div class="header">
          <h1>CNC SENTINEL AI</h1>
          <p>AI-Powered Predictive Maintenance & Machine Health Monitoring</p>
        </div>

        <div class="banner">
          <div class="banner-title">[{severity_upper}] {machine_id} ({equipment_type})</div>
          <div class="banner-desc">{suspected_issue}</div>
        </div>

        <div class="content">
          <table class="table">
            <tr><th>Metric Parameter</th><th>Observed Value</th><th>Status Bounds</th></tr>
            <tr><td>Equipment Temperature</td><td><b>{temp:.1f} °C</b></td><td>Normal &lt; 75.0 °C</td></tr>
            <tr><td>Vibration Velocity</td><td><b>{vibration:.2f} mm/s</b></td><td>Normal &lt; 4.50 mm/s</td></tr>
            <tr><td>Motor Current Draw</td><td><b>{current:.1f} A</b></td><td>Normal &lt; 25.0 A</td></tr>
            <tr><td>Spindle Speed</td><td><b>{rpm} RPM</b></td><td>Operational</td></tr>
            <tr><td>XGBoost Failure Probability</td><td><b>{prob_str}</b></td><td>Threshold: 33%</td></tr>
            <tr><td>Simulator Health Index</td><td><b>{health_str}</b></td><td>Ground Truth</td></tr>
            <tr><td>Event Timestamp</td><td><b>{timestamp_str}</b></td><td>UTC Standard</td></tr>
          </table>

          <div class="action-box">
            <div class="action-title">Recommended Preventive Protocol</div>
            <div style="font-size: 13px; color: #e2e8f0;">{recommended_action}</div>
          </div>

          <div style="text-align: center;">
            <a href="{frontend_url}" class="btn">Launch CNC Sentinel AI Platform Dashboard</a>
          </div>
        </div>

        <div class="footer">
          Notice: Telemetry data source is digital-twin machine simulation. CNC Sentinel AI Automated System.
        </div>
      </div>
    </body>
    </html>
    """

    text_content = (
        f"CNC SENTINEL AI — MACHINE ALERT\n"
        f"========================================\n"
        f"Severity    : {severity_upper}\n"
        f"Machine ID  : {machine_id} ({equipment_type})\n"
        f"Scenario    : {scenario}\n"
        f"Failure Prob: {prob_str}\n"
        f"Health Index: {health_str}\n"
        f"Temperature : {temp:.1f} °C\n"
        f"Vibration   : {vibration:.2f} mm/s\n"
        f"Current     : {current:.1f} A\n"
        f"RPM         : {rpm}\n"
        f"Issue       : {suspected_issue}\n"
        f"Action      : {recommended_action}\n"
        f"Timestamp   : {timestamp_str}\n"
        f"Dashboard   : {frontend_url}\n"
        f"Data Source : SIMULATION\n"
    )

    success, message = send_email_message(
        subject=subject,
        html_content=html_content,
        text_content=text_content,
        recipient_override=recipient_override,
        force=force,
    )

    if success:
        _last_email_sent[machine_id] = now
        _last_email_severity[machine_id] = severity_upper

    return success, message


def send_machine_health_report_email(
    machine_id: str,
    recipient_email: str,
    db: Any,
) -> Tuple[bool, str]:
    """Compile and deliver a comprehensive machine health report via SMTP email.

    Args:
        machine_id: Equipment identifier to generate health report for.
        recipient_email: Destination recipient email.
        db: Active PyMongo database connection.

    Returns:
        Tuple[success: bool, status_message: str]
    """
    if not is_smtp_configured():
        return False, "Email notifications unavailable — SMTP not configured."
    if not _is_valid_email(recipient_email):
        return False, "Valid recipient email address is required."

    # 1. Validate registered machine
    machine_doc = db["machines"].find_one({"machine_id": machine_id})
    if not machine_doc:
        return False, f"Machine '{machine_id}' is not registered in the system."

    machine_type = machine_doc.get("machine_type") or "Not available"

    # Include a bounded, recent history so reports remain useful without unbounded queries.
    telemetry_history = list(
        db["telemetry"].find({"machine_id": machine_id})
        .sort([("timestamp", -1), ("id", -1)])
        .limit(5)
    )
    latest_telemetry = telemetry_history[0] if telemetry_history else None

    # 3. Retrieve latest prediction
    latest_pred = db["prediction_records"].find_one(
        {"machine_id": machine_id},
        sort=[("created_at", -1), ("id", -1)],
    )

    maintenance_history = list(
        db["maintenance_events"].find({"machine_id": machine_id})
        .sort([("event_timestamp", -1), ("id", -1)])
        .limit(5)
    )
    latest_maint = maintenance_history[0] if maintenance_history else None

    now_utc = datetime.now(timezone.utc)
    report_timestamp_str = now_utc.strftime("%Y-%m-%d %H:%M:%S UTC")

    # Format telemetry fields
    def format_measurement(key: str, precision: int, unit: str = "") -> str:
        value = latest_telemetry.get(key) if latest_telemetry else None
        if not isinstance(value, (int, float)):
            return "Not available"
        return f"{value:.{precision}f}{unit}"

    temp_val = format_measurement("temp", 1, " °C")
    vib_val = format_measurement("vibration", 2, " mm/s")
    curr_val = format_measurement("current", 1, " A")
    rpm_val = format_measurement("rpm", 0, " RPM")
    wear_val = format_measurement("tool_wear", 1, " min")
    workload_val = format_measurement("workload", 1, "%")
    health_val = format_measurement("health_index", 1, "%")
    scenario_val = (
        str(latest_telemetry["scenario"]).upper()
        if latest_telemetry and latest_telemetry.get("scenario") is not None
        else "Not available"
    )
    telemetry_timestamp = latest_telemetry.get("timestamp") if latest_telemetry else None
    telemetry_time_str = (
        telemetry_timestamp.strftime("%Y-%m-%d %H:%M:%S UTC")
        if isinstance(telemetry_timestamp, datetime)
        else str(telemetry_timestamp or "Not available")
    )

    # Format prediction fields
    if latest_pred:
        prob_num = latest_pred.get("failure_probability")
        prob_str = f"{prob_num * 100:.2f}%" if isinstance(prob_num, (int, float)) else "Not available"
        threshold = latest_pred.get("classification_threshold")
        thresh_val = str(threshold if threshold is not None else "Not available")
        pred_class_val = str(latest_pred.get("predicted_class") if latest_pred.get("predicted_class") is not None else "Not available")
        pred_label_val = str(latest_pred.get("predicted_label") or "Not available")
        model_name_val = str(latest_pred.get("model_name") or "Not available")
    else:
        prob_str = "Not available"
        thresh_val = "Not available"
        pred_class_val = "Not available"
        pred_label_val = "Not available"
        model_name_val = "Not available"

    # Format maintenance fields
    if latest_maint:
        maint_status_val = str(latest_maint.get("status") or "Not available").upper()
        maint_type_val = str(latest_maint.get("event_type") or "Not available").title()
        maint_desc_val = str(latest_maint.get("description") or "Not available")
        m_time = latest_maint.get("event_timestamp")
        maint_time_str = m_time.strftime("%Y-%m-%d %H:%M:%S UTC") if isinstance(m_time, datetime) else str(m_time or "Not available")
    else:
        maint_status_val = "Not available"
        maint_type_val = "Not available"
        maint_desc_val = "No maintenance history is available."
        maint_time_str = "Not available"

    # Determine overall status badge
    if latest_pred and latest_pred.get("predicted_class") == 1:
        status_color = "#ef4444"
        overall_status_label = "HIGH RISK — ACTION REQUIRED"
    elif latest_pred and latest_pred.get("predicted_class") == 0:
        status_color = "#10b981"
        overall_status_label = "NORMAL OPERATION"
    else:
        status_color = "#94a3b8"
        overall_status_label = "Not available — no prediction record"

    frontend_url = os.getenv("FRONTEND_BASE_URL", "http://localhost:3000")
    subject = f"CNC Sentinel AI — Machine Health Report — {machine_id}"
    escaped = lambda value: html.escape(str(value))

    telemetry_history_rows = "".join(
        "<tr>"
        f"<td>{escaped(record.get('timestamp') or 'Not available')}</td>"
        f"<td>{escaped(record.get('temp') if record.get('temp') is not None else 'Not available')}</td>"
        f"<td>{escaped(record.get('vibration') if record.get('vibration') is not None else 'Not available')}</td>"
        f"<td>{escaped(record.get('current') if record.get('current') is not None else 'Not available')}</td>"
        f"<td>{escaped(record.get('rpm') if record.get('rpm') is not None else 'Not available')}</td>"
        "</tr>"
        for record in telemetry_history
    ) or '<tr><td colspan="5">Not available</td></tr>'
    maintenance_history_rows = "".join(
        "<tr>"
        f"<td>{escaped(record.get('event_timestamp') or 'Not available')}</td>"
        f"<td>{escaped(record.get('event_type') or 'Not available')}</td>"
        f"<td>{escaped(record.get('status') or 'Not available')}</td>"
        f"<td>{escaped(record.get('description') or 'Not available')}</td>"
        "</tr>"
        for record in maintenance_history
    ) or '<tr><td colspan="4">Not available</td></tr>'
    telemetry_history_text = "\n".join(
        f"   {record.get('timestamp') or 'Not available'} | "
        f"Temperature: {record.get('temp') if record.get('temp') is not None else 'Not available'} | "
        f"Vibration: {record.get('vibration') if record.get('vibration') is not None else 'Not available'} | "
        f"Current: {record.get('current') if record.get('current') is not None else 'Not available'} | "
        f"RPM: {record.get('rpm') if record.get('rpm') is not None else 'Not available'}"
        for record in telemetry_history
    ) or "   Not available"
    maintenance_history_text = "\n".join(
        f"   {record.get('event_timestamp') or 'Not available'} | "
        f"{record.get('event_type') or 'Not available'} | "
        f"{record.get('status') or 'Not available'} | "
        f"{record.get('description') or 'Not available'}"
        for record in maintenance_history
    ) or "   Not available"

    machine_id_html = escaped(machine_id)
    machine_type_html = escaped(machine_type)
    overall_status_html = escaped(overall_status_label)
    temp_html, vib_html, current_html = map(escaped, (temp_val, vib_val, curr_val))
    rpm_html, wear_html, workload_html = map(escaped, (rpm_val, wear_val, workload_val))
    health_html, scenario_html = map(escaped, (health_val, scenario_val))
    telemetry_time_html = escaped(telemetry_time_str)
    prob_html, threshold_html = map(escaped, (prob_str, thresh_val))
    pred_class_html, pred_label_html = map(escaped, (pred_class_val, pred_label_val))
    model_name_html = escaped(model_name_val)
    maint_status_html, maint_type_html = map(escaped, (maint_status_val, maint_type_val))
    maint_desc_html, maint_time_html = map(escaped, (maint_desc_val, maint_time_str))
    generated_html, frontend_url_html = map(escaped, (report_timestamp_str, frontend_url))

    html_content = f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <style>
    body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; background-color: #0b1120; color: #f1f5f9; margin: 0; padding: 24px; }}
    .container {{ max-width: 650px; margin: 0 auto; background-color: #1e293b; border-radius: 12px; border: 1px solid #334155; overflow: hidden; box-shadow: 0 10px 25px rgba(0,0,0,0.4); }}
    .header {{ background: linear-gradient(135deg, #1e1b4b 0%, #0f172a 50%, #0369a1 100%); padding: 28px 24px; text-align: center; border-bottom: 1px solid #334155; }}
    .header h1 {{ margin: 0; font-size: 24px; color: #38bdf8; letter-spacing: 0.5px; text-transform: uppercase; }}
    .header p {{ margin: 6px 0 0 0; font-size: 13px; color: #94a3b8; }}
    .status-banner {{ background-color: {status_color}1a; border-left: 4px solid {status_color}; padding: 14px 20px; margin: 20px 24px; border-radius: 6px; }}
    .status-title {{ font-size: 15px; font-weight: 700; color: {status_color}; }}
    .status-sub {{ font-size: 13px; color: #cbd5e1; margin-top: 3px; }}
    .section {{ padding: 0 24px 18px 24px; }}
    .section-title {{ font-size: 13px; font-weight: 700; color: #38bdf8; text-transform: uppercase; letter-spacing: 0.5px; margin: 16px 0 8px 0; border-bottom: 1px solid #334155; padding-bottom: 4px; }}
    .table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
    .table th {{ background-color: #0f172a; color: #94a3b8; text-align: left; padding: 8px 10px; border-bottom: 1px solid #334155; }}
    .table td {{ padding: 8px 10px; border-bottom: 1px solid #1e293b; color: #f1f5f9; }}
    .table tr:nth-child(even) {{ background-color: rgba(15, 23, 42, 0.5); }}
    .info-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 8px; font-size: 13px; margin-top: 8px; }}
    .info-card {{ background-color: #0f172a; padding: 10px 12px; border-radius: 6px; border: 1px solid #334155; }}
    .info-label {{ color: #94a3b8; font-size: 11px; text-transform: uppercase; }}
    .info-value {{ font-weight: 600; color: #f8fafc; margin-top: 2px; }}
    .footer {{ background-color: #0f172a; padding: 16px 24px; text-align: center; font-size: 11px; color: #64748b; border-top: 1px solid #334155; }}
    .btn {{ display: inline-block; background-color: #0284c7; color: #ffffff; text-decoration: none; padding: 10px 20px; border-radius: 6px; font-weight: 600; font-size: 13px; margin: 16px 0 4px 0; }}
  </style>
</head>
<body>
  <div class="container">
    <div class="header">
      <h1>CNC SENTINEL AI</h1>
      <p>AI-Powered Predictive Maintenance & Machine Health Monitoring</p>
    </div>

    <div class="status-banner">
      <div class="status-title">Equipment Health Status: {overall_status_html}</div>
      <div class="status-sub">Target Equipment: <b>{machine_id_html}</b> ({machine_type_html})</div>
    </div>

    <div class="section">
      <div class="section-title">1. Equipment Overview</div>
      <table class="table">
        <tr><th>Attribute</th><th>Specification</th></tr>
        <tr><td>Machine Identifier</td><td><b>{machine_id_html}</b></td></tr>
        <tr><td>Equipment Classification</td><td>{machine_type_html}</td></tr>
        <tr><td>Current Operating Status</td><td>{overall_status_html}</td></tr>
        <tr><td>Health Index</td><td><b>{health_html}</b></td></tr>
      </table>

      <div class="section-title">2. Latest Operating Telemetry</div>
      <table class="table">
        <tr><th>Telemetry Metric</th><th>Observed Value</th><th>Nominal Bound</th></tr>
        <tr><td>Spindle / Tool Temperature</td><td><b>{temp_html}</b></td><td>&lt; 75.0 °C</td></tr>
        <tr><td>Vibration Velocity (RMS)</td><td><b>{vib_html}</b></td><td>&lt; 4.50 mm/s</td></tr>
        <tr><td>Motor Current Draw</td><td><b>{current_html}</b></td><td>&lt; 25.0 A</td></tr>
        <tr><td>Rotational Speed</td><td><b>{rpm_html}</b></td><td>Operating Range</td></tr>
        <tr><td>Tool Wear Duration</td><td><b>{wear_html}</b></td><td>Max 240 min</td></tr>
        <tr><td>Motor Workload</td><td>{workload_html}</td><td>Optimal &lt; 90%</td></tr>
        <tr><td>Operational Scenario</td><td>{scenario_html}</td><td>Not available unless recorded</td></tr>
        <tr><td>Telemetry Recorded At</td><td>{telemetry_time_html}</td><td>System Time</td></tr>
      </table>

      <div class="section-title">3. Recent Telemetry History</div>
      <table class="table">
        <tr><th>Recorded At</th><th>Temperature °C</th><th>Vibration mm/s</th><th>Current A</th><th>RPM</th></tr>
        {telemetry_history_rows}
      </table>

      <div class="section-title">4. Latest AI Predictive Inference</div>
      <table class="table">
        <tr><th>Inference Parameter</th><th>Value</th><th>Context</th></tr>
        <tr><td>Failure Probability</td><td><b>{prob_html}</b></td><td>Risk Estimate</td></tr>
        <tr><td>Classification Threshold</td><td><b>{threshold_html}</b></td><td>Stored with prediction</td></tr>
        <tr><td>Predicted Operational State</td><td><b>{pred_label_html}</b></td><td>Class {pred_class_html}</td></tr>
        <tr><td>Active ML Model</td><td>{model_name_html}</td><td>Stored with prediction</td></tr>
      </table>

      <div class="section-title">5. Maintenance History & Protocols</div>
      <table class="table">
        <tr><th>Protocol Parameter</th><th>Details</th></tr>
        <tr><td>Maintenance Status</td><td><b>{maint_status_html}</b></td></tr>
        <tr><td>Recent Event Type</td><td>{maint_type_html}</td></tr>
        <tr><td>Logged Description</td><td>{maint_desc_html}</td></tr>
        <tr><td>Event Timestamp</td><td>{maint_time_html}</td></tr>
      </table>

      <div class="section-title">6. Recent Maintenance Events</div>
      <table class="table">
        <tr><th>Event Time</th><th>Type</th><th>Status</th><th>Description</th></tr>
        {maintenance_history_rows}
      </table>

      <div class="section-title">7. Diagnostic & Explainability Context</div>
      <div style="font-size: 13px; color: #cbd5e1; background-color: #0f172a; padding: 12px; border-radius: 6px; border: 1px solid #334155;">
        Local SHAP values: Not available. No saved local explanation is associated with the latest prediction.
      </div>

      <div class="section-title">8. Report Scope</div>
      <p>This report includes records available at generation time. It does not verify live database, backend, or inference-engine connectivity.</p>

      <div style="text-align: center;">
        <a href="{frontend_url_html}" class="btn">Open CNC Sentinel AI Dashboard</a>
      </div>
    </div>

    <div class="footer">
      Report Generated: {generated_html}<br>
      Notice: This report includes records available at generation time; data origin is not asserted.
    </div>
  </div>
</body>
</html>"""

    text_content = (
        f"CNC SENTINEL AI — MACHINE HEALTH REPORT\n"
        f"============================================================\n"
        f"Official Title: CNC Sentinel AI — AI-Powered Predictive Maintenance\n"
        f"Report Generated: {report_timestamp_str}\n\n"
        f"1. MACHINE INFORMATION\n"
        f"   Machine ID      : {machine_id}\n"
        f"   Machine Type    : {machine_type}\n"
        f"   Health Index    : {health_val}\n"
        f"   Overall Status  : {overall_status_label}\n\n"
        f"2. LATEST TELEMETRY\n"
        f"   Temperature     : {temp_val}\n"
        f"   Vibration       : {vib_val}\n"
        f"   Current         : {curr_val}\n"
        f"   Rotational Speed: {rpm_val}\n"
        f"   Tool Wear       : {wear_val}\n"
        f"   Workload        : {workload_val}\n"
        f"   Scenario        : {scenario_val}\n"
        f"   Timestamp       : {telemetry_time_str}\n\n"
        f"3. RECENT TELEMETRY (up to 5 records)\n"
        f"{telemetry_history_text}\n\n"
        f"4. LATEST AI PREDICTION\n"
        f"   Failure Prob    : {prob_str}\n"
        f"   Decision Limit  : {thresh_val}\n"
        f"   Predicted State : {pred_label_val}\n"
        f"   Model Name      : {model_name_val}\n\n"
        f"5. MAINTENANCE STATUS\n"
        f"   Status          : {maint_status_val}\n"
        f"   Event Type      : {maint_type_val}\n"
        f"   Description     : {maint_desc_val}\n"
        f"   Timestamp       : {maint_time_str}\n\n"
        f"6. RECENT MAINTENANCE EVENTS (up to 5 records)\n"
        f"   Event Time | Type | Status | Description\n"
        f"{maintenance_history_text}\n\n"
        f"7. EXPLAINABILITY CONTEXT\n"
        f"   Local SHAP values: Not available. No saved local explanation is associated with the latest prediction.\n\n"
        f"8. REPORT SCOPE\n"
        f"   Includes records available at generation time; does not verify live infrastructure connectivity.\n\n"
        f"============================================================\n"
        f"Dashboard: {frontend_url}\n"
        f"Notice: Data origin is not asserted; values are shown as stored.\n"
    )

    return send_email_message(
        subject=subject,
        html_content=html_content,
        text_content=text_content,
        recipient_override=recipient_email,
        force=True,
    )

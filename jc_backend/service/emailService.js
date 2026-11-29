const nodemailer = require("nodemailer");
const ejs = require("ejs");
const path = require("path");

const transporter = nodemailer.createTransport({
  service: "gmail",
  auth: {
    user: process.env.UPDATES_EMAIL_USER,
    pass: process.env.UPDATES_EMAIL_APP_PASS,
  },
});

exports.sendAccountVerificationEmail = async (to, name, url) => {
  const verificationUrl = url;
  const templatePath = path.join(__dirname, "..", "template", "verifyAccount.ejs");
  const htmlContent = await ejs.renderFile(templatePath, {
    name,
    verificationUrl,
  });

  const info = await transporter.sendMail({
    from: `"Jobs Confirmed" <${process.env.UPDATES_EMAIL_USER}>`,
    to,
    subject: "Verify Your Account",
    html: htmlContent,
  });

  return info.messageId;
};

exports.sendWelcomeEmail = async (to, name, password) => {
  const templatePath = path.join(__dirname, "..", "template", "welcomeEmail.ejs");
  const htmlContent = await ejs.renderFile(templatePath, {
    name,
    password,
    loginUrl: process.env.FRONTEND_URI + "/login",
  });
  const info = await transporter.sendMail({
    from: `"Jobs Confirmed" <${process.env.UPDATES_EMAIL_USER}>`,
    to,
    subject: "Welcome to Jobs Confirmed",
    html: htmlContent,
  });
  return info.messageId;
};

// Relays a desktop-app failure debug bundle (HTML dump / screenshot / perf
// log) to the admin inbox — see clientController.js#submitDebugReport and
// the desktop-app plan's "Failure debug capture" section. Falls back
// through OWNER_EMAIL (already used by the grant-*-permission scripts) so
// this doesn't need its own separately-configured address by default.
const DEBUG_REPORT_ADMIN_EMAIL =
  process.env.DEBUG_REPORT_ADMIN_EMAIL || process.env.OWNER_EMAIL || process.env.UPDATES_EMAIL_USER;

exports.sendDebugReportEmail = async ({
  studentId,
  studentEmail,
  walkerStep,
  errorMessage,
  debugRunId,
  attachments,
}) => {
  const subject = `[JobsConfirmed] Desktop debug report — ${walkerStep}`;
  const html = `
    <p><strong>Walker step:</strong> ${walkerStep}</p>
    <p><strong>Student:</strong> ${studentEmail} (${studentId})</p>
    <p><strong>Debug run id:</strong> ${debugRunId || "n/a"}</p>
    <p><strong>Error:</strong> ${errorMessage || "n/a"}</p>
    <p>${attachments.length} attachment(s) below.</p>
  `;

  const info = await transporter.sendMail({
    from: `"Jobs Confirmed" <${process.env.UPDATES_EMAIL_USER}>`,
    to: DEBUG_REPORT_ADMIN_EMAIL,
    subject,
    html,
    attachments,
  });

  return info.messageId;
};

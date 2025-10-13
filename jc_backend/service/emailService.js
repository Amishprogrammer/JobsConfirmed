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

exports.sendCollegeVerificationEmail = async (to, token, collegeName) => {
  const verificationUrl = `${process.env.FRONTEND_URI}/verify-college?token=${token}`;
  const templatePath = path.join(__dirname, "..", "template", "verifyCollege.ejs");
  const htmlContent = await ejs.renderFile(templatePath, {
    collegeName,
    verificationUrl,
  });

  const info = await transporter.sendMail({
    from: `"Jobs Confirmed" <${process.env.UPDATES_EMAIL_USER}>`,
    to,
    subject: "Verify Your College Account",
    html: htmlContent,
  });

  return info.messageId;
};

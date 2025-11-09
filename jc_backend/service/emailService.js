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
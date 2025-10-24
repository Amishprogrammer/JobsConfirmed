
exports.getPublicKey = (req, res) => {
  const key = process.env.PUBLIC_KEY_FOR_PASSWORD_ENCRYPTION.replace(/\\n/g, '\n');
  res.json({ key });
};

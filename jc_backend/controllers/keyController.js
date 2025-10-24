
exports.getPublicKey = (req, res) => {
  const key = process.env.AES_ENCRYPTION_KEY;
  res.json({ key });
};

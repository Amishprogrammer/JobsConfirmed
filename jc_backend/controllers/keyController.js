// The get-public-key endpoint was removed: it returned the symmetric
// AES_ENCRYPTION_KEY to any authenticated user. LinkedIn credentials are now
// encrypted server-side (see studentController.encryptAES), so no key is ever
// shipped to clients. This handler is retained only to return a clear 410 in
// case any stale client still calls the (now-unmounted) route.
exports.getPublicKey = (req, res) => {
  res.status(410).json({ message: "This endpoint has been removed." });
};

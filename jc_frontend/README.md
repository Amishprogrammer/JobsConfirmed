## Generate public/private key for linked in credential encryption

const crypto = require("crypto");

const { publicKey, privateKey } = crypto.generateKeyPairSync("rsa", {
  modulusLength: 2048,
  publicKeyEncoding: { type: "spki", format: "pem" },
  privateKeyEncoding: { type: "pkcs8", format: "pem" },
});

## Generate VAPID keys

const webpush = require("web-push");
const vapidKeys = webpush.generateVAPIDKeys();

## Generate JWT signin key

const crypto = require('crypto');

const keyLengthBytes = 32;
const secretKey = crypto.randomBytes(keyLengthBytes).toString('base64');

## Generate AES Encryption key for linked in credential encryption

const AES_KEY_LENGTH_BYTES = 32;
function generateAesKey() {
    try {
        const key = crypto.randomBytes(AES_KEY_LENGTH_BYTES).toString('base64');
        return key;
    } catch (error) {
        console.error("Error generating random bytes:", error);
        return null;
    }
}
const aesKey = generateAesKey();

## Generate VAPID keys

const webpush = require("web-push");
const vapidKeys = webpush.generateVAPIDKeys();

## Generate JWT signin key

const crypto = require('crypto');

const keyLengthBytes = 32;
const secretKey = crypto.randomBytes(keyLengthBytes).toString('base64');

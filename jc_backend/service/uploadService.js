const { PutObjectCommand, GetObjectCommand } = require("@aws-sdk/client-s3");
const { getSignedUrl } = require("@aws-sdk/s3-request-presigner");
const { s3 } = require("../config/storageClient");

// fileBuffer: Buffer, fileName: string, mimeType: string, bucketName: string
exports.uploadFile = async (fileBuffer, fileName, mimeType, bucketName) => {
  if (!bucketName) throw new Error("Bucket name is required");

  const params = {
    Bucket: bucketName,
    Key: fileName,
    Body: fileBuffer, // directly use buffer
    ContentType: mimeType,
  };

  await s3.send(new PutObjectCommand(params));

  const url = await getSignedUrl(
    s3,
    new GetObjectCommand({ Bucket: bucketName, Key: fileName }),
    { expiresIn: 3600 }
  );

  return { url };
};

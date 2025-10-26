const { S3Client, PutObjectCommand, GetObjectCommand } = require("@aws-sdk/client-s3");
const { randomUUID } = require("crypto");
const path  = require("path");

const s3 = new S3Client({
  endpoint: process.env.MINIO_ENDPOINT || "http://localhost:9000",
  region: process.env.AWS_REGION || "us-east-1",
  forcePathStyle: true, // needed for MinIO
  credentials: {
    accessKeyId: process.env.MINIO_ACCESS_KEY || process.env.AWS_ACCESS_KEY_ID,
    secretAccessKey:
      process.env.MINIO_SECRET_KEY || process.env.AWS_SECRET_ACCESS_KEY,
  },
});

exports.uploadFile = async (fileBuffer, originalName, mimeType, bucketName) => {
  const ext = path.extname(originalName);
  const key = `uploads/${randomUUID()}${ext}`;

  await s3.send(
    new PutObjectCommand({
      Bucket: bucketName || "jobsconfirmed",
      Key: key,
      Body: fileBuffer,
      ContentType: mimeType,
    })
  );

  // Return metadata so it can be stored in DB
  return { key, mimeType, fileName: originalName };
}

exports.getFile = async (bucketName, key) => {
  const params = { Bucket: bucketName, Key: key };
  return s3.send(new GetObjectCommand(params));
}
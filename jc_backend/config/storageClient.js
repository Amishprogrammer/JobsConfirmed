// storageClient.js
const { S3Client } = require("@aws-sdk/client-s3");

let s3;
let storageType;

if (process.env.AWS_ACCESS_KEY_ID && process.env.AWS_SECRET_ACCESS_KEY) {
  // AWS
  console.log("Using AWS S3 storage");
  s3 = new S3Client({
    region: process.env.AWS_REGION || "us-east-1",
    credentials: {
      accessKeyId: process.env.AWS_ACCESS_KEY_ID,
      secretAccessKey: process.env.AWS_SECRET_ACCESS_KEY,
    },
  });
  storageType = "aws";
} else if (process.env.MINIO_ACCESS_KEY && process.env.MINIO_SECRET_KEY && process.env.MINIO_ENDPOINT) {
  // MinIO
  console.log("Using MinIO storage");
  s3 = new S3Client({
    forcePathStyle: true,
    endpoint: process.env.MINIO_ENDPOINT,
    region: "us-east-1", // MinIO doesn't use this
    credentials: {
      accessKeyId: process.env.MINIO_ACCESS_KEY,
      secretAccessKey: process.env.MINIO_SECRET_KEY,
    },
  });
  storageType = "minio";
} else {
  throw new Error("No storage provider configured");
}

module.exports = { s3, storageType };

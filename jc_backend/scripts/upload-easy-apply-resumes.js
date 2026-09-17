#!/usr/bin/env node
/* ---------------------------------------------------------------------------
 * upload-easy-apply-resumes.js
 *
 * One-off: upload a set of local resume PDFs straight to MinIO + Document
 * records (same as the /api/files/upload-file flow, called directly instead
 * of over HTTP so no login/JWT is needed), then register them on the
 * student's ApplicantProfile.resumes[] for job-category-aware selection by
 * the Easy Apply drafting harness. Sets Student.resume_url to the primary
 * one too, so existing single-resume consumers (e.g. referral_messenger's
 * attach_resume) keep working unchanged.
 *
 * Usage (from jc_backend/):
 *   node scripts/upload-easy-apply-resumes.js [email]
 *
 * Reads MONGO_URI / MINIO_* from .env. Re-running replaces the resumes[]
 * list wholesale (idempotent in effect, not additive).
 * ---------------------------------------------------------------------------
 */

require("dotenv").config();
const fs = require("fs");
const path = require("path");
const mongoose = require("mongoose");

const TARGET_EMAIL = (process.argv[2] || process.env.OWNER_EMAIL || "amishsingh1210@gmail.com").toLowerCase();

// label/keywords derived from actually reading each resume's content.
const RESUME_FILES = [
  {
    filePath: "/Users/amishsingh/Downloads/Amish_Singh_Resume_PYBE.pdf",
    label: "Python Backend",
    is_primary: true,
    keywords: [
      "python", "backend", "flask", "rest api", "api", "django", "fastapi",
      "software engineer", "sde", "backend engineer", "oop",
    ],
  },
  {
    filePath: "/Users/amishsingh/Downloads/Amish_Singh_Resume_DE.pdf",
    label: "Data Engineering",
    is_primary: false,
    keywords: [
      "data engineer", "data engineering", "etl", "data pipeline", "pipeline",
      "rabbitmq", "data ingestion", "mongodb", "mysql", "sql", "data platform",
      "distributed data",
    ],
  },
  {
    filePath: "/Users/amishsingh/Downloads/Amish_Singh_Resume_AI.pdf",
    label: "AI/ML",
    is_primary: false,
    keywords: [
      "ai engineer", "machine learning", "ml engineer", "llm", "genai",
      "generative ai", "nlp", "agentic", "prompt engineering", "gemma",
      "artificial intelligence",
    ],
  },
];

async function main() {
  if (!process.env.MONGO_URI) {
    console.error("MONGO_URI not set. Aborting.");
    process.exit(1);
  }

  await mongoose.connect(process.env.MONGO_URI, { autoIndex: true });
  const User = require("../models/User");
  const Student = require("../models/Student");
  const Document = require("../models/Document");
  const ApplicantProfile = require("../models/ApplicantProfile");
  const { uploadFile } = require("../service/uploadService");

  const user = await User.findOne({ email: TARGET_EMAIL });
  if (!user) {
    console.error(`No user found with email ${TARGET_EMAIL}. Aborting.`);
    process.exit(1);
  }

  const student = await Student.findOne({ user: user._id });
  if (!student) {
    console.error(`No Student record for user ${TARGET_EMAIL}. Aborting.`);
    process.exit(1);
  }

  const bucket = process.env.MINIO_BUCKET_NAME || "jobsconfirmed";
  const resumes = [];
  let primaryResumeUrl = "";

  for (const entry of RESUME_FILES) {
    if (!fs.existsSync(entry.filePath)) {
      console.error(`  ✗ Skipping ${entry.label}: file not found at ${entry.filePath}`);
      continue;
    }

    const buffer = fs.readFileSync(entry.filePath);
    const originalName = path.basename(entry.filePath);
    const result = await uploadFile(buffer, originalName, "application/pdf", bucket);

    const document = await Document.create({
      filename: result.fileName,
      key: result.key,
      mimeType: result.mimeType,
      size: buffer.length,
      storageBucket: bucket,
    });

    const resumeUrl = `${process.env.BASE_URL}/api/files/get-file/${document._id}`;
    resumes.push({
      label: entry.label,
      keywords: entry.keywords,
      resume_url: resumeUrl,
      is_primary: entry.is_primary,
    });

    if (entry.is_primary) {
      primaryResumeUrl = resumeUrl;
    }

    console.log(`  ✓ Uploaded ${entry.label} (${originalName}) -> ${resumeUrl}`);
  }

  if (resumes.length === 0) {
    console.error("No resumes were uploaded. Aborting.");
    process.exit(1);
  }

  await ApplicantProfile.findOneAndUpdate(
    { student: student._id },
    { $set: { resumes } },
    { new: true, upsert: true, setDefaultsOnInsert: true }
  );
  console.log(`✓ Registered ${resumes.length} resume(s) on ApplicantProfile for student ${student._id}`);

  if (primaryResumeUrl) {
    student.resume_url = primaryResumeUrl;
    await student.save();
    console.log(`✓ Set Student.resume_url (primary) to ${primaryResumeUrl}`);
  }

  await mongoose.disconnect();
}

main().catch((err) => {
  console.error("Upload failed:", err);
  process.exit(1);
});

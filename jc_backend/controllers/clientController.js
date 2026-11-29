// Endpoints for the desktop client (see the JobsConfirmed desktop-app plan,
// "The real engineering lift"). Everything here is scoped to the
// authenticated student's own JWT — nothing on this surface ever touches
// Mongo/MinIO service credentials directly, and nothing here should be
// reachable without validateAuth + requireRole("student") in
// routes/clientRoutes.js.
const Student = require("../models/Student");
const DebugReport = require("../models/DebugReport");
const Job = require("../models/Job");
const Profile = require("../models/Profile");
const Company = require("../models/Company");
const OutreachEvent = require("../models/OutreachEvent");
const ApplicationDraft = require("../models/ApplicationDraft");
const emailService = require("../service/emailService");

// Shared cap across all bulk-ingest endpoints below — keeps a single
// client submission bounded regardless of how much a run collected
// locally; the client is expected to batch and call these repeatedly.
const MAX_BULK_ITEMS = 200;

async function resolveStudentId(req) {
  const student = await Student.findOne({ user: req.user.dbUser._id }).select("_id");
  return student ? student._id : null;
}

// Phase 0 stub: plain JSON reflecting the student's *current* DB
// permissions (not the JWT's, which are only refreshed at login — see
// grant-auto-outreach-permission.js's note on that). The desktop app can
// poll this instead of forcing a re-login when a permission changes.
//
// This is NOT yet the signed/encrypted runtime-config channel described in
// the plan's "Licensing and a kill switch" and "Kill switch and release
// channels" sections (RSA-signed selectors/prompts, a global feature-flag
// kill switch). That's a later phase, once there's actual client-side
// automation logic to gate — this stub only carries what Phase 0 needs:
// telling the client which capabilities it's allowed to run.
exports.getRuntimeConfig = async (req, res) => {
  try {
    const permissions = req.user.dbUser.permissions || [];
    return res.json({
      success: true,
      permissions,
      capabilities: {
        easyApply: permissions.includes("manage_own_applications"),
        autoOutreach: permissions.includes("auto_outreach"),
      },
      fetchedAt: new Date().toISOString(),
    });
  } catch (error) {
    res.status(500).json({ success: false, message: "Server error", error: error.message });
  }
};

// Relays a failed-step debug bundle (HTML dump / screenshot / perf log) to
// the admin inbox and tells the client whether it's safe to delete the
// local copy — see the plan's "Failure debug capture" section. The bundle
// itself is never written to Mongo, only email-relayed; we keep a metadata
// row so a spike in one walker_step is visible without holding the payloads.
exports.submitDebugReport = async (req, res) => {
  try {
    const studentId = await resolveStudentId(req);
    if (!studentId) {
      return res.status(404).json({ success: false, message: "No student record for this user" });
    }

    const { walker_step, error_message, debug_run_id, job_id } = req.body;
    if (!walker_step) {
      return res.status(400).json({ success: false, message: "walker_step is required" });
    }

    const files = req.files || [];
    const attachments = files.map((f) => ({
      filename: f.originalname,
      content: f.buffer,
      contentType: f.mimetype,
    }));

    const report = new DebugReport({
      student: studentId,
      walker_step,
      job: job_id || null,
      debug_run_id: debug_run_id || "",
      error_message: error_message || "",
      attachment_count: attachments.length,
    });

    try {
      await emailService.sendDebugReportEmail({
        studentId,
        studentEmail: req.user.email,
        walkerStep: walker_step,
        errorMessage: error_message || "",
        debugRunId: debug_run_id || "",
        attachments,
      });
      report.emailed = true;
    } catch (emailError) {
      report.emailed = false;
      report.email_error = emailError.message;
    }

    await report.save();

    // safe_to_delete only when the relay actually succeeded — the client
    // should retry-with-backoff and keep the local copy otherwise, per the
    // plan (delete-on-success, bounded-retry-then-delete-anyway on failure).
    return res.json({ success: true, emailed: report.emailed, safe_to_delete: report.emailed });
  } catch (error) {
    res.status(500).json({ success: false, message: "Server error", error: error.message });
  }
};


// Bulk-upserts jobs a client scraped locally (Job aggregation phase of the
// desktop-app plan — see "What runs where"). Dedup mirrors the key the
// existing Python scrapers already use (job_link + source — see
// safe_insert() calls in jc_scripts/core/indeed/jobs/job_scanner.py), now
// enforced by models/Job.js's unique compound index so concurrent client
// devices submitting the same posting can't create duplicates.
exports.ingestJobs = async (req, res) => {
  try {
    const jobs = Array.isArray(req.body.jobs) ? req.body.jobs : [];
    if (!jobs.length) {
      return res.status(400).json({ success: false, message: "jobs must be a non-empty array" });
    }
    if (jobs.length > MAX_BULK_ITEMS) {
      return res.status(400).json({ success: false, message: `Too many jobs in one request (max ${MAX_BULK_ITEMS})` });
    }

    const REQUIRED_FIELDS = ["job_title", "source", "company", "location", "job_link", "time_posted"];
    let inserted = 0;
    let updated = 0;
    const invalid = [];
    // Returned so a client that discovered + ingested a job itself can
    // later reference the same document in POST /api/client/application-result
    // — GET /api/jobs has no job_link filter, so this is the only way back
    // to the Mongo _id for a job the client just submitted.
    const results = [];

    for (const raw of jobs) {
      const missing = REQUIRED_FIELDS.filter((f) => !raw || !raw[f]);
      if (missing.length) {
        invalid.push({ job_link: raw && raw.job_link, missing });
        continue;
      }

      const timePosted = new Date(raw.time_posted);
      if (Number.isNaN(timePosted.getTime())) {
        invalid.push({ job_link: raw.job_link, missing: ["time_posted (invalid date)"] });
        continue;
      }

      let result;
      try {
        result = await Job.findOneAndUpdate(
          { job_link: raw.job_link, source: raw.source },
          {
            $set: {
              job_title: raw.job_title,
              company: raw.company,
              location: raw.location,
              time_posted: timePosted,
              ...(raw.description ? { description: raw.description } : {}),
            },
            $setOnInsert: { job_link: raw.job_link, source: raw.source },
          },
          { upsert: true, new: true, includeResultMetadata: true, runValidators: true }
        );
      } catch (writeError) {
        invalid.push({ job_link: raw.job_link, missing: [writeError.message] });
        continue;
      }

      if (result.lastErrorObject && result.lastErrorObject.upserted) {
        inserted += 1;
      } else {
        updated += 1;
      }
      results.push({ job_link: raw.job_link, source: raw.source, id: result.value._id });
    }

    return res.json({ success: true, inserted, updated, results, invalid_count: invalid.length, invalid });
  } catch (error) {
    res.status(500).json({ success: false, message: "Server error", error: error.message });
  }
};

// Resolves a Company reference from either an existing ObjectId or an
// inline {company_name, company_link, ...} payload, upserting the Company
// doc by company_link (falling back to company_name) — mirrors how
// jc_scripts/core/linkedin/peoples/company_scanner.py already populates
// this collection, just reachable from a client device now instead of
// only the central scraper fleet.
async function resolveCompanyId(companyInput) {
  if (!companyInput) return null;
  if (typeof companyInput === "string") {
    return companyInput;
  }
  const { company_name, company_link, source, employees, followers, industry, location } = companyInput;
  if (!company_name) return null;

  const query = company_link ? { company_link } : { company_name };
  const update = {
    $set: {
      company_name,
      source: source || "LinkedIn",
      ...(company_link ? { company_link } : {}),
      ...(employees ? { employees } : {}),
      ...(followers ? { followers } : {}),
      ...(industry ? { industry } : {}),
      ...(location ? { location } : {}),
    },
  };
  const company = await Company.findOneAndUpdate(query, update, { upsert: true, new: true });
  return company._id;
}

// Bulk-upserts referral candidates a client discovered locally (Referral
// Discovery phase — see "What runs where"). This is the same `profiles`
// collection jc_scripts/core/linkedin/peoples/people_scanner.py already
// writes to directly via pymongo; dedup by `link` uses the unique index
// already declared on models/Profile.js.
exports.ingestReferralCandidates = async (req, res) => {
  try {
    const candidates = Array.isArray(req.body.candidates) ? req.body.candidates : [];
    if (!candidates.length) {
      return res.status(400).json({ success: false, message: "candidates must be a non-empty array" });
    }
    if (candidates.length > MAX_BULK_ITEMS) {
      return res.status(400).json({ success: false, message: `Too many candidates in one request (max ${MAX_BULK_ITEMS})` });
    }

    let inserted = 0;
    let updated = 0;
    const invalid = [];

    for (const raw of candidates) {
      if (!raw || !raw.link || !raw.name) {
        invalid.push({ link: raw && raw.link, reason: "name and link are required" });
        continue;
      }

      const companyId = await resolveCompanyId(raw.company || raw.company_id);
      if (!companyId) {
        invalid.push({ link: raw.link, reason: "company (or company_id) is required — Profile.company is required" });
        continue;
      }

      let result;
      try {
        result = await Profile.findOneAndUpdate(
          { link: raw.link },
          {
            $set: {
              name: raw.name,
              company: companyId,
              ...(typeof raw.resume_found === "boolean" ? { resume_found: raw.resume_found } : {}),
            },
          },
          { upsert: true, new: false, includeResultMetadata: true, runValidators: true }
        );
      } catch (writeError) {
        invalid.push({ link: raw.link, reason: writeError.message });
        continue;
      }

      if (result.lastErrorObject && result.lastErrorObject.upserted) {
        inserted += 1;
      } else {
        updated += 1;
      }
    }

    return res.json({ success: true, inserted, updated, invalid_count: invalid.length, invalid });
  } catch (error) {
    res.status(500).json({ success: false, message: "Server error", error: error.message });
  }
};

// Records a single Connect/Follow/Message attempt a client ran locally.
// Deliberately gated behind the live `auto_outreach` DB permission (not
// the JWT's, which is only refreshed at login — same staleness note as
// getRuntimeConfig above) so this stays admin-controlled per the desktop
// plan's "Gating auto-messaging" section: off by default, opt-in per
// student via scripts/grant-auto-outreach-permission.js.
exports.submitOutreachEvent = async (req, res) => {
  try {
    const permissions = req.user.dbUser.permissions || [];
    if (!permissions.includes("auto_outreach")) {
      return res.status(403).json({ success: false, message: "auto_outreach permission is not granted for this account" });
    }

    const studentId = await resolveStudentId(req);
    if (!studentId) {
      return res.status(404).json({ success: false, message: "No student record for this user" });
    }

    const { profile_id, profile_link, action, status, message_text, error_message, debug_run_id, client_event_id } = req.body;

    if (!OutreachEvent.ACTIONS.includes(action)) {
      return res.status(400).json({ success: false, message: `action must be one of ${OutreachEvent.ACTIONS.join(", ")}` });
    }
    if (!OutreachEvent.STATUSES.includes(status)) {
      return res.status(400).json({ success: false, message: `status must be one of ${OutreachEvent.STATUSES.join(", ")}` });
    }

    let profile = null;
    if (profile_id) {
      profile = await Profile.findById(profile_id);
    } else if (profile_link) {
      profile = await Profile.findOne({ link: profile_link });
    }
    if (!profile) {
      return res.status(404).json({
        success: false,
        message: "Unknown profile — call /api/client/referral-candidates/ingest first so the profile (with its company) exists, then pass its profile_id or profile_link here",
      });
    }

    if (client_event_id) {
      const existing = await OutreachEvent.findOne({ student: studentId, client_event_id });
      if (existing) {
        return res.json({ success: true, duplicate: true, event_id: existing._id });
      }
    }

    const event = await OutreachEvent.create({
      student: studentId,
      profile: profile._id,
      action,
      status,
      message_text: message_text || "",
      error_message: error_message || "",
      debug_run_id: debug_run_id || "",
      client_event_id: client_event_id || null,
    });

    // Backward compatibility: referral_messenger.py's own reporting reads
    // these flat flags directly off the Profile doc. Keep them accurate
    // regardless of whether the message came from that central script or
    // a distributed client.
    if (action === "message") {
      await Profile.updateOne(
        { _id: profile._id },
        {
          $set: {
            referral_messaged: status === "sent",
            ...(status === "sent" ? { referral_messaged_at: new Date() } : {}),
            referral_message_error: status === "failed" ? error_message || "" : "",
          },
        }
      );
    }

    return res.json({ success: true, event_id: event._id });
  } catch (error) {
    if (error.code === 11000) {
      return res.status(409).json({ success: false, message: "Duplicate client_event_id for this student" });
    }
    res.status(500).json({ success: false, message: "Server error", error: error.message });
  }
};

const APPLICATION_RESULT_STATUSES = ["submitting", "submitted", "submit_failed", "skipped", "failed", "manual_required"];

// Reports the finished outcome of a client-run application attempt
// (gemma4 draft -> review -> submit, all client-side per the plan) back
// into the shared ApplicationDraft record so it's visible centrally.
// Upserts on the same {student, job} unique index applicationDraftController.js
// already relies on, since a fully autonomous client run may never have
// created a draft via that controller's own endpoints.
exports.submitApplicationResult = async (req, res) => {
  try {
    const studentId = await resolveStudentId(req);
    if (!studentId) {
      return res.status(404).json({ success: false, message: "No student record for this user" });
    }

    const { job_id, status, error_message, debug_run_id, resume_version_used } = req.body;
    if (!job_id) {
      return res.status(400).json({ success: false, message: "job_id is required" });
    }
    if (!APPLICATION_RESULT_STATUSES.includes(status)) {
      return res.status(400).json({
        success: false,
        message: `status must be one of ${APPLICATION_RESULT_STATUSES.join(", ")} — this endpoint reports a finished attempt, not draft-review states`,
      });
    }

    const draft = await ApplicationDraft.findOneAndUpdate(
      { student: studentId, job: job_id },
      {
        $set: {
          status,
          draft_error: error_message || "",
          debug_run_id: debug_run_id || "",
          ...(resume_version_used ? { resume_version_used } : {}),
        },
      },
      { upsert: true, new: true, setDefaultsOnInsert: true, runValidators: true }
    );

    return res.json({ success: true, draft_id: draft._id, status: draft.status });
  } catch (error) {
    res.status(500).json({ success: false, message: "Server error", error: error.message });
  }
};

const DRAFT_ANSWER_FIELD_TYPES = ["text", "textarea", "select", "radio", "checkbox", "numeric", "tel", "email"];
const DRAFT_ANSWER_CONFIDENCES = ["high", "low", "skipped"];
const DRAFT_ANSWER_SOURCES = ["llm", "profile_field", "cached"];

function sanitizeDraftAnswers(answers) {
  if (!Array.isArray(answers)) return [];
  return answers.map((a) => ({
    question_text: a.question_text || "",
    field_type: DRAFT_ANSWER_FIELD_TYPES.includes(a.field_type) ? a.field_type : "text",
    options: Array.isArray(a.options) ? a.options : [],
    drafted_answer: a.drafted_answer || "",
    edited_answer: a.edited_answer != null ? a.edited_answer : null,
    confidence: DRAFT_ANSWER_CONFIDENCES.includes(a.confidence) ? a.confidence : "high",
    source: DRAFT_ANSWER_SOURCES.includes(a.source) ? a.source : "llm",
  }));
}

// Creates or overwrites the client's own draft for a job — the client-side
// counterpart to easy_apply_walker.py's save_application_draft(), which
// today writes this same shape directly to Mongo (see ApplicationDraft.js's
// header comment: "Python writes directly to this collection, bypassing
// Mongoose"). The desktop sidecar calls this instead, so a distributed
// client run stays visible through the same review queue
// (GET /api/application-drafts) an admin-run script would populate.
// Upserts on the {student, job} unique index — one draft per job per
// student, overwritten on redraft (e.g. a retry after a previously failed
// attempt).
exports.createOrUpdateApplicationDraft = async (req, res) => {
  try {
    const studentId = await resolveStudentId(req);
    if (!studentId) {
      return res.status(404).json({ success: false, message: "No student record for this user" });
    }

    const {
      job_id,
      job_link,
      source,
      batch_id,
      status,
      answers,
      resume_version_used,
      draft_error,
      debug_run_id,
    } = req.body;

    let jobId = job_id;
    if (!jobId && job_link) {
      const job = await Job.findOne({ job_link, ...(source ? { source } : {}) }).select("_id");
      if (!job) {
        return res.status(404).json({
          success: false,
          message: "No matching job found for job_link — ingest it first via /jobs/ingest",
        });
      }
      jobId = job._id;
    }
    if (!jobId) {
      return res.status(400).json({ success: false, message: "job_id (or job_link) is required" });
    }

    const draftStatus = status && ApplicationDraft.STATUSES.includes(status) ? status : "drafted";

    const draft = await ApplicationDraft.findOneAndUpdate(
      { student: studentId, job: jobId },
      {
        $set: {
          status: draftStatus,
          batch_id: batch_id || "",
          answers: sanitizeDraftAnswers(answers),
          resume_version_used: resume_version_used || "",
          draft_error: draft_error || "",
          debug_run_id: debug_run_id || "",
        },
      },
      { upsert: true, new: true, setDefaultsOnInsert: true, runValidators: true }
    );

    return res.json({ success: true, draft_id: draft._id, status: draft.status });
  } catch (error) {
    if (error.name === "CastError") {
      return res.status(400).json({ success: false, message: "Invalid job_id" });
    }
    res.status(500).json({ success: false, message: "Server error", error: error.message });
  }
};

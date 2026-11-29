const ApplicationDraft = require("../models/ApplicationDraft");
const ApplicantProfile = require("../models/ApplicantProfile");
const Student = require("../models/Student");

async function resolveStudentId(req) {
  const student = await Student.findOne({ user: req.user.dbUser._id }).select("_id");
  return student ? student._id : null;
}

// A manual edit in the review queue is a correction the LLM should never
// need again — save it as a qa_pair so llm_drafter.py's
// known_answer_for_similar_question hint picks it up on future jobs, not
// just this one draft. question_pattern matches fuzzy-searched
// lowercased in llm_drafter.py, so storing the lowercased question verbatim
// gives an exact (or very close) match next time the same question appears.
async function upsertQaPair(studentId, questionText, answer) {
  if (!questionText || !answer) return;
  const pattern = questionText.trim().toLowerCase();
  const now = new Date();
  const matched = await ApplicantProfile.updateOne(
    { student: studentId, "qa_pairs.question_pattern": pattern },
    { $set: { "qa_pairs.$.answer": answer, "qa_pairs.$.updatedAt": now } }
  );
  if (matched.matchedCount === 0) {
    await ApplicantProfile.updateOne(
      { student: studentId },
      { $push: { qa_pairs: { question_pattern: pattern, answer, updatedAt: now } } }
    );
  }
}

// Statuses a human would actually want to review/act on — excludes terminal
// submit-pass statuses (submitting/submitted/submit_failed/rejected) and
// dead-end skips (skipped/failed) unless explicitly requested via ?status=.
const DEFAULT_QUEUE_STATUSES = ["drafted", "edited"];

exports.listDrafts = async (req, res) => {
  try {
    const studentId = await resolveStudentId(req);
    if (!studentId) {
      return res.status(404).json({ success: false, message: "No student record for this user" });
    }

    const page = parseInt(req.query.page) || 1;
    const limit = parseInt(req.query.limit) || 20;
    const skip = (page - 1) * limit;

    const query = { student: studentId };
    if (req.query.status && req.query.status !== "all") {
      query.status = req.query.status;
    } else if (!req.query.status && req.query.batch_id) {
      query.batch_id = req.query.batch_id;
    } else if (!req.query.status) {
      query.status = { $in: DEFAULT_QUEUE_STATUSES };
    }
    // status=all intentionally leaves query.status unset — needed by a
    // client (e.g. the desktop sidecar) that wants every previously
    // drafted job id, regardless of status, to avoid re-drafting one it
    // already has a record for.

    const [drafts, total] = await Promise.all([
      ApplicationDraft.find(query)
        .populate("job")
        .sort({ createdAt: -1 })
        .skip(skip)
        .limit(limit),
      ApplicationDraft.countDocuments(query),
    ]);

    res.json({
      success: true,
      drafts,
      page,
      totalRecords: total,
      totalPages: Math.ceil(total / limit),
    });
  } catch (error) {
    res.status(500).json({ success: false, message: "Server error", error: error.message });
  }
};

exports.getDraft = async (req, res) => {
  try {
    const studentId = await resolveStudentId(req);
    if (!studentId) {
      return res.status(404).json({ success: false, message: "No student record for this user" });
    }

    const draft = await ApplicationDraft.findOne({ _id: req.params.id, student: studentId }).populate("job");
    if (!draft) {
      return res.status(404).json({ success: false, message: "Draft not found" });
    }

    res.json({ success: true, draft });
  } catch (error) {
    res.status(500).json({ success: false, message: "Server error", error: error.message });
  }
};

exports.updateDraftAnswer = async (req, res) => {
  try {
    const studentId = await resolveStudentId(req);
    if (!studentId) {
      return res.status(404).json({ success: false, message: "No student record for this user" });
    }

    const { answers } = req.body;
    if (!Array.isArray(answers)) {
      return res.status(400).json({ success: false, message: "answers array is required" });
    }

    const draft = await ApplicationDraft.findOne({ _id: req.params.id, student: studentId });
    if (!draft) {
      return res.status(404).json({ success: false, message: "Draft not found" });
    }

    // Merge by index — only edited_answer is ever writable from here, the
    // drafted_answer/question_text/etc stay as the LLM produced them.
    const qaSaves = [];
    answers.forEach((incoming, i) => {
      if (draft.answers[i] && typeof incoming.edited_answer === "string") {
        draft.answers[i].edited_answer = incoming.edited_answer;
        // Skipped (voluntary/survey) questions were intentionally left
        // blank by design — an edit to one of those isn't a "here's the
        // right answer" correction, so it shouldn't feed back into qa_pairs.
        if (incoming.edited_answer.trim() && draft.answers[i].confidence !== "skipped") {
          qaSaves.push(upsertQaPair(studentId, draft.answers[i].question_text, incoming.edited_answer.trim()));
        }
      }
    });
    if (draft.status === "drafted") {
      draft.status = "edited";
    }
    await Promise.all([draft.save(), ...qaSaves]);
    await draft.populate("job");

    res.json({ success: true, draft });
  } catch (error) {
    res.status(500).json({ success: false, message: "Server error", error: error.message });
  }
};

exports.bulkApprove = async (req, res) => {
  try {
    const studentId = await resolveStudentId(req);
    if (!studentId) {
      return res.status(404).json({ success: false, message: "No student record for this user" });
    }

    const { ids } = req.body;
    if (!Array.isArray(ids) || ids.length === 0) {
      return res.status(400).json({ success: false, message: "ids array is required" });
    }

    // This status flip is the entire handoff to the separate,
    // manually-triggered submit pass (out of scope here) — it queries
    // ApplicationDraft.find({status:"approved"}) and claims each one.
    const result = await ApplicationDraft.updateMany(
      { _id: { $in: ids }, student: studentId, status: { $in: DEFAULT_QUEUE_STATUSES } },
      { $set: { status: "approved" } }
    );

    res.json({ success: true, matched: result.matchedCount, modified: result.modifiedCount });
  } catch (error) {
    res.status(500).json({ success: false, message: "Server error", error: error.message });
  }
};

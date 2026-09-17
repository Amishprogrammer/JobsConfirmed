const ApplicantProfile = require("../models/ApplicantProfile");
const Student = require("../models/Student");

async function resolveStudentId(req) {
  const student = await Student.findOne({ user: req.user.dbUser._id }).select("_id");
  return student ? student._id : null;
}

exports.getMyProfile = async (req, res) => {
  try {
    const studentId = await resolveStudentId(req);
    if (!studentId) {
      return res.status(404).json({ success: false, message: "No student record for this user" });
    }

    const profile = await ApplicantProfile.findOne({ student: studentId });
    return res.json({ success: true, data: profile || null });
  } catch (error) {
    res.status(500).json({ success: false, message: "Server error", error: error.message });
  }
};

exports.upsertMyProfile = async (req, res) => {
  try {
    const studentId = await resolveStudentId(req);
    if (!studentId) {
      return res.status(404).json({ success: false, message: "No student record for this user" });
    }

    const {
      work_authorization,
      notice_period_days,
      expected_ctc_lpa,
      years_experience,
      willing_to_relocate,
      current_location,
      phone,
      qa_pairs,
    } = req.body;

    const update = {
      ...(work_authorization !== undefined && { work_authorization }),
      ...(notice_period_days !== undefined && { notice_period_days }),
      ...(expected_ctc_lpa !== undefined && { expected_ctc_lpa }),
      ...(years_experience !== undefined && { years_experience }),
      ...(willing_to_relocate !== undefined && { willing_to_relocate }),
      ...(current_location !== undefined && { current_location }),
      ...(phone !== undefined && { phone }),
      ...(Array.isArray(qa_pairs) && {
        qa_pairs: qa_pairs.map((qa) => ({
          question_pattern: (qa.question_pattern || "").trim().toLowerCase(),
          answer: qa.answer || "",
          updatedAt: new Date(),
        })),
      }),
    };

    const profile = await ApplicantProfile.findOneAndUpdate(
      { student: studentId },
      { $set: update },
      { new: true, upsert: true, setDefaultsOnInsert: true }
    );

    return res.json({ success: true, data: profile });
  } catch (error) {
    res.status(500).json({ success: false, message: "Server error", error: error.message });
  }
};

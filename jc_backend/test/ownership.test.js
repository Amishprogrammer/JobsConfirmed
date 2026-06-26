const test = require("node:test");
const assert = require("node:assert");
const { ensureSameCollege } = require("../middleware/ownership");

const COLLEGE_A = "5f8d04b3ab35b2c1d8e4f111";
const COLLEGE_B = "5f8d04b3ab35b2c1d8e4f222";

function reqFor(role, college) {
  return {
    user: {
      role,
      dbUser: college ? { college: { toString: () => college } } : {},
    },
  };
}

test("admin may act on any college", () => {
  assert.strictEqual(ensureSameCollege(reqFor("admin", COLLEGE_A), COLLEGE_B), true);
});

test("college user may act on its own college", () => {
  assert.strictEqual(ensureSameCollege(reqFor("college", COLLEGE_A), COLLEGE_A), true);
});

test("college user may NOT act on another college", () => {
  assert.strictEqual(ensureSameCollege(reqFor("college", COLLEGE_A), COLLEGE_B), false);
});

test("student with matching college passes (controllers add role gates separately)", () => {
  assert.strictEqual(ensureSameCollege(reqFor("student", COLLEGE_A), COLLEGE_A), true);
});

test("missing user is denied", () => {
  assert.strictEqual(ensureSameCollege({}, COLLEGE_A), false);
});

test("user without a college is denied", () => {
  assert.strictEqual(ensureSameCollege(reqFor("college", null), COLLEGE_A), false);
});

test("null/undefined target collegeId is denied for non-admins", () => {
  assert.strictEqual(ensureSameCollege(reqFor("college", COLLEGE_A), null), false);
  assert.strictEqual(ensureSameCollege(reqFor("college", COLLEGE_A), undefined), false);
});

test("ObjectId-vs-string comparison works", () => {
  // dbUser.college is an ObjectId-like (toString); target is a plain string.
  assert.strictEqual(ensureSameCollege(reqFor("college", COLLEGE_A), String(COLLEGE_A)), true);
});

const test = require("node:test");
const assert = require("node:assert");
const {
  resolveAlertTimeWindow,
  objectIdFromDate,
  DURATION_PRESET_HOURS,
} = require("../controllers/jobAlertController");

test("no time params => no window", () => {
  const { gt, lt } = resolveAlertTimeWindow({});
  assert.strictEqual(gt, null);
  assert.strictEqual(lt, null);
});

test("legacy preset maps to an hours lookback", () => {
  const before = Date.now();
  const { gt, lt } = resolveAlertTimeWindow({ duration: "6hr" });
  assert.strictEqual(lt, null);
  assert.ok(gt instanceof Date);
  const expectedMs = DURATION_PRESET_HOURS["6hr"] * 3600 * 1000;
  const diff = before - gt.getTime();
  // Allow a small execution-time tolerance.
  assert.ok(Math.abs(diff - expectedMs) < 2000, `lookback ~6h, got ${diff}ms`);
});

test("unknown preset => no window", () => {
  const { gt, lt } = resolveAlertTimeWindow({ duration: "nonsense" });
  assert.strictEqual(gt, null);
  assert.strictEqual(lt, null);
});

test("arbitrary minutes lookback", () => {
  const before = Date.now();
  const { gt, lt } = resolveAlertTimeWindow({ durationMinutes: "90" });
  assert.strictEqual(lt, null);
  const diff = before - gt.getTime();
  assert.ok(Math.abs(diff - 90 * 60 * 1000) < 2000);
});

test("non-positive / invalid minutes are ignored", () => {
  assert.deepStrictEqual(resolveAlertTimeWindow({ durationMinutes: "0" }), { gt: null, lt: null });
  assert.deepStrictEqual(resolveAlertTimeWindow({ durationMinutes: "-5" }), { gt: null, lt: null });
  assert.deepStrictEqual(resolveAlertTimeWindow({ durationMinutes: "abc" }), { gt: null, lt: null });
});

test("explicit from/to range", () => {
  const from = "2026-06-01T00:00:00.000Z";
  const to = "2026-06-02T00:00:00.000Z";
  const { gt, lt } = resolveAlertTimeWindow({ from, to });
  assert.strictEqual(gt.toISOString(), from);
  assert.strictEqual(lt.toISOString(), to);
});

test("from only (open-ended range)", () => {
  const from = "2026-06-01T00:00:00.000Z";
  const { gt, lt } = resolveAlertTimeWindow({ from });
  assert.strictEqual(gt.toISOString(), from);
  assert.strictEqual(lt, null);
});

test("range takes priority over preset and minutes", () => {
  const from = "2026-06-01T00:00:00.000Z";
  const { gt } = resolveAlertTimeWindow({ from, duration: "1hr", durationMinutes: "30" });
  assert.strictEqual(gt.toISOString(), from);
});

test("invalid date strings are treated as absent", () => {
  const { gt, lt } = resolveAlertTimeWindow({ from: "not-a-date", to: "also-bad" });
  assert.strictEqual(gt, null);
  assert.strictEqual(lt, null);
});

test("objectIdFromDate encodes the timestamp (seconds) in the id", () => {
  const d = new Date("2026-06-01T00:00:00.000Z");
  const oid = objectIdFromDate(d);
  // First 4 bytes of an ObjectId are the unix timestamp in seconds.
  assert.strictEqual(oid.getTimestamp().getTime(), Math.floor(d.getTime() / 1000) * 1000);
});

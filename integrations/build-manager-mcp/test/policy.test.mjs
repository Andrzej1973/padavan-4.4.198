import test from "node:test";
import assert from "node:assert/strict";

const safeRef = (ref, pattern = /^(main|(?:feat|fix|port|chore|codex)\/[A-Za-z0-9._/-]+)$/) =>
  typeof ref === "string" && ref.length <= 180 && !ref.startsWith("-") &&
  !ref.includes("..") && !/[~^:?*\[\]\\]/.test(ref) &&
  !ref.endsWith(".") && !ref.endsWith(".lock") && pattern.test(ref);

const validateOverrides = value => {
  if (!value) return "";
  if (typeof value !== "string" || value.length > 240 ||
      !/^\.internal\/firmware\/boards\/custom\/[A-Za-z0-9._-]+\.config$/.test(value) ||
      value.includes("..")) throw new Error("invalid override path");
  return value;
};

test("allows main and known work branches", () => {
  for (const ref of ["main", "feat/build-manager", "fix/usb-validation", "port/asus-rt-n14u"]) {
    assert.equal(safeRef(ref), true, ref);
  }
});
test("rejects unsafe refs", () => {
  for (const ref of ["../main", "main..evil", "-main", "feature/test", "main.lock", "main?x"]) {
    assert.equal(safeRef(ref), false, ref);
  }
});
test("only accepts committed custom config paths", () => {
  assert.equal(validateOverrides(""), "");
  assert.equal(validateOverrides(".internal/firmware/boards/custom/lab.config"), ".internal/firmware/boards/custom/lab.config");
  assert.throws(() => validateOverrides("../../secrets"));
  assert.throws(() => validateOverrides(".github/workflows/evil.yml"));
});

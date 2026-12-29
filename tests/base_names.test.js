const assert = require("node:assert/strict");
const test = require("node:test");
const { uniqueName, upsert } = require("../web/base_names.js");

test("adds the first suffix when a saved base has the same name", () => {
  assert.equal(uniqueName("War Base", [{ name: "War Base" }]), "War Base-1");
});

test("increments the suffix past names that are already saved", () => {
  const saves = [{ name: "War Base" }, { name: "War Base-1" }, { name: "War Base-2" }];
  assert.equal(uniqueName("War Base", saves), "War Base-3");
});

test("re-saving a previously saved base updates its entry without adding a duplicate", () => {
  const original = { name: "War Base", items: ["old"] };
  const other = { name: "Farm Base", items: [] };
  const updated = { name: "War Base", items: ["new"] };

  assert.deepEqual(upsert([other, original], updated), [updated, other]);
});

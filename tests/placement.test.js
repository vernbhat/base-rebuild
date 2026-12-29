const assert = require("node:assert/strict");
const test = require("node:test");
const { createGridOccupancy, getPlacementLimit, withPlacementDefId } = require("../web/placement.js");

const GRID_SIZE = 44;
const DEFS = {
  building: { size: 3 },
  trap: { size: 1 },
  tesla: { size: 2 }
};

function occupancyFor(...placements) {
  return createGridOccupancy(GRID_SIZE, placements, placement => DEFS[placement.defId].size);
}

test("trap recommendations cannot overlap an existing building", () => {
  const occupiedByBuilding = occupancyFor({ defId: "building", x: 10, y: 10 });
  assert.equal(occupiedByBuilding.isFree(12, 12, 1), false);
});

test("trap recommendations cannot overlap existing traps", () => {
  const occupiedByTrap = occupancyFor({ defId: "trap", x: 14, y: 14 });
  assert.equal(occupiedByTrap.isFree(14, 14, 1), false);
});

test("trap recommendations cannot overlap Hidden Teslas", () => {
  const teslaSuggestions = [{ x: 18, y: 18 }];
  const occupiedByTesla = occupancyFor(...withPlacementDefId(teslaSuggestions, "tesla"));
  assert.equal(occupiedByTesla.isFree(19, 19, 1), false);
});

test("Hidden Tesla recommendations cannot overlap other Hidden Teslas", () => {
  const occupiedByTesla = occupancyFor({ defId: "tesla", x: 22, y: 22 });
  assert.equal(occupiedByTesla.isFree(23, 23, 2), false);
});

test("Hidden Tesla recommendations cannot overlap existing traps", () => {
  const occupiedByTrap = occupancyFor({ defId: "trap", x: 26, y: 26 });
  assert.equal(occupiedByTrap.isFree(25, 25, 2), false);
});

test("adjacent footprints remain placeable and footprints stay inside the grid", () => {
  const occupied = occupancyFor({ defId: "tesla", x: 10, y: 10 });
  assert.equal(occupied.isFree(12, 10, 2), true);
  assert.equal(occupied.isFree(43, 43, 2), false);
});

test("partially off-grid existing footprints mark only cells inside the grid", () => {
  const occupied = createGridOccupancy(4, [{ x: 3, y: 3, size: 2 }]);
  assert.equal(occupied.isFree(3, 3, 1), false);
  assert.equal(occupied.isFree(2, 3, 1), true);
});

test("recommendation limits use configured in-game counts, including zero", () => {
  assert.equal(getPlacementLimit({ trap: 10 }, "trap", 4), 10);
  assert.equal(getPlacementLimit({ tesla: 0 }, "tesla", 5), 0);
  assert.equal(getPlacementLimit({}, "unknown", 3), 3);
});

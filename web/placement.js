(function (root) {
  function createGridOccupancy(gridSize, placements = [], sizeOf = placement => placement.size || 1) {
    const cells = new Uint8Array(gridSize * gridSize);
    const occupancy = {
      mark(x, y, size) {
        if (x >= 0 && y >= 0 && x + size <= gridSize && y + size <= gridSize) {
          for (let dy = 0; dy < size; dy++) {
            const start = (y + dy) * gridSize + x;
            cells.fill(1, start, start + size);
          }
          return;
        }
        for (let dy = 0; dy < size; dy++) {
          for (let dx = 0; dx < size; dx++) {
            const tileX = x + dx, tileY = y + dy;
            if (tileX >= 0 && tileY >= 0 && tileX < gridSize && tileY < gridSize) {
              cells[tileY * gridSize + tileX] = 1;
            }
          }
        }
      },
      isFree(x, y, size) {
        if (x < 0 || y < 0 || x + size > gridSize || y + size > gridSize) return false;
        for (let dy = 0; dy < size; dy++) {
          for (let dx = 0; dx < size; dx++) {
            if (cells[(y + dy) * gridSize + (x + dx)]) return false;
          }
        }
        return true;
      }
    };
    for (const placement of placements) {
      const size = sizeOf(placement);
      if (size > 0) occupancy.mark(placement.x, placement.y, size);
    }
    return occupancy;
  }

  function getPlacementLimit(maxCounts, defId, fallback) {
    const count = maxCounts?.[defId];
    return Number.isInteger(count) && count >= 0 ? count : fallback;
  }

  function withPlacementDefId(placements, defId) {
    return placements.map(placement => ({ ...placement, defId }));
  }

  const api = { createGridOccupancy, getPlacementLimit, withPlacementDefId };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  root.GridPlacement = api;
})(typeof window === "undefined" ? globalThis : window);

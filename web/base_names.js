(function (root, factory) {
  const baseNames = factory();
  if (typeof module === "object" && module.exports) module.exports = baseNames;
  root.BaseNames = baseNames;
})(globalThis, function () {
  function uniqueName(name, saves) {
    const existingNames = new Set(saves.map(save => save.name));
    if (!existingNames.has(name)) return name;

    let suffix = 1;
    while (existingNames.has(`${name}-${suffix}`)) suffix++;
    return `${name}-${suffix}`;
  }

  function upsert(saves, base) {
    const nextSaves = [...saves];
    const existing = nextSaves.findIndex(save => save.name === base.name);
    if (existing >= 0) nextSaves.splice(existing, 1);
    nextSaves.unshift(base);
    return nextSaves.slice(0, 20);
  }

  return { uniqueName, upsert };
});

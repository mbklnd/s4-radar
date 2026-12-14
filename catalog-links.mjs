// Old bookmarks resolve to the current player. No archived bundles are served.
const aliases = new Map([
  ["S4Kit-GLOW", "RIME-Harp2"], ["RIME-SpectralHarp", "RIME-Harp2"],
  ["S4Kit-LAMP", "KNOT-Orbit3"], ["KNOT-OrbitSynth", "KNOT-Orbit3"],
  ["KNOT-Orbit2", "KNOT-Orbit3"],
  ["JUNCTION-LiveDrums", "JunctionSix"], ["JUNCTION-Euclid", "JunctionSix"],
]);

export function currentStem(requested) {
  return aliases.get(requested) ?? requested;
}

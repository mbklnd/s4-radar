// Build a four-file, uncompressed ZIP locally. Payloads come from the verified
// JunctionSix release and our project template. Only numeric scene values vary.
const encode = text => new TextEncoder().encode(text);

function crc32(bytes) {
  let crc = -1;
  for (const octet of bytes) {
    crc ^= octet;
    for (let i = 0; i < 8; i++) crc = (crc >>> 1) ^ ((crc & 1) ? 0xedb88320 : 0);
  }
  return ~crc >>> 0;
}

function header(...fields) {
  // Each argument is a 16-bit field, or a one-element array for 32 bits.
  const bytes = new Uint8Array(fields.reduce((n, f) => n + (Array.isArray(f) ? 4 : 2), 0));
  const data = new DataView(bytes.buffer);
  let offset = 0;
  for (const f of fields) {
    if (Array.isArray(f)) { data.setUint32(offset, f[0], true); offset += 4; }
    else { data.setUint16(offset, f, true); offset += 2; }
  }
  return bytes;
}

function zip(entries) {
  const files = [], directory = [];
  let offset = 0, size = 0;
  for (const [path, bytes] of entries) {
    const name = encode(path);
    const common = [20, 0, 0, 0, 33, [crc32(bytes)], [bytes.length], [bytes.length], name.length, 0];
    const file = header([0x04034b50], ...common);
    const record = header([0x02014b50], 20, ...common, 0, 0, 0, [0], [offset]);
    files.push(file, name, bytes);
    directory.push(record, name);
    offset += file.length + name.length + bytes.length;
    size += record.length + name.length;
  }
  const end = header([0x06054b50], 0, 0, entries.length, entries.length, [size], [offset], 0);
  return new Blob([...files, ...directory, end], { type: "application/zip" });
}

// The previous browser used literal 0..16 hits and 0..15 rotations.
// Auto occupies index zero now, so old rests become Off and zero turns R0.
export function upgradePatterns(rows) {
  if (!Array.isArray(rows)) return null;
  return rows.map(row => {
    if (!Array.isArray(row?.values) || row.values[15] !== 0) return null;
    const values = row.values.map((v, i) => {
      if (i === 15) return 50;
      if (i < 6 || (i >= 8 && i < 14)) return v + 1;
      return v;
    });
    return { values, actions: row.actions };
  });
}

const pocketTurns = [0, 4, 2, 6, 3, 11];

export function rotatedIndex(row, index, movement) {
  if (movement === 0) return index;
  const turn = index === 0 ? pocketTurns[row] : index - 1;
  return 1 + ((turn + movement) % 16 + 16) % 16;
}

export function patternZip(template, files, patterns, selected) {
  const project = structuredClone(template);
  project.data.selected_scene = selected;
  const rows = Object.values(project.data.scenes);
  if (rows.length !== patterns.length || !rows[selected]) throw Error("Drum scene count changed. Reload the library.");
  rows.forEach(({ tracks }, i) => {
    const slot = tracks[0].material.user;
    const route = tracks[0].modulator_mappings?.material?.user?.param16?.[3];
    if (route?.mode !== 0 || route?.value !== .02 || tracks[0].modulator4.wave.rate.value !== 8) {
      throw Error("This template predates Decay. Reload Switchyard before exporting.");
    }
    patterns[i].values.forEach((v, j) => { slot["param" + (j + 1)].value = v; });
    patterns[i].actions.forEach((v, j) => { slot["action" + (j + 1)].value = j === 0 ? 0 : v; });
  });
  return zip([
    ["PROJECTS/JUNCTION PATTERNS.s4project/project.json", encode(JSON.stringify(project))],
    ...files.map(f => ["PLUGINS/JunctionSix.torsoplugin/" + f.name, f.bytes]),
  ]);
}

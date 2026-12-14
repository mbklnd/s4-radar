export const USER_MARKER = "__torso_experimental_mode__";

function require(condition, message) {
  if (!condition) throw new Error(message);
}

async function optional(method) {
  try {
    return await method();
  } catch (error) {
    if (error.name === "NotFoundError") return null;
    throw error;
  }
}

export async function checkDrive(root) {
  require(root?.kind === "directory", "Choose the S4 drive in the folder picker.");
  const folders = await Promise.all(
    ["PROJECTS", "SAMPLES"].map(name => optional(() => root.getDirectoryHandle(name))),
  );
  require(folders.every(Boolean), "Choose the drive root that contains PROJECTS and SAMPLES.");
  return root;
}

export async function hasUserMarker(root) {
  const marker = await optional(() => root.getFileHandle(USER_MARKER));
  if (!marker) return false;
  require((await marker.getFile()).size === 0,
    "The existing USER file is not empty. Back it up and check it before setup.");
  return true;
}

export async function checksum(bytes) {
  const digest = await crypto.subtle.digest("SHA-256", bytes);
  return Array.from(new Uint8Array(digest), byte => byte.toString(16).padStart(2, "0")).join("");
}

function checkBundleNames(stem, names) {
  require(/^[A-Za-z0-9][A-Za-z0-9_-]{0,47}$/.test(stem), "Invalid plug-in folder name.");
  const allowed = new Set(["metadata.json", stem + ".pd", stem + ".glsl"]);
  const unique = new Set(names);
  require(
    names.length === unique.size && unique.has("metadata.json") && unique.has(stem + ".pd") &&
      names.every(name => allowed.has(name)),
    "Choose a Pd bundle with metadata.json, a matching .pd patch and an optional matching .glsl file.",
  );
}

function readMetadata(stem, files) {
  const text = name => new TextDecoder().decode(files.find(file => file.name === name).bytes);
  let metadata;
  try {
    metadata = JSON.parse(text("metadata.json"));
  } catch {
    throw new Error("metadata.json must contain valid JSON.");
  }
  require(metadata?.main_plugin_file === stem + ".pd" && text(stem + ".pd").startsWith("#N canvas "),
    "The metadata must name the matching .pd file, and the file must be a Pd patch.");
  require(files.every(file => file.size > 0), "The bundle contains an empty file.");
  return metadata;
}

export async function fetchBundleFiles(entry, fetchFile = fetch) {
  checkBundleNames(entry.stem, entry.files.map(file => file.name));
  require(entry.files.every(file => /^[0-9a-f]{64}$/.test(file.sha256) &&
    Number.isSafeInteger(file.size) && file.size > 0), "The catalogue entry has invalid file checksums or sizes.");
  const files = await Promise.all(entry.files.map(async file => {
    const path = "./packs/" + entry.stem + ".torsoplugin/" + file.name;
    const response = await fetchFile(new URL(path, import.meta.url));
    require(response.ok, "Could not download " + file.name + ". Try again.");
    const bytes = new Uint8Array(await response.arrayBuffer());
    require(bytes.length === file.size && await checksum(bytes) === file.sha256,
      "The downloaded bundle differs from the catalogue. Reload and try again.");
    return { ...file, bytes };
  }));
  readMetadata(entry.stem, files);
  return files;
}

export async function readLocalBundle(selection) {
  const picked = Array.from(selection, file => ({ file, path: file.webkitRelativePath.split("/") }));
  const folder = picked[0]?.path[0] ?? "";
  require(folder.endsWith(".torsoplugin") && picked.every(item => item.path[0] === folder),
    "Choose one .torsoplugin folder from stage/PLUGINS.");
  const stem = folder.slice(0, -".torsoplugin".length);
  const visible = picked.filter(item => !item.path[1]?.startsWith("."));
  require(visible.every(({ file, path }) => path.length === 2 && path[1] === file.name),
    "The plug-in files should be directly inside the .torsoplugin folder.");
  checkBundleNames(stem, visible.map(({ file }) => file.name));
  const files = await Promise.all(visible.map(async ({ file }) => {
    const bytes = new Uint8Array(await file.arrayBuffer());
    return { name: file.name, size: bytes.length, sha256: await checksum(bytes), bytes };
  }));
  const metadata = readMetadata(stem, files);
  const title = typeof metadata.name === "string" ? metadata.name.trim() || stem : stem;
  return { entry: { stem, title }, files };
}

async function currentBundle(root, stem, files) {
  const plugins = await optional(() => root.getDirectoryHandle("PLUGINS"));
  const bundle = await optional(() => plugins?.getDirectoryHandle(stem + ".torsoplugin"));
  if (!bundle) return "new";
  for (const expected of files) {
    const handle = await optional(() => bundle.getFileHandle(expected.name));
    if (!handle) return "conflict";
    const diskFile = await handle.getFile();
    if (diskFile.size !== expected.size || await checksum(await diskFile.arrayBuffer()) !== expected.sha256) {
      return "conflict";
    }
  }
  return "installed";
}

async function reviewFiles(root, entry, files) {
  const [state, userEnabled] = await Promise.all([
    currentBundle(root, entry.stem, files),
    hasUserMarker(root),
  ]);
  return { root, entry, files, state, userEnabled };
}

export async function reviewInstall(root, entry, fetchFile = fetch) {
  await checkDrive(root);
  return reviewFiles(root, entry, await fetchBundleFiles(entry, fetchFile));
}

export async function reviewLocalInstall(root, bundle) {
  await checkDrive(root);
  return reviewFiles(root, bundle.entry, bundle.files);
}

async function copyNewFile(folder, name, bytes, changes) {
  require(!await optional(() => folder.getFileHandle(name)), name + " was added during this install.");
  const handle = await folder.getFileHandle(name, { create: true });
  changes.push({ folder, name, handle });
  const writer = await handle.createWritable();
  try {
    await writer.write(bytes);
    await writer.close();
  } catch (error) {
    await writer.abort().catch(() => {});
    throw error;
  }
  const saved = await handle.getFile();
  require(saved.size === bytes.length && await checksum(await saved.arrayBuffer()) === await checksum(bytes),
    "Read-back verification failed for " + name + ".");
}

async function createFolder(folder, name, changes) {
  require(!await optional(() => folder.getDirectoryHandle(name)), name + " appeared during this install.");
  const handle = await folder.getDirectoryHandle(name, { create: true });
  changes.push({ folder, name, handle });
  return handle;
}

async function rollBack(changes) {
  const pending = [];
  for (const { folder, name, handle } of changes.reverse()) {
    const getEntry = () => handle.kind === "file" ? folder.getFileHandle(name) : folder.getDirectoryHandle(name);
    try {
      const current = await optional(getEntry);
      if (current && await current.isSameEntry(handle)) await folder.removeEntry(name);
    } catch {
      pending.push(name);
    }
  }
  return pending;
}

export async function installReviewed(plan, enableUser) {
  const { root, entry, files } = plan;
  await checkDrive(root);
  require(plan.state !== "conflict", "A different copy is already on the drive. See the USB backup guide.");
  require(await currentBundle(root, entry.stem, files) === plan.state,
    "The drive changed since you reviewed it. Open the install preview again.");
  const enabledBefore = await hasUserMarker(root);
  require(enabledBefore === plan.userEnabled, "The USER file changed. Review the drive again.");
  const changes = [];
  try {
    if (plan.state === "new") {
      const plugins = await optional(() => root.getDirectoryHandle("PLUGINS")) ||
        await createFolder(root, "PLUGINS", changes);
      const bundle = await createFolder(plugins, entry.stem + ".torsoplugin", changes);
      for (const file of files) await copyNewFile(bundle, file.name, file.bytes, changes);
    }
    const active = await hasUserMarker(root);
    require(active === plan.userEnabled, "The USER file changed during the copy.");
    if (enableUser && !active) await copyNewFile(root, USER_MARKER, new Uint8Array(), changes);
    return { copied: plan.state === "new" ? files.length : 0, userEnabled: active || enableUser };
  } catch (error) {
    const pending = await rollBack(changes);
    const suffix = pending.length
      ? " Check these paths before trying again: " + pending.join(", ") + "."
      : " The files created by this attempt were rolled back.";
    throw new Error(error.message + suffix, { cause: error });
  }
}

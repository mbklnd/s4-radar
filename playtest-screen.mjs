const header = "#version 300 es\nprecision highp float;\nprecision highp int;\n";
const vertex = `
out vec2 uv;
void main() {
  uv = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2);
  gl_Position = vec4(uv * 2.0 - 1.0, 0.0, 1.0);
}`;

function compile(gl, kind, source) {
  const shader = gl.createShader(kind);
  gl.shaderSource(shader, header + source);
  gl.compileShader(shader);
  if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) {
    const message = gl.getShaderInfoLog(shader);
    gl.deleteShader(shader);
    throw new Error(message || "The USER shader did not compile.");
  }
  return shader;
}

export function createScreen(canvas, source) {
  const gl = canvas.getContext("webgl2", { alpha: false, antialias: false });
  if (!gl) throw new Error("WebGL 2 is unavailable.");
  const screen = gl.createProgram();
  const vs = compile(gl, gl.VERTEX_SHADER, vertex);
  // GLSL ES reserves "sample" even when it appears as a variable in desktop shaders.
  const fs = compile(gl, gl.FRAGMENT_SHADER, source.replace(/\bsample\b/g, "userSample"));
  gl.attachShader(screen, vs);
  gl.attachShader(screen, fs);
  gl.linkProgram(screen);
  gl.deleteShader(vs);
  gl.deleteShader(fs);
  if (!gl.getProgramParameter(screen, gl.LINK_STATUS)) {
    const message = gl.getProgramInfoLog(screen);
    gl.deleteProgram(screen);
    throw new Error(message || "The USER shader did not link.");
  }
  gl.useProgram(screen);
  gl.viewport(0, 0, canvas.width, canvas.height);
  gl.uniform2f(gl.getUniformLocation(screen, "resolution"), canvas.width, canvas.height);
  const fields = ["time", "amplitude", "energy"].map(name => gl.getUniformLocation(screen, name));
  const knobs = Array.from({ length: 16 }, (_, index) => gl.getUniformLocation(screen, "param" + (index + 1)));
  return (seconds, peak, rms, values) => {
    gl.uniform1f(fields[0], seconds);
    gl.uniform1f(fields[1], peak);
    gl.uniform1f(fields[2], rms);
    for (const [index, value] of values.entries()) gl.uniform1f(knobs[index], value);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  };
}

// Show the actual instrument shader on the catalogue, without starting audio.
export async function animateKnot(canvas, entry) {
  const { fetchBundleFiles } = await import("./installer.mjs");
  const files = await fetchBundleFiles(entry);
  const shader = files.find(file => file.name.endsWith(".glsl"));
  const draw = createScreen(canvas, new TextDecoder().decode(shader.bytes));
  const still = canvas.previousElementSibling;
  const knobs = Float32Array.from(entry.presets[0].values);
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");
  let visible = false, pointer, frame, last = 0;
  canvas.addEventListener("pointermove", event => {
    pointer = [100 * event.offsetX / canvas.clientWidth, 100 * (1 - event.offsetY / canvas.clientHeight)];
  });
  canvas.addEventListener("pointerleave", () => { pointer = null; });
  function render(time) {
    if (time - last >= 1000 / 20) {
      const t = time * .001;
      const [fold, twist] = pointer ?? [56 + 22 * Math.sin(t * .63), 50 + 29 * Math.cos(t * .49)];
      knobs[1] += (fold - knobs[1]) * .16;
      knobs[2] += (twist - knobs[2]) * .16;
      canvas.hidden = false;
      still.hidden = true;
      draw(t, 0, 0, knobs);
      last = time;
    }
    frame = requestAnimationFrame(render);
  }
  function update() {
    cancelAnimationFrame(frame);
    if (visible && !reduced.matches) frame = requestAnimationFrame(render);
    else {
      canvas.hidden = true;
      still.hidden = false;
    }
  }
  reduced.addEventListener("change", update);
  new IntersectionObserver(([entry]) => {
    visible = entry.isIntersecting;
    update();
  }).observe(canvas.parentElement);
}

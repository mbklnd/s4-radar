const workletURL = new URL("./runtime/libpd-stereo.js", import.meta.url);
const patchError = /error:|couldn't create|connection failed|syntax error|stack overflow|no method for/i;

export async function openPdPatch(context, name, patch, onError) {
  await context.audioWorklet.addModule(workletURL);
  const node = new AudioWorkletNode(context, "libpd", {
    numberOfInputs: 1,
    numberOfOutputs: 1,
    outputChannelCount: [2],
    channelCount: 2,
    channelCountMode: "explicit",
    channelInterpretation: "speakers",
  });
  try {
    await new Promise((resolve, reject) => {
      const timer = setTimeout(() => reject(new Error("The Pure Data engine took too long to load.")), 12000);
      const finish = error => {
        clearTimeout(timer);
        if (error) reject(error);
        else resolve();
      };
      const sendPatch = () => node.port.postMessage({
        type: "load", openPath: name, files: [{ path: name, content: patch }],
      });
      node.port.onmessage = ({ data }) => {
        if (data.type === "ready") sendPatch();
        if (data.type === "error" || (data.type === "print" && patchError.test(data.text))) {
          finish(new Error(data.message || data.text));
        }
        if (data.type === "patch-opened") {
          finish(data.ok ? undefined : new Error("The Pure Data patch could not open."));
        }
      };
      node.onprocessorerror = () => finish(new Error("The browser could not run the Pure Data audio engine."));
    });
  } catch (error) {
    node.port.close();
    throw error;
  }
  node.port.onmessage = ({ data }) => {
    if (data.type === "error" || (data.type === "print" && patchError.test(data.text))) {
      onError?.(new Error(data.message || data.text));
    }
  };
  node.onprocessorerror = () => onError?.(new Error("The Pure Data audio engine stopped."));
  return node;
}

export async function makeAudioHost(context, name, patch, onError) {
  const node = await openPdPatch(context, name, patch, onError);
  const meter = context.createAnalyser();
  meter.fftSize = 1024;
  const samples = new Float32Array(meter.fftSize);
  const monitor = context.createGain();
  monitor.gain.value = 0.5;
  node.connect(meter).connect(monitor).connect(context.destination);
  const clips = new Map();
  let playing = null;

  function stopLoop() {
    if (!playing) return;
    const { source, gate } = playing;
    playing = null;
    const time = context.currentTime;
    gate.gain.cancelScheduledValues(time);
    gate.gain.setTargetAtTime(0, time, 0.005);
    source.stop(time + 0.028);
  }

  function playLoop(buffer) {
    stopLoop();
    const source = context.createBufferSource();
    const gate = context.createGain();
    source.buffer = buffer;
    source.loop = true;
    source.onended = () => { source.disconnect(); gate.disconnect(); };
    source.connect(gate).connect(node);
    const time = context.currentTime;
    gate.gain.setValueAtTime(0, time);
    gate.gain.linearRampToValueAtTime(1, time + 0.018);
    playing = { source, gate };
    source.start(time);
  }

  function loadClip(url) {
    if (!clips.has(url)) {
      clips.set(url, fetch(url).then(response => {
        if (!response.ok) throw new Error("The selected loop could not load.");
        return response.arrayBuffer();
      }).then(bytes => context.decodeAudioData(bytes)).catch(error => {
        clips.delete(url);
        throw error;
      }));
    }
    return clips.get(url);
  }

  // Play a clip once into the plug-in input and to the speakers.
  function playOnce(buffer, portion = 1) {
    const source = context.createBufferSource();
    const heard = context.createGain();
    heard.gain.value = 0.8;
    source.buffer = buffer;
    source.onended = () => { source.disconnect(); heard.disconnect(); };
    source.connect(node);
    source.connect(heard).connect(monitor);
    source.start();
    return { done: new Promise(resolve => setTimeout(resolve, buffer.duration * portion * 1000)) };
  }

  // Feed the microphone to the plug-in input only, to avoid feedback.
  async function microphone(seconds) {
    if (!navigator.mediaDevices?.getUserMedia) throw new Error("This browser cannot open the microphone.");
    const stream = await navigator.mediaDevices.getUserMedia({
      audio: { echoCancellation: false, noiseSuppression: false, autoGainControl: false },
    });
    const input = context.createMediaStreamSource(stream);
    input.connect(node);
    return { done: new Promise(resolve => setTimeout(() => {
      input.disconnect();
      for (const track of stream.getTracks()) track.stop();
      resolve();
    }, seconds * 1000)) };
  }

  const send = message => node.port.postMessage(message);
  const list = (receiver, values) => send({ type: "list", receiver, values });
  const floatListeners = new Map();
  node.port.addEventListener("message", ({ data }) => {
    if (data.type === "recv-float") floatListeners.get(data.receiver)?.(data.value);
  });
  return {
    context, loadClip, playLoop, stopLoop, playOnce, microphone,
    parameter: (label, value) => list(label + "_values", [value, value]),
    action: (receiver, value) => send({ type: "float", receiver, value }),
    transport: running => list("_playhead", ["playing", Number(running)]),
    watchFloat(receiver, listener) {
      floatListeners.set(receiver, listener);
      send({ type: "bind", receiver });
    },
    // Pure Data delivers these three values to [notein] for an incoming note.
    note: (pitch, velocity, channel = 1) => list("#notein", [pitch, velocity, channel]),
    monitor: value => monitor.gain.setTargetAtTime(value, context.currentTime, 0.025),
    levels() {
      meter.getFloatTimeDomainData(samples);
      let peak = 0;
      let square = 0;
      for (const sample of samples) {
        peak = Math.max(peak, Math.abs(sample));
        square += sample * sample;
      }
      return [Math.min(1, peak), Math.min(1, Math.sqrt(square / samples.length))];
    },
  };
}

function makeShipAudio() {
  const MASTER_GAIN = 0.14;
  let ctx = null;
  let master = null;
  let sink = null;
  let bus = null;
  let enabled = false;
  let opToken = 0;
  const active = new Set();

  function getAudioContextCtor() {
    const g = typeof globalThis !== 'undefined' ? globalThis : typeof window !== 'undefined' ? window : null;
    return g ? (g.AudioContext || g.webkitAudioContext || null) : null;
  }

  function isVisible() {
    if (typeof document === 'undefined') return true;
    return !document.hidden && (!document.visibilityState || document.visibilityState === 'visible');
  }

  function ensureGraph() {
    const Ctor = getAudioContextCtor();
    if (!Ctor) return false;
    if (!ctx || ctx.state === 'closed') {
      ctx = new Ctor();
      master = ctx.createGain();
      master.gain.value = MASTER_GAIN;
      master.connect(ctx.destination);
      if (typeof ctx.createDynamicsCompressor === 'function') {
        const limiter = ctx.createDynamicsCompressor();
        limiter.threshold.value = -18;
        limiter.knee.value = 12;
        limiter.ratio.value = 12;
        limiter.attack.value = 0.003;
        limiter.release.value = 0.12;
        limiter.connect(master);
        sink = limiter;
      } else {
        sink = master;
      }
      bus = null;
    }
    if (!bus) {
      bus = ctx.createGain();
      bus.gain.value = 1;
      bus.connect(sink);
    }
    return true;
  }

  function sineEnv(peak, skew) {
    const n = 48;
    const curve = new Float32Array(n);
    for (let i = 1; i < n - 1; i++) {
      const u = i / (n - 1);
      curve[i] = peak * Math.sin(Math.PI * Math.pow(u, skew));
    }
    return curve;
  }

  function tone(freq, offset, dur, peak, skew) {
    if (!ctx || !bus || dur <= 0) return;
    const start = ctx.currentTime + 0.005 + offset;
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.type = 'sine';
    osc.frequency.value = freq;
    gain.gain.value = 0;
    gain.gain.setValueCurveAtTime(sineEnv(peak, skew), start, dur);
    osc.connect(gain);
    gain.connect(bus);

    const voice = { osc, gain, start };
    active.add(voice);
    osc.onended = () => {
      active.delete(voice);
      try {
        osc.disconnect();
        gain.disconnect();
      } catch (_) {}
    };
    osc.start(start);
    osc.stop(start + dur + 0.005);
  }

  async function enable() {
    const token = ++opToken;
    try {
      if (!ensureGraph()) return false;
      if (ctx.state === 'suspended') {
        await ctx.resume();
      }
      if (token !== opToken || !ctx || ctx.state !== 'running') {
        return false;
      }
      master.gain.setValueAtTime(MASTER_GAIN, ctx.currentTime);
      enabled = true;
      return true;
    } catch (_) {
      enabled = false;
      return false;
    }
  }

  function mute() {
    opToken++;
    enabled = false;
    const oldBus = bus;
    bus = null;
    const voices = Array.from(active);
    active.clear();

    if (!ctx) return;
    const running = ctx.state === 'running';
    const now = ctx.currentTime;
    let pending = 0;

    for (const v of voices) {
      if (!running || v.start > now) {
        v.osc.onended = null;
        try { v.osc.stop(); } catch (_) {}
        try {
          v.osc.disconnect();
          v.gain.disconnect();
        } catch (_) {}
      } else {
        pending++;
        v.osc.onended = () => {
          try {
            v.osc.disconnect();
            v.gain.disconnect();
          } catch (_) {}
          if (--pending === 0 && oldBus) {
            try { oldBus.disconnect(); } catch (_) {}
          }
        };
        try {
          v.osc.stop(now + 0.012);
        } catch (_) {
          pending--;
          v.osc.onended = null;
          try {
            v.osc.disconnect();
            v.gain.disconnect();
          } catch (_) {}
        }
      }
    }

    if (oldBus) {
      if (pending > 0 && running) {
        try {
          oldBus.gain.cancelScheduledValues(now);
          oldBus.gain.setValueAtTime(oldBus.gain.value, now);
          oldBus.gain.linearRampToValueAtTime(0, now + 0.01);
        } catch (_) {}
      } else {
        try { oldBus.disconnect(); } catch (_) {}
      }
    }
  }

  function cue(type) {
    if (!enabled || !ctx || ctx.state !== 'running' || !isVisible()) return;
    try {
      if (!bus) ensureGraph();
      if (type === 'sonar') {
        tone(1040, 0, 0.24, 0.62, 0.35);
        tone(1032, 0.22, 0.28, 0.24, 0.38);
        tone(1024, 0.44, 0.26, 0.09, 0.42);
      } else if (type === 'critical') {
        tone(760, 0, 0.1, 0.68, 0.5);
        tone(760, 0.15, 0.12, 0.74, 0.5);
      } else if (type === 'done') {
        tone(480, 0, 0.26, 0.38, 0.45);
        tone(600, 0.09, 0.34, 0.3, 0.42);
      }
    } catch (_) {}
  }

  return { enable, mute, cue };
}

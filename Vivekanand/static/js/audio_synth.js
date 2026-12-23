/**
 * Web Audio API Synthesizer for Background Ambience & Reel Sound FX.
 * Generates cinematic drones, bass drops, singing bowl chimes, and energetic sweeps
 * purely via browser Web Audio API (zero external mp3 file dependencies!).
 */

class ReelAudioEngine {
  constructor() {
    this.ctx = null;
    this.bgmOscillator = null;
    this.bgmGain = null;
    this.isBgmPlaying = false;
    this.bgmVolume = 0.12;
    this.bgmInterval = null;
  }

  init() {
    if (!this.ctx) {
      const AudioContext = window.AudioContext || window.webkitAudioContext;
      this.ctx = new AudioContext();
    }
    if (this.ctx.state === 'suspended') {
      this.ctx.resume();
    }
  }

  // Play Sound Effects based on scene type
  playSfx(type) {
    this.init();
    const now = this.ctx.currentTime;

    switch (type) {
      case 'bass_drop': {
        // Deep bass drop swoosh (Hook 0-4s)
        const osc = this.ctx.createOscillator();
        const gain = this.ctx.createGain();
        osc.type = 'sine';
        osc.frequency.setValueAtTime(140, now);
        osc.frequency.exponentialRampToValueAtTime(35, now + 0.6);
        gain.gain.setValueAtTime(0.4, now);
        gain.gain.exponentialRampToValueAtTime(0.001, now + 0.6);
        osc.connect(gain);
        gain.connect(this.ctx.destination);
        osc.start(now);
        osc.stop(now + 0.6);
        break;
      }

      case 'tension_tick': {
        // Ticking tension (Modern story 5-15s)
        const osc = this.ctx.createOscillator();
        const gain = this.ctx.createGain();
        osc.type = 'triangle';
        osc.frequency.setValueAtTime(800, now);
        gain.gain.setValueAtTime(0.08, now);
        gain.gain.exponentialRampToValueAtTime(0.001, now + 0.05);
        osc.connect(gain);
        gain.connect(this.ctx.destination);
        osc.start(now);
        osc.stop(now + 0.05);
        break;
      }

      case 'singing_bowl': {
        // Resonant Tibetan Singing Bowl / Chime for Swami Vivekananda's authentic teaching
        [261.63, 523.25, 784.88].forEach((freq, i) => {
          const osc = this.ctx.createOscillator();
          const gain = this.ctx.createGain();
          osc.type = 'sine';
          osc.frequency.setValueAtTime(freq, now);
          const peak = 0.15 / (i + 1);
          gain.gain.setValueAtTime(0.001, now);
          gain.gain.linearRampToValueAtTime(peak, now + 0.1);
          gain.gain.exponentialRampToValueAtTime(0.0001, now + 3.0);
          osc.connect(gain);
          gain.connect(this.ctx.destination);
          osc.start(now);
          osc.stop(now + 3.0);
        });
        break;
      }

      case 'action_sweep': {
        // Energetic rising synth sweep for Micro-Action
        const osc = this.ctx.createOscillator();
        const gain = this.ctx.createGain();
        osc.type = 'sawtooth';
        osc.frequency.setValueAtTime(220, now);
        osc.frequency.exponentialRampToValueAtTime(660, now + 0.4);
        gain.gain.setValueAtTime(0.15, now);
        gain.gain.exponentialRampToValueAtTime(0.01, now + 0.5);
        osc.connect(gain);
        gain.connect(this.ctx.destination);
        osc.start(now);
        osc.stop(now + 0.5);
        break;
      }

      case 'outro_chord': {
        // Harmonic warm triad chord
        [220, 277.18, 329.63, 440].forEach(freq => {
          const osc = this.ctx.createOscillator();
          const gain = this.ctx.createGain();
          osc.type = 'sine';
          osc.frequency.setValueAtTime(freq, now);
          gain.gain.setValueAtTime(0.08, now);
          gain.gain.exponentialRampToValueAtTime(0.0001, now + 2.0);
          osc.connect(gain);
          gain.connect(this.ctx.destination);
          osc.start(now);
          osc.stop(now + 2.0);
        });
        break;
      }
    }
  }

  // Generative Inspiring Ambient BGM Score
  startBgm() {
    this.init();
    if (this.isBgmPlaying) return;
    this.isBgmPlaying = true;

    // Ambient chords progression: C minor / Ab major meditative drone
    const chordNotes = [
      [130.81, 196.00, 246.94], // C, G, B
      [174.61, 220.00, 261.63], // F, A, C
      [110.00, 164.81, 220.00], // A, E, A
      [146.83, 196.00, 246.94]  // D, G, B
    ];
    let chordIdx = 0;

    const playChord = () => {
      if (!this.isBgmPlaying) return;
      const now = this.ctx.currentTime;
      const notes = chordNotes[chordIdx % chordNotes.length];
      chordIdx++;

      notes.forEach((freq, idx) => {
        const osc = this.ctx.createOscillator();
        const gain = this.ctx.createGain();
        osc.type = 'sine';
        osc.frequency.setValueAtTime(freq, now);
        
        // Gentle swell
        gain.gain.setValueAtTime(0.001, now);
        gain.gain.linearRampToValueAtTime(this.bgmVolume / (idx + 1), now + 1.2);
        gain.gain.exponentialRampToValueAtTime(0.0001, now + 4.5);

        osc.connect(gain);
        gain.connect(this.ctx.destination);
        osc.start(now);
        osc.stop(now + 4.6);
      });
    };

    playChord();
    this.bgmInterval = setInterval(playChord, 4200);
  }

  stopBgm() {
    this.isBgmPlaying = false;
    if (this.bgmInterval) {
      clearInterval(this.bgmInterval);
      this.bgmInterval = null;
    }
  }

  toggleBgm() {
    if (this.isBgmPlaying) {
      this.stopBgm();
      return false;
    } else {
      this.startBgm();
      return true;
    }
  }
}

window.reelAudio = new ReelAudioEngine();

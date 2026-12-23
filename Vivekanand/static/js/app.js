/**
 * VivekReels Studio: Core Application Controller
 * Connects UI controls, 9:16 smartphone player simulator, audio synthesis,
 * guardrail verification, and export tools.
 */

let allTeachings = [];
let currentReelData = null;
let isPlaying = false;
let playbackTimer = null;
let currentTime = 0.0;
let isSpeechEnabled = true;
let currentUtterance = null;
let lastTriggeredScene = -1;

// Preset modern situations
const PRESET_SITUATIONS = {
  stage_fright: "Rohan standing outside the auditorium with cold sweat, hands trembling before his class presentation, wishing he could fake sickness and leave.",
  procrastination: "Priya staring at 20 open browser tabs, switching between Instagram Reels, Discord, and notes, completely overwhelmed by digital brain fog.",
  impostor: "Arjun receiving a job rejection email, doom-scrolling LinkedIn achievements of friends, convinced that he's naturally weak and incapable.",
  victim_mindset: "Karan spending hours complaining that his college is useless, professors don't care, and bad luck is the reason he hasn't started his project.",
  burnout: "Vikram sitting hunched over a laptop for 11 hours straight, exhausted, drinking energy drinks, suffering from intense mental fatigue."
};

document.addEventListener('DOMContentLoaded', async () => {
  initClock();
  initModals();
  initPresetChips();
  initCustomQuoteToggle();
  initAudioToggles();
  initPlayerControls();
  initExportTools();
  
  await loadTeachings();
  await triggerGenerateReel(); // Generate default initial reel
});

// Update the status clock in the phone mockup
function initClock() {
  const clockEl = document.getElementById('mockPhoneClock');
  const update = () => {
    const d = new Date();
    clockEl.textContent = d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  };
  update();
  setInterval(update, 30000);
}

// Load verified canonical teachings from backend
async function loadTeachings() {
  try {
    const res = await fetch('/api/teachings');
    const data = await res.json();
    if (data.status === 'success') {
      allTeachings = data.teachings;
      populateTeachingDropdown();
    }
  } catch (err) {
    console.error('Failed to load teachings:', err);
  }
}

function populateTeachingDropdown() {
  const select = document.getElementById('teachingSelect');
  select.innerHTML = '';

  allTeachings.forEach(t => {
    const opt = document.createElement('option');
    opt.value = t.id;
    opt.textContent = `[${t.theme}] ${t.title}`;
    select.appendChild(opt);
  });

  select.addEventListener('change', () => {
    const selected = allTeachings.find(t => t.id === select.value);
    if (selected) {
      updateCitationBox(selected);
      document.getElementById('modernSituationInput').value = selected.default_modern_situation;
    }
  });

  if (allTeachings.length > 0) {
    updateCitationBox(allTeachings[0]);
    document.getElementById('modernSituationInput').value = allTeachings[0].default_modern_situation;
  }
}

function updateCitationBox(teaching) {
  document.getElementById('citationBadge').textContent = teaching.authenticity_status || 'VERIFIED CANONICAL TEXT';
  document.getElementById('citationQuotePreview').textContent = `“${teaching.quote}”`;
  document.getElementById('citationSource').innerHTML = `<strong>Source:</strong> ${teaching.source}`;
  document.getElementById('citationTheme').textContent = teaching.theme;
}

// Preset scenario chips
function initPresetChips() {
  const chips = document.querySelectorAll('.preset-chip');
  chips.forEach(chip => {
    chip.addEventListener('click', () => {
      chips.forEach(c => c.classList.remove('active'));
      chip.classList.add('active');
      const presetKey = chip.getAttribute('data-preset');
      if (PRESET_SITUATIONS[presetKey]) {
        document.getElementById('modernSituationInput').value = PRESET_SITUATIONS[presetKey];
      }
    });
  });
}

// Custom Quote toggle & verification
function initCustomQuoteToggle() {
  const btnToggle = document.getElementById('btnToggleCustomQuote');
  const fields = document.getElementById('customQuoteFields');
  const btnVerify = document.getElementById('btnVerifyCustomQuote');
  const feedback = document.getElementById('customVerificationFeedback');

  btnToggle.addEventListener('click', () => {
    fields.style.display = fields.style.display === 'none' ? 'block' : 'none';
  });

  btnVerify.addEventListener('click', async () => {
    const quote = document.getElementById('customQuoteInput').value.trim();
    if (!quote) return;

    feedback.style.display = 'block';
    feedback.textContent = 'Verifying quotation against Complete Works of Swami Vivekananda...';

    try {
      const res = await fetch('/api/verify_quote', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ quote })
      });
      const data = await res.json();
      const v = data.verification;

      if (v.status === 'VERIFIED_CANONICAL') {
        feedback.className = 'verification-feedback verified';
        feedback.innerHTML = `<strong>${v.badge}</strong><br>Found canonical match: ${v.source} (${v.volume_page})`;
      } else if (v.status === 'MISATTRIBUTION_WARNING') {
        feedback.className = 'verification-feedback warning';
        feedback.innerHTML = `<strong>${v.badge}</strong><br>${v.message}<br><em>Recommended canonical text:</em> ${v.suggested_alternative}`;
      } else {
        feedback.className = 'verification-feedback warning';
        feedback.innerHTML = `<strong>${v.badge}</strong><br>${v.message}`;
      }
    } catch (err) {
      feedback.textContent = 'Verification error. Please check server connection.';
    }
  });
}

// Generate Reel Button Action
document.getElementById('btnGenerateReel').addEventListener('click', () => {
  triggerGenerateReel();
});

async function triggerGenerateReel() {
  const btn = document.getElementById('btnGenerateReel');
  const originalHtml = btn.innerHTML;
  btn.innerHTML = '<span>⏳ Generating Verified 9:16 Script...</span>';
  btn.disabled = true;

  const teachingId = document.getElementById('teachingSelect').value;
  const durationSec = parseInt(document.getElementById('durationSelect').value);
  const language = document.getElementById('languageSelect').value;
  const tone = document.getElementById('toneSelect').value;
  const persona = document.getElementById('personaSelect').value;
  const customSituation = document.getElementById('modernSituationInput').value.trim();
  
  // Custom quote if visible & filled
  let customQuote = null;
  let customSource = null;
  const customFields = document.getElementById('customQuoteFields');
  if (customFields.style.display !== 'none') {
    const cq = document.getElementById('customQuoteInput').value.trim();
    if (cq) {
      customQuote = cq;
      customSource = document.getElementById('customSourceInput').value.trim();
    }
  }

  const apiKey = localStorage.getItem('gemini_api_key') || null;

  try {
    const res = await fetch('/api/generate_reel', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        teaching_id: customQuote ? 'custom' : teachingId,
        duration_sec: durationSec,
        language: language,
        tone: tone,
        persona: persona,
        custom_situation: customSituation,
        custom_quote: customQuote,
        custom_source: customSource,
        api_key: apiKey
      })
    });

    const data = await res.json();
    if (data.status === 'success') {
      currentReelData = data;
      window.currentReelData = data;
      renderReelToStudio(data);
    }
  } catch (err) {
    console.error('Error generating reel:', err);
    alert('Failed to generate reel script. Please check console.');
  } finally {
    btn.innerHTML = originalHtml;
    btn.disabled = false;
  }
}

// Render generated reel package to UI
function renderReelToStudio(reel) {
  // Update Header title
  document.getElementById('reelTitleDisplay').textContent = `${reel.teaching_title} • ${reel.target_duration_sec}s Reel (${reel.language_name})`;
  document.getElementById('timingBadge').textContent = `${reel.scenes.length} Scenes • ${reel.target_duration_sec}s • ~${reel.estimated_wpm} WPM`;

  // Reset player bounds
  const slider = document.getElementById('timelineScrubber');
  slider.max = reel.target_duration_sec;
  slider.value = 0;
  currentTime = 0;
  pausePlayback();
  updateTimeDisplays(0, reel.target_duration_sec);

  // Render Scene Markers on Scrubber
  renderScrubberMarkers(reel.scenes, reel.target_duration_sec);

  // Render Beat-by-Beat Cards on Right
  renderSceneCards(reel.scenes);

  // Set initial scene 1 display
  syncSceneToTime(0.0);
}

function renderScrubberMarkers(scenes, totalDuration) {
  const container = document.getElementById('sceneMarkersContainer');
  container.innerHTML = '';
  scenes.forEach(s => {
    const pct = (s.start_time / totalDuration) * 100;
    const marker = document.createElement('div');
    marker.style.position = 'absolute';
    marker.style.left = `${pct}%`;
    marker.style.top = '0';
    marker.style.width = '2px';
    marker.style.height = '100%';
    marker.style.background = s.is_authentic_quote ? 'var(--accent-saffron)' : 'rgba(255,255,255,0.3)';
    container.appendChild(marker);
  });
}

function renderSceneCards(scenes) {
  const container = document.getElementById('scenesList');
  container.innerHTML = '';

  scenes.forEach(s => {
    const card = document.createElement('div');
    card.className = `scene-card ${s.is_authentic_quote ? 'quote-scene' : ''} ${s.scene_number === 4 ? 'action-scene' : ''}`;
    card.id = `sceneCard-${s.scene_number}`;

    card.innerHTML = `
      <div class="scene-header-row">
        <div class="scene-title-badge">
          <span class="scene-badge-pill">S${s.scene_number}</span>
          <span>${s.scene_title}</span>
        </div>
        <span class="scene-time-pill">${s.timing}</span>
      </div>

      <div class="scene-spoken-box">
        <div class="spoken-label">Voiceover (${s.is_authentic_quote ? 'Verified Historical Quote' : 'Spoken Script'})</div>
        <div class="spoken-text">${s.spoken_narration}</div>
      </div>

      <div class="scene-meta-grid">
        <div class="meta-field">
          <strong>Visual Direction:</strong> ${s.visual_direction}
        </div>
        <div class="meta-field">
          <strong>Audio & SFX:</strong> ${s.sfx_audio}
        </div>
      </div>

      <div class="ai-prompt-box">
        <span>Prompt: ${s.ai_image_prompt.substring(0, 75)}...</span>
        <button type="button" class="btn-copy-prompt" onclick="copyText('${escapeQuotes(s.ai_image_prompt)}')">Copy</button>
      </div>
    `;

    card.addEventListener('click', () => {
      jumpToTime(s.start_time);
    });

    container.appendChild(card);
  });
}

function escapeQuotes(str) {
  return str.replace(/'/g, "\\'").replace(/"/g, '\\"');
}

window.copyText = function(text) {
  navigator.clipboard.writeText(text);
  alert('AI Image Prompt copied to clipboard!');
};

// Player Engine & 9:16 Synchronization
function initPlayerControls() {
  const btnPlay = document.getElementById('btnPlayPause');
  const slider = document.getElementById('timelineScrubber');

  btnPlay.addEventListener('click', togglePlayback);

  slider.addEventListener('input', (e) => {
    currentTime = parseFloat(e.target.value);
    syncSceneToTime(currentTime);
  });

  window.addEventListener('keydown', (e) => {
    if (e.code === 'Space' && e.target.tagName !== 'INPUT' && e.target.tagName !== 'TEXTAREA') {
      e.preventDefault();
      togglePlayback();
    }
  });
}

function togglePlayback() {
  if (isPlaying) {
    pausePlayback();
  } else {
    startPlayback();
  }
}

function startPlayback() {
  if (!currentReelData) return;
  isPlaying = true;
  document.getElementById('playIcon').textContent = '⏸';
  document.getElementById('audioDisc').style.animationPlayState = 'running';

  const duration = currentReelData.target_duration_sec;
  const interval = 100; // 100ms tick

  playbackTimer = setInterval(() => {
    currentTime += 0.1;
    if (currentTime >= duration) {
      currentTime = duration;
      pausePlayback();
    }
    document.getElementById('timelineScrubber').value = currentTime;
    syncSceneToTime(currentTime);
  }, interval);
}

function pausePlayback() {
  isPlaying = false;
  document.getElementById('playIcon').textContent = '▶';
  document.getElementById('audioDisc').style.animationPlayState = 'paused';
  if (playbackTimer) {
    clearInterval(playbackTimer);
    playbackTimer = null;
  }
  if (window.speechSynthesis) {
    window.speechSynthesis.cancel();
  }
}

function jumpToTime(seconds) {
  currentTime = seconds;
  document.getElementById('timelineScrubber').value = currentTime;
  syncSceneToTime(currentTime);
}

function updateTimeDisplays(cur, total) {
  const format = (t) => {
    const m = Math.floor(t / 60);
    const s = Math.floor(t % 60);
    return `${m.toString().padStart(2, '0')}:${s.toString().padStart(2, '0')}`;
  };
  document.getElementById('timeCurrent').textContent = format(cur);
  document.getElementById('timeTotal').textContent = format(total);
}

// Synchronize all visual and audio elements for the given second mark
function syncSceneToTime(timeSec) {
  if (!currentReelData) return;
  updateTimeDisplays(timeSec, currentReelData.target_duration_sec);

  // Find active scene
  const scenes = currentReelData.scenes;
  let activeScene = scenes[0];
  for (let s of scenes) {
    if (timeSec >= s.start_time && timeSec <= s.end_time) {
      activeScene = s;
      break;
    }
  }

  // Update highlight on right list
  document.querySelectorAll('.scene-card').forEach(c => c.classList.remove('active-scene'));
  const activeCard = document.getElementById(`sceneCard-${activeScene.scene_number}`);
  if (activeCard) {
    activeCard.classList.add('active-scene');
  }

  // Update 9:16 Canvas visuals
  const illustration = document.getElementById('sceneIllustrationIcon');
  const visualCue = document.getElementById('sceneVisualCue');
  const sticker = document.getElementById('screenSticker');
  const subtitle = document.getElementById('screenSubtitle');
  const sourceBanner = document.getElementById('screenSourceBanner');
  const microActionPill = document.getElementById('screenMicroActionPill');
  const canvas = document.getElementById('screenVisualCanvas');

  visualCue.textContent = activeScene.visual_direction.substring(0, 60) + '...';
  subtitle.textContent = `"${activeScene.spoken_narration}"`;

  // Scene specific visual state adjustments
  if (activeScene.scene_number === 1) {
    illustration.textContent = '⚡';
    sticker.textContent = 'STOP SCROLLING 🛑';
    sticker.style.background = '#ef4444';
    sourceBanner.style.display = 'none';
    microActionPill.style.display = 'none';
    canvas.style.background = 'radial-gradient(circle at 50% 30%, #3b1010 0%, #0d0f14 100%)';
  } else if (activeScene.scene_number === 2) {
    illustration.textContent = '😰';
    sticker.textContent = 'THE DILEMMA ⏳';
    sticker.style.background = '#d97706';
    sourceBanner.style.display = 'none';
    microActionPill.style.display = 'none';
    canvas.style.background = 'radial-gradient(circle at 50% 30%, #1e1b4b 0%, #0d0f14 100%)';
  } else if (activeScene.scene_number === 3) {
    // Authentic Vivekananda Teaching Scene
    illustration.textContent = '🕉️';
    sticker.textContent = 'VIVEKANANDA SPEAKS 📜';
    sticker.style.background = '#f59e0b';
    sourceBanner.style.display = 'flex';
    document.getElementById('screenSourceText').textContent = activeScene.source_citation || currentReelData.canonical_source;
    microActionPill.style.display = 'none';
    canvas.style.background = 'radial-gradient(circle at 50% 30%, #78350f 0%, #0b0f17 100%)';
  } else if (activeScene.scene_number === 4) {
    // 60-Second Micro-Action
    illustration.textContent = '⚡';
    sticker.textContent = 'TRY THIS TODAY 🎯';
    sticker.style.background = '#10b981';
    sourceBanner.style.display = 'none';
    microActionPill.style.display = 'block';
    document.getElementById('screenMicroActionText').textContent = activeScene.spoken_narration;
    canvas.style.background = 'radial-gradient(circle at 50% 30%, #064e3b 0%, #0b0f17 100%)';
  } else {
    // Outro
    illustration.textContent = '🌟';
    sticker.textContent = 'SHARE THIS 💫';
    sticker.style.background = '#6366f1';
    sourceBanner.style.display = 'flex';
    document.getElementById('screenSourceText').textContent = 'Complete Works (CWSV)';
    microActionPill.style.display = 'none';
    canvas.style.background = 'radial-gradient(circle at 50% 30%, #1e1b4b 0%, #0b0f17 100%)';
  }

  // Trigger audio cues & speech on scene entry
  if (activeScene.scene_number !== lastTriggeredScene) {
    lastTriggeredScene = activeScene.scene_number;
    
    // Play SFX
    if (isPlaying) {
      if (activeScene.scene_number === 1) window.reelAudio.playSfx('bass_drop');
      else if (activeScene.scene_number === 2) window.reelAudio.playSfx('tension_tick');
      else if (activeScene.scene_number === 3) window.reelAudio.playSfx('singing_bowl');
      else if (activeScene.scene_number === 4) window.reelAudio.playSfx('action_sweep');
      else if (activeScene.scene_number === 5) window.reelAudio.playSfx('outro_chord');

      // Speech voiceover
      if (isSpeechEnabled && window.speechSynthesis) {
        speakNarration(activeScene.spoken_narration, currentReelData.language_code);
      }
    }
  }
}

// Browser Web Speech API Narration
function speakNarration(text, langCode) {
  if (!('speechSynthesis' in window)) return;
  window.speechSynthesis.cancel();

  const utterance = new SpeechSynthesisUtterance(text);
  utterance.rate = 1.1; // energetic reel pacing

  const langMap = {
    en: 'en-US',
    hi: 'hi-IN',
    bn: 'bn-IN',
    ta: 'ta-IN',
    te: 'te-IN',
    mr: 'mr-IN'
  };
  utterance.lang = langMap[langCode] || 'en-US';

  // Find suitable regional voice if available
  const voices = window.speechSynthesis.getVoices();
  const targetVoice = voices.find(v => v.lang.startsWith(utterance.lang) || v.lang.includes(langCode));
  if (targetVoice) {
    utterance.voice = targetVoice;
  }

  currentUtterance = utterance;
  window.speechSynthesis.speak(utterance);
}

// Audio Buttons
function initAudioToggles() {
  const btnSpeech = document.getElementById('btnToggleSpeech');
  const btnBgm = document.getElementById('btnToggleBgm');

  btnSpeech.addEventListener('click', () => {
    isSpeechEnabled = !isSpeechEnabled;
    btnSpeech.classList.toggle('active', isSpeechEnabled);
    btnSpeech.innerHTML = isSpeechEnabled ? '<span>🗣️ Voice: ON</span>' : '<span>🗣️ Voice: OFF</span>';
    if (!isSpeechEnabled && window.speechSynthesis) {
      window.speechSynthesis.cancel();
    }
  });

  btnBgm.addEventListener('click', () => {
    const isPlayingBgm = window.reelAudio.toggleBgm();
    btnBgm.classList.toggle('active', isPlayingBgm);
  });
}

// Export Tools
function initExportTools() {
  // Download .SRT
  document.getElementById('btnDownloadSrt').addEventListener('click', () => {
    if (!currentReelData) return;
    const blob = new Blob([currentReelData.srt_subtitles], { type: 'text/plain;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `Vivekananda_${currentReelData.teaching_id}_${currentReelData.language_code}.srt`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
  });

  // Download Markdown Production Guide
  document.getElementById('btnDownloadMarkdown').addEventListener('click', () => {
    if (!currentReelData) return;
    const blob = new Blob([currentReelData.production_markdown], { type: 'text/markdown;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `Reel_Production_Guide_${currentReelData.teaching_id}.md`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
  });

  // Copy All AI Image Prompts
  document.getElementById('btnCopyImagePrompts').addEventListener('click', () => {
    if (!currentReelData) return;
    const prompts = currentReelData.scenes.map(s => `Scene ${s.scene_number} (${s.scene_title}):\n${s.ai_image_prompt}`).join('\n\n');
    navigator.clipboard.writeText(prompts);
    alert('All 5 Scene AI Image Prompts copied to clipboard!');
  });
}

// Modals Setup
function initModals() {
  // Guardrail Modal
  const gModal = document.getElementById('guardrailModal');
  document.getElementById('btnOpenGuardrailModal').addEventListener('click', () => gModal.style.display = 'flex');
  document.getElementById('btnCloseGuardrailModal').addEventListener('click', () => gModal.style.display = 'none');

  document.getElementById('btnRunChecker').addEventListener('click', async () => {
    const quote = document.getElementById('checkerInput').value.trim();
    if (!quote) return;
    const resBox = document.getElementById('checkerResults');
    const header = document.getElementById('checkerResultHeader');
    const details = document.getElementById('checkerResultDetails');

    resBox.style.display = 'block';
    header.textContent = 'Verifying quotation against canonical corpus...';

    try {
      const res = await fetch('/api/verify_quote', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ quote })
      });
      const data = await res.json();
      const v = data.verification;

      if (v.status === 'VERIFIED_CANONICAL') {
        resBox.className = 'guardrail-results verified';
        header.textContent = v.badge;
        details.innerHTML = `<strong>Canonical Match Found:</strong> ${v.quote_title}<br><strong>Source:</strong> ${v.source} (${v.volume_page})<br><strong>Context:</strong> ${v.original_context}`;
      } else if (v.status === 'MISATTRIBUTION_WARNING') {
        resBox.className = 'guardrail-results warning';
        header.textContent = v.badge;
        details.innerHTML = `<strong>Authenticity Warning:</strong> ${v.message}<br><br><strong>Suggested Verified Canonical Alternative:</strong><br>${v.suggested_alternative}`;
      } else {
        resBox.className = 'guardrail-results warning';
        header.textContent = v.badge;
        details.textContent = v.message;
      }
    } catch (err) {
      header.textContent = 'Error connecting to verification server.';
    }
  });

  // API Key Modal
  const apiModal = document.getElementById('apiKeyModal');
  const apiKeyInput = document.getElementById('apiKeyInput');
  apiKeyInput.value = localStorage.getItem('gemini_api_key') || '';

  document.getElementById('btnOpenApiKeyModal').addEventListener('click', () => apiModal.style.display = 'flex');
  document.getElementById('btnCloseApiKeyModal').addEventListener('click', () => apiModal.style.display = 'none');
  
  document.getElementById('btnSaveApiKey').addEventListener('click', () => {
    const key = apiKeyInput.value.trim();
    if (key) {
      localStorage.setItem('gemini_api_key', key);
      alert('Gemini API Key saved! Live AI enhancements enabled.');
    } else {
      localStorage.removeItem('gemini_api_key');
    }
    apiModal.style.display = 'none';
  });

  document.getElementById('btnClearApiKey').addEventListener('click', () => {
    localStorage.removeItem('gemini_api_key');
    apiKeyInput.value = '';
    alert('Gemini API key cleared. Reverted to built-in canonical engine.');
    apiModal.style.display = 'none';
  });
}

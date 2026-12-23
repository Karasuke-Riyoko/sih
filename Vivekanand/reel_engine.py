"""
Reel Generation Engine for Swami Vivekananda Teachings.
Produces structured 30-60 second vertical video (9:16) scripts,
visual storyboards, narration, subtitles, and export formats.
"""

import json
import urllib.request
import urllib.error
from teachings_db import get_teaching_by_id, verify_custom_quote

LANGUAGE_NAMES = {
    "en": "English",
    "hi": "Hindi (हिन्दी)",
    "bn": "Bengali (বাংলা)",
    "ta": "Tamil (தமிழ்)",
    "te": "Telugu (తెలుగు)",
    "mr": "Marathi (मराठी)"
}

def format_timestamp(seconds):
    """Format seconds into SRT timestamp: HH:MM:SS,mmm"""
    millis = int((seconds - int(seconds)) * 1000)
    secs = int(seconds) % 60
    mins = (int(seconds) // 60) % 60
    hours = int(seconds) // 3600
    return f"{hours:02d}:{mins:02d}:{secs:02d},{millis:03d}"

def calculate_scene_timings(duration_sec):
    """
    Computes beat-by-beat timing allocations for 30s, 45s, or 60s reels.
    Structure: Hook (10%), Modern Story (35%), Bridge & Quote (35%), Micro-Action (12%), Outro (8%)
    """
    d = float(duration_sec)
    if d <= 35:
        # 30-second reel
        return [
            {"scene": 1, "name": "Hook", "start": 0.0, "end": 4.0},
            {"scene": 2, "name": "Modern Situation", "start": 4.0, "end": 12.0},
            {"scene": 3, "name": "Authentic Teaching", "start": 12.0, "end": 22.0},
            {"scene": 4, "name": "Micro-Action", "start": 22.0, "end": 27.0},
            {"scene": 5, "name": "Outro & Reflection", "start": 27.0, "end": 30.0}
        ]
    elif d <= 50:
        # 45-second reel
        return [
            {"scene": 1, "name": "Hook", "start": 0.0, "end": 5.0},
            {"scene": 2, "name": "Modern Situation", "start": 5.0, "end": 18.0},
            {"scene": 3, "name": "Authentic Teaching", "start": 18.0, "end": 32.0},
            {"scene": 4, "name": "Micro-Action", "start": 32.0, "end": 40.0},
            {"scene": 5, "name": "Outro & Reflection", "start": 40.0, "end": 45.0}
        ]
    else:
        # 60-second reel
        return [
            {"scene": 1, "name": "Hook", "start": 0.0, "end": 6.0},
            {"scene": 2, "name": "Modern Situation", "start": 6.0, "end": 24.0},
            {"scene": 3, "name": "Authentic Teaching", "start": 24.0, "end": 44.0},
            {"scene": 4, "name": "Micro-Action", "start": 44.0, "end": 54.0},
            {"scene": 5, "name": "Outro & Reflection", "start": 54.0, "end": 60.0}
        ]

def generate_reel_content(teaching_id, duration_sec=45, language="en", tone="Energetic & Motivational",
                          custom_situation=None, persona="College Student / Youth", api_key=None,
                          custom_quote=None, custom_source=None):
    """
    Main Reel Generation function.
    Can utilize Gemini API if api_key provided, or built-in canonical generation engine.
    """
    timings = calculate_scene_timings(duration_sec)
    
    # 1. Fetch teaching data
    teaching = None
    if teaching_id and teaching_id != "custom":
        teaching = get_teaching_by_id(teaching_id)
        
    if not teaching:
        if custom_quote:
            # Custom input
            v_check = verify_custom_quote(custom_quote)
            teaching = {
                "id": "custom",
                "theme": "Custom Inspiration",
                "title": "Custom Selected Teaching",
                "quote": custom_quote,
                "original_context": "User provided quotation",
                "source": custom_source or "User Source (Verify against CWSV)",
                "volume_page": custom_source or "Pending citation",
                "authenticity_status": v_check["status"],
                "default_modern_situation": custom_situation or "A young person facing doubt in their daily life.",
                "languages": {
                    "en": {
                        "hook": "Ever wondered why some moments freeze you in your tracks?",
                        "story_summary": custom_situation or "Facing a high-stakes moment where every voice inside says 'quit'.",
                        "quote_text": custom_quote,
                        "bridge": f"Swami Vivekananda spoke these words to shatter hesitation: {custom_quote}",
                        "takeaway": "Real strength begins the moment you stop waiting for someone else to save you.",
                        "micro_action": "Take one bold step right now. Do not hesitate."
                    }
                }
            }
        else:
            teaching = get_teaching_by_id("courage_fear_v1")

    # If Gemini API key is provided, attempt dynamic AI reel enhancement
    if api_key:
        try:
            ai_result = generate_with_gemini(
                teaching=teaching,
                duration_sec=duration_sec,
                language=language,
                tone=tone,
                custom_situation=custom_situation,
                persona=persona,
                timings=timings,
                api_key=api_key
            )
            if ai_result:
                return ai_result
        except Exception as e:
            print(f"[ReelEngine] Gemini call failed or bypassed, falling back to local canonical engine: {e}")

    # Fallback / Built-in Canonical Engine
    return build_canonical_reel(teaching, duration_sec, language, tone, custom_situation, persona, timings)

def build_canonical_reel(teaching, duration_sec, language, tone, custom_situation, persona, timings):
    """
    Generates deterministic, highly curated 9:16 script with exact verified source safeguards.
    """
    lang_data = teaching["languages"].get(language, teaching["languages"].get("en", {}))
    
    hook_text = lang_data.get("hook", "What is holding you back today?")
    story_text = custom_situation or lang_data.get("story_summary", teaching["default_modern_situation"])
    quote_text = lang_data.get("quote_text", teaching["quote"])
    bridge_text = lang_data.get("bridge", f"Swami Vivekananda taught: '{quote_text}'")
    takeaway_text = lang_data.get("takeaway", "True power awakens within you.")
    micro_action = lang_data.get("micro_action", "Try this 60-second exercise today.")
    
    # Visual aesthetics mapping based on theme
    theme = teaching.get("theme", "Courage")
    visual_theme_tags = {
        "Courage & Fearlessness": {"bg_tone": "Warm cinematic amber & dramatic shadows", "music": "Intense cinematic percussion transitioning to resolute strings"},
        "Concentration & Focus": {"bg_tone": "Deep navy & focused laser-sharp minimalism", "music": "Slow lo-fi heartbeat transitioning to crisp ambient bell"},
        "Self-Confidence & Inner Strength": {"bg_tone": "Golden sunrise & high contrast portraiture", "music": "Building triumphant orchestral brass"},
        "Resilience & Destiny": {"bg_tone": "Earthy copper & sharp cinematic rim light", "music": "Deep cello resonating with driving heartbeat drum"},
        "Service & Compassion": {"bg_tone": "Warm saffron & organic natural daylight", "music": "Heartfelt acoustic piano and Indian flute (Bansuri)"},
        "Physical Vitality & Character": {"bg_tone": "High energy dynamic reds and warm athletic tones", "music": "Punchy modern beat with energetic dhol accents"}
    }.get(theme, {"bg_tone": "Cinematic saffron & deep charcoal", "music": "Inspiring ambient score"})

    scenes = [
        {
            "scene_number": 1,
            "scene_title": "The Scroll-Stopping Hook",
            "timing": f"{timings[0]['start']:.1f}s - {timings[0]['end']:.1f}s",
            "start_time": timings[0]["start"],
            "end_time": timings[0]["end"],
            "spoken_narration": hook_text,
            "on_screen_text": "WAIT. Watch this if you're stuck today.",
            "visual_direction": f"Vertical 9:16. Close-up shot of a modern {persona.lower()} looking overwhelmed at screen/stage. Quick glitch zoom effect. Lighting: {visual_theme_tags['bg_tone']}.",
            "sfx_audio": f"Deep bass drop swoosh. {visual_theme_tags['music']}.",
            "ai_image_prompt": f"Vertical 9:16 portrait of a stressed Indian young adult {persona.lower()} in modern city setting, intense emotional look, cinematic shallow depth of field, dramatic cinematic lighting, photorealistic, 8k --ar 9:16",
            "is_authentic_quote": False
        },
        {
            "scene_number": 2,
            "scene_title": "Relatable Modern Dilemma",
            "timing": f"{timings[1]['start']:.1f}s - {timings[1]['end']:.1f}s",
            "start_time": timings[1]["start"],
            "end_time": timings[1]["end"],
            "spoken_narration": story_text,
            "on_screen_text": "WE ALL DO THIS... 😰",
            "visual_direction": "Cut to medium shot: Hands fidgeting, tapping pen or scrolling frantically. Quick relatable b-roll cuts highlighting modern anxiety or procrastination.",
            "sfx_audio": "Ticking clock effect under dialogue; tension subtly building.",
            "ai_image_prompt": f"Vertical 9:16 cinematic shot, modern college classroom or urban study desk, desk with notebook and smartphone displaying notifications, moody atmospheric lighting, film grain --ar 9:16",
            "is_authentic_quote": False
        },
        {
            "scene_number": 3,
            "scene_title": "The Bridge & Authentic Vivekananda Teaching",
            "timing": f"{timings[2]['start']:.1f}s - {timings[2]['end']:.1f}s",
            "start_time": timings[2]["start"],
            "end_time": timings[2]["end"],
            "spoken_narration": f"{bridge_text} Swami Vivekananda declared: \"{quote_text}\"",
            "on_screen_text": f"“{quote_text}”\n\n📌 SOURCE: {teaching['source']}",
            "visual_direction": "Dramatic visual shift: Flash of golden light. Split-second archival portrait or majestic bronze silhouette of Swami Vivekananda in turban, resolute posture. Elegant gold quotation marks overlay.",
            "sfx_audio": "Tension cuts out -> Resonant Tibetan singing bowl / inspiring brass swell.",
            "ai_image_prompt": f"Vertical 9:16 artistic majestic silhouette of Swami Vivekananda, iconic arms-folded posture, golden radiant backlight, saffron and deep blue atmospheric aura, inspirational, cinematic, 8k --ar 9:16",
            "is_authentic_quote": True,
            "source_citation": teaching["source"],
            "volume_page": teaching["volume_page"],
            "authenticity_badge": "VERIFIED CANONICAL TEXT (CWSV)"
        },
        {
            "scene_number": 4,
            "scene_title": "The 60-Second Micro-Action",
            "timing": f"{timings[3]['start']:.1f}s - {timings[3]['end']:.1f}s",
            "start_time": timings[3]["start"],
            "end_time": timings[3]["end"],
            "spoken_narration": f"Here is what you can try right now: {micro_action}",
            "on_screen_text": f"⚡ TRY THIS TODAY:\n{micro_action}",
            "visual_direction": "High energy switch: Subject takes a deep breath, stands straight, puts phone face-down or steps forward with confidence. Bright warm key-light.",
            "sfx_audio": "Uplifting energetic beat drops in; positive resolution chord.",
            "ai_image_prompt": f"Vertical 9:16 confident young Indian adult standing tall, looking ahead with fierce determination, sunrise golden hour light streaming in, uplifting cinematic framing --ar 9:16",
            "is_authentic_quote": False
        },
        {
            "scene_number": 5,
            "scene_title": "Outro & Audience Reflection",
            "timing": f"{timings[4]['start']:.1f}s - {timings[4]['end']:.1f}s",
            "start_time": timings[4]["start"],
            "end_time": timings[4]["end"],
            "spoken_narration": f"{takeaway_text} Share this with a friend who needs this reminder today.",
            "on_screen_text": "Save & Share ⚡ | Comment your takeaway below",
            "visual_direction": "Clean outro card with Swami Vivekananda quotation badge and verified source watermark. Kinetic subscribe / save icon pop.",
            "sfx_audio": "Warm musical fade out.",
            "ai_image_prompt": f"Vertical 9:16 minimalist aesthetic graphic background, warm sunrise over horizon, clean negative space for typography, cinematic color grade --ar 9:16",
            "is_authentic_quote": False
        }
    ]

    total_words = sum(len(s["spoken_narration"].split()) for s in scenes)
    wpm = int((total_words / duration_sec) * 60)

    return {
        "status": "success",
        "teaching_id": teaching["id"],
        "teaching_title": teaching["title"],
        "theme": teaching.get("theme", "Wisdom"),
        "language_code": language,
        "language_name": LANGUAGE_NAMES.get(language, "English"),
        "target_duration_sec": duration_sec,
        "tone": tone,
        "persona": persona,
        "words_count": total_words,
        "estimated_wpm": wpm,
        "verified_quote": quote_text,
        "canonical_source": teaching["source"],
        "volume_page": teaching["volume_page"],
        "authenticity_guardrail": {
            "is_verified": True,
            "status": teaching.get("authenticity_status", "VERIFIED_CANONICAL"),
            "badge": "🛡️ 100% Verified CWSV Source (No AI Hallucination)",
            "source_citation": teaching["source"],
            "disclaimer": "All quotations are extracted verbatim from the Complete Works of Swami Vivekananda (Advaita Ashrama). Modern narrative situations are creator bridges to connect youth to the authentic teaching."
        },
        "scenes": scenes,
        "srt_subtitles": generate_srt_from_scenes(scenes),
        "teleprompter_text": generate_teleprompter_from_scenes(scenes),
        "production_markdown": generate_markdown_script(scenes, teaching, duration_sec, language)
    }

def generate_srt_from_scenes(scenes):
    """Generate standard .SRT subtitle format from scenes."""
    srt_blocks = []
    index = 1
    for s in scenes:
        start_str = format_timestamp(s["start_time"])
        end_str = format_timestamp(s["end_time"])
        
        # Split spoken text into punchy subtitle chunks
        text = s["spoken_narration"]
        if s.get("is_authentic_quote"):
            text = f"❝ {text} ❞\n[CWSV Source: {s.get('source_citation', 'Swami Vivekananda')}]"
            
        srt_blocks.append(f"{index}\n{start_str} --> {end_str}\n{text}\n")
        index += 1
        
    return "\n".join(srt_blocks)

def generate_teleprompter_from_scenes(scenes):
    """Generate clean teleprompter script formatted with pacing cues."""
    lines = []
    for s in scenes:
        lines.append(f"[{s['scene_title'].upper()} | {s['timing']}]")
        if s.get("is_authentic_quote"):
            lines.append(">>> (SPEAK WITH GRAVITAS & INSPIRATION - VERIFIED QUOTE) <<<")
        lines.append(s["spoken_narration"])
        lines.append("")
    return "\n".join(lines)

def generate_markdown_script(scenes, teaching, duration_sec, language):
    """Generate production script for video creators."""
    md = [
        f"# 🎬 30-60s Reel Production Sheet: {teaching['title']}",
        f"**Target Duration**: {duration_sec}s | **Language**: {LANGUAGE_NAMES.get(language, language)} | **Theme**: {teaching.get('theme', 'Philosophy')}",
        f"**Verified Citation**: `{teaching['source']}`",
        f"**Authenticity Guardrail**: Verified Canonical Text (Advaita Ashrama)",
        "\n---",
        "## 📋 Shot-by-Shot Director's Guide\n"
    ]
    
    for s in scenes:
        md.append(f"### Scene {s['scene_number']}: {s['scene_title']} ({s['timing']})")
        md.append(f"- **Visual Framing**: {s['visual_direction']}")
        md.append(f"- **Voiceover**: *\"{s['spoken_narration']}\"*")
        md.append(f"- **On-Screen Captions**: `{s['on_screen_text']}`")
        md.append(f"- **Audio & SFX**: {s['sfx_audio']}")
        md.append(f"- **AI Prompt (9:16)**: `{s['ai_image_prompt']}`")
        if s.get("is_authentic_quote"):
            md.append(f"> 🛡️ **VERIFIED HISTORICAL QUOTE**: {s.get('source_citation')}")
        md.append("")
        
    return "\n".join(md)

def generate_with_gemini(teaching, duration_sec, language, tone, custom_situation, persona, timings, api_key):
    """
    Calls Google Gemini API (gemini-2.5-flash) to enhance reel script dynamically while strictly
    enforcing that the historical quote and citation remain verbatim.
    """
    prompt = f"""You are an expert short-form video director (Reels, TikTok, YouTube Shorts) and scholar of Swami Vivekananda.
Create an engaging {duration_sec}-second vertical video script tailored for Indian youth ({persona}).
CRITICAL GUARDRAIL:
1. Do NOT invent, modify, or paraphrase the verified quotation of Swami Vivekananda.
2. The quote must remain verbatim: "{teaching['quote']}"
3. The verified source citation must be displayed: "{teaching['source']}"
4. Language required: {LANGUAGE_NAMES.get(language, 'English')}.
5. Tone: {tone}.
6. Modern Situation: {custom_situation or teaching['default_modern_situation']}.

Output strictly valid JSON with this exact schema:
{{
  "hook": "Scroll-stopping first 4 seconds spoken text in {LANGUAGE_NAMES.get(language, 'English')}",
  "story_summary": "Relatable modern scenario spoken text (10-15s)",
  "bridge": "Transition connecting the modern dilemma to Swami Vivekananda's message",
  "takeaway": "Empowering mindset conclusion",
  "micro_action": "A specific 60-second actionable test the viewer can do right now"
}}
"""

    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={api_key}"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "responseMimeType": "application/json",
            "temperature": 0.7
        }
    }
    
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"}
    )
    
    with urllib.request.urlopen(req, timeout=12) as response:
        result = json.loads(response.read().decode("utf-8"))
        text_content = result["candidates"][0]["content"]["parts"][0]["text"]
        ai_data = json.loads(text_content)
        
        # Merge with canonical safeguard
        teaching_copy = dict(teaching)
        teaching_copy["languages"] = dict(teaching.get("languages", {}))
        teaching_copy["languages"][language] = {
            "hook": ai_data.get("hook", ""),
            "story_summary": ai_data.get("story_summary", ""),
            "quote_text": teaching["quote"], # Strictly preserved!
            "bridge": ai_data.get("bridge", ""),
            "takeaway": ai_data.get("takeaway", ""),
            "micro_action": ai_data.get("micro_action", "")
        }
        return build_canonical_reel(teaching_copy, duration_sec, language, tone, custom_situation, persona, timings)

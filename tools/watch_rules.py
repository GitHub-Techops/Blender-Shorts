"""Rules that keep people watching (user, 2026-12-23, from the tidal_mud review). Run by validate_manifest.py for every new Short.

Numbers: config/narration_style.json "watch". Script fields they read:
  story.rising   ["ankle deep, tide far", "both legs, tide close", ...]  the danger gets worse, 3+ steps
  story.loop     how the last picture leads back into frame 1
  shot.face      true when a readable face is on screen          shot.view   "action" (default) or "cutaway" (diagram, x-ray, macro)
  beat.pause_after  seconds of silence after the line, so the action can finish
  sound          {"bed", "stops": [{"word", "seconds"}], "bed_end"}  + sfx cues on the shots
"""
from __future__ import annotations


def check(script: dict, style: dict) -> list[str]:
    c, out, beats, story = style["watch"], [], script["beats"], script.get("story") or {}
    t, shots = 0.0, []
    for b in beats:
        for s in b["shots"]:
            d = len(s["text"].split()) / c["words_per_second"]; shots.append((t, t + d, s, b)); t += d
        t += b.get("pause_after", 0)
    if not any(s.get("face") for a, _, s, _ in shots if a < c["face_by_s"]) and not story.get("no_face"):
        out.append(f"watch: no face in the first {c['face_by_s']} s: open on the person's reaction (shot \"face\": true), or say why in story.no_face")
    if len(story.get("rising", [])) < c["rising_steps"]:
        out.append(f"watch: story.rising needs {c['rising_steps']}+ steps: how the danger visibly gets worse")
    if not story.get("loop"):
        out.append("watch: story.loop missing: how the last picture leads back into frame 1")
    run = 0.0
    for a, b, s, _ in shots:
        if s.get("view") == "cutaway":
            if a < c["no_cutaway_before_s"]:
                out.append(f"watch: cutaway at ~{a:.0f} s ('{s['text'][:40]}'): stay in the action until {c['no_cutaway_before_s']} s")
            run += b - a
            if run > c["max_cutaway_run_s"]:
                out.append(f"watch: more than {c['max_cutaway_run_s']} s of cutaway in a row at ~{a:.0f} s: go back to the person")
        else:
            run = 0.0
    pb = story.get("payoff_beat")
    if pb is not None:
        after = sum(len(b["narration"].split()) for b in beats[pb + 1:])
        if after > c["max_words_after_payoff"]:
            out.append(f"watch: {after} words after the payoff beat (at most {c['max_words_after_payoff']}): one gag, then stop")
    if len(beats) > 1 and beats[-2].get("humour") == "serious":
        out.append("watch: the closing gag comes straight after the serious beat: move the serious beat earlier or drop it")
    if sum(b.get("pause_after", 0) >= .35 for b in beats) < c["min_pauses"]:
        out.append(f"watch: give at least {c['min_pauses']} beats a pause_after of 0.35-0.9 s, so the action can land")
    snd = script.get("sound")
    if not snd:
        out.append("watch: no 'sound' block (bed, stops, bed_end): see tools/sound_design.py")
    elif not snd.get("stops"):
        out.append("watch: sound.stops is empty: the bed should go silent on the best joke")
    n = sum(len(s.get("sfx", [])) for _, _, s, _ in shots)
    if n < t * c["min_cues_per_s"]:
        out.append(f"watch: {n} sound cues for ~{t:.0f} s (want {t * c['min_cues_per_s']:.0f}+, on the shots' words)")
    if not shots[0][2].get("sfx"):
        out.append("watch: shot 1 has no sound effect: the hook needs one in its first second")
    return out

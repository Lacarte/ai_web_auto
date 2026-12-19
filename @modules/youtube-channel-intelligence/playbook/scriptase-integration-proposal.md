# Scriptase • read-only integration proposal
No application changes made. Source inspection on December 15, 2026. The following is a proposed workflow, not a claim that a complete pipeline already exists.

## Reuse before building

|Local source under SCRIPTASE.app|Reuse|Proposed work|
|---|---|---|
|scriptase/research/adapters/youtube.py and modules/viral|Separate language and format measurements|Import dated competitor CSVs with channel IDs, ages and confidence. Flag 3× outliers only at n ≥4.|
|scriptase/modules/image and modules/video|Existing provider boundaries|One approved still and optional short motion reference. Cache by source hash, prompts, permissions and model version.|
|scriptase/modules/compose/loop_seam.py|Existing frame and audio seam diagnostics|Measure every layer and rendered wrap. Inspect high-error masks manually. A low delta also occurs on frozen images.|
|scriptase/shared/ffmpeg_utils.py and modules/compose|Render and export foundations|Create local 4K silent presets and 20-second proof before full encode.|
|scriptase/modules/music and modules/thumbnails/routes.py|Audio and packaging entry points|Default to no audio. If requested, build owned sound stems and two crops.|
|openspec/specs/compose-and-export/spec.md|Current compose conventions|Propose and review any future change through OpenSpec first.|

## Proposed job contract

A job contains concept ID, channel, audience intent, source hashes, rights record, aspect ratio, scene depth masks, motion curves, loop periods, color space, audio mode, duration, disclosure decision and reviewer. States are draft → rights checked → proof → reviewed → master → QA → manual release. Save the seed, project file and thumbnails alongside the master. A rerun with unchanged inputs should reuse existing assets. Fail closed on missing commercial rights or a missing approval.

1. Weekly AI Web Auto snapshots feed a read-only shortlist. Ask ChatGPT for competing explanations based only on public aggregates. Never transmit Studio exports or credentials. A human chooses the proposition.
2. A single original still can support moving fog, light and water if an artist isolates depth and reconstructs occluded background. It cannot convincingly supply unseen camera angles. A short licensed clip works for organic foam, smoke or leaves. Avoid reversing gravity. Prefer procedural particles, flow fields and separate occlusion masks to repeated video generation.
3. Use deterministic depth-aware effects with different cycles and long lighting changes. The editor owns composition, physics and narrative pace. Compare first and last frames plus velocities across wraps, look for periodic glitches at 25%, 50%, 75% and end, detect black frames, freezes, color shifts, duplicate tails and accidental audio. Inspect on a real TV. If sound is commissioned, record separate foreground and bed, crossfade phase-compatible sections, check clipping and loudness.
4. Render only after proof approval. An example silent master from a completed timeline is `ffmpeg -i approved.mov -map 0:v:0 -an -c:v libx264 -preset slow -crf 17 -pix_fmt yuv420p -movflags +faststart master.mp4`. Check dimensions, duration, frame rate and stream count using ffprobe. A 35 Mb/s hour is about 15.75 GB before intermediates. Reserve disk space first.
5. Suggest metadata based on the actual render and verified rights. A person approves disclosure, licensing, thumbnails and any publication. At days 7 and 28 import impressions, viewing duration, TV mix, watch time and subscriber changes. Compare matched ages before changing priorities.

## Cost discipline

Assume existing hardware and tools. Allow $0–3 for a plate, $0–4 for motion tests, $1–3 for power and storage, capping each at $10. Reuse owned field recordings or omit audio. Four releases cost roughly $20–40 a month plus labor. At a hypothetical $15/hour, 12–20 hands-on hours add $180–300 monthly. Track actual provider usage. If three proofs miss the quality bar, simplify the scene before buying retries. No autonomous publishing, account editing or mass generation.

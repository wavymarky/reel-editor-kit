# Motion, pacing and sound

## Time-driven rendering (HyperFrames + Three.js)
- One paused GSAP timeline on `window.__timelines["main"]` drives the HTML text. The 3D scene is a pure function, `renderAt(t)`, called on the `hf-seek` event and on texture load (`THREE.DefaultLoadingManager.onLoad`). Start from `window.__hfThreeTime || 0`.
- Helpers:
  - `seg(t,a,b)` = clamp((t-a)/(b-a));
  - `easeOut`, `easeInOut` (cubic);
  - `backOut` (c1 = 1.4) for an overshooting open.

  Compose each motion as a sum of segments, e.g. `tip = easeInOut(seg(t,1.8,2.8)) - easeInOut(seg(t,6.0,6.9))`.
- **Snap:**
  - a cubic close `1 - 0.94*c^3` over about 0.15 to 0.2s;
  - a tiny rebound `0.05*sin(PI*b)*(1-b)`;
  - a scale pulse `0.035*exp(-((t-SNAP-0.03)/0.07)^2)`.
- **Idle life:** small sine sways on pitch, roll and y (0.02 to 0.03 amplitude), so it never sits dead still.
- **Spin-in opener:** yaw from about -2.9 to -0.25 with easeOut over about 1.8s, while the scale grows from 0.82.

## Retiming without re-authoring
Write the beats on one authored timeline, then map real time to authored time piecewise. The same function goes in three places:
1. the 3D script: `renderAt(toA(t))`;
2. GSAP: master tweens of `tl.time`;
3. `sfx.py`: the inverse (`real()`), mapping authored hit times to real seconds.

Example (a versus video): the title hold cut short, rounds 1.5x slower, the ending 1.2x slower:
```js
const toA = r => r < 1.3 ? 1.72 + r*(1.23/1.3) : r < 9.775 ? 2.95 + (r-1.3)/1.5 : 8.6 + (r-9.775)/1.2;
```
```js
master.fromTo(tl,{time:1.72},{time:2.95,duration:1.3,ease:"none"},0);
master.to(tl,{time:8.6,duration:8.475,ease:"none"},1.3);
master.to(tl,{time:14.2,duration:6.72,ease:"none"},9.775);
```
For small overall speed changes and an end hold, use ffmpeg on the final build (below).

## SFX (template/sfx.py)
One sound per visible action, placed by its hit point inside the clip (`place(clip, hit, hit_in_clip, vol)`). Sounds come from the user's own licensed library in `assets/sfx/<category>/` (none ship with the kit; the HyperFrames `media-use` skill's one-shots are a starter set; see the `product-sfx` skill). `sfx.py` skips any file that's missing and says so, so it runs before the library is complete.

| Action | Category (folder) | Vol |
|---|---|---|
| Statement hook / title pop | `transition/` (a short slice or swoosh, hit on the pop) | 0.6 |
| Turn / spin / slide | `transition/` (soft whoosh) | 0.16–0.3 |
| Badge / checklist tick | `click/` (a soft mouse-style click) | 0.22–0.45 |
| Opens | `click/` (a latch or lock opening) | 0.7 |
| Magnetic snap (the loudest moment) | `click/` latch 1.0 + `lid/` lid-shut 0.35 one sample after | |
| Plastic lid pop (loud, competitor) | `pop/` | 1.0 |
| Lid slam | `lid/` | 0.7 |
| Thing tips over / drops | `thud/` | 0.5 |
| Soft taps (shaken, nothing falls) | `thud/` (light tap) | 0.18 |
| Small item lands | synthesized `ploop(i)`, pitch rising 0.6 semitone per item | 0.16 |
| Final land | `sparkle/` (a short ding or chime) | 0.35–0.45 |

In a versus video the competitor's sounds are loud and the product's are quiet: that's the "QUIET vs LOUD" point. End the mix with a 0.25s fade and a peak normalize to 0.89. Set each clip's hit point (`hit_in_clip`) by measuring the file's peak, or note it in `assets/sfx/README.md`.

## Final build: music version + SFX-only, speed, end hold
```bash
D=18.74   # (silent length / speed) + hold
AF_FX="acompressor=threshold=-22dB:ratio=3:attack=3:release=120:makeup=4,alimiter=limit=0.89:level=false"
ffmpeg -y -i output/<p>-silent-vN.mp4 -i work/<p>-cgi/sfx-mix.wav -ss <music_offset> -i music/<track>.wav -filter_complex \
"[0:v]setpts=PTS/1.05,fps=30,tpad=stop_mode=clone:stop_duration=3,split[v][v2];\
[1:a]atempo=1.05,apad=whole_dur=$D,asplit[f1][f2];\
[f1]$AF_FX,loudnorm=I=-16:TP=-2[fx];\
[2:a]atempo=1.05,atrim=0:$D,asetpts=PTS-STARTPTS,aresample=48000,loudnorm=I=-21:TP=-4,afade=t=in:d=0.05,afade=t=out:st=$(echo "$D-0.84"|bc):d=0.84[mu];\
[mu][fx]amix=inputs=2:normalize=0:duration=first,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[au];\
[f2]$AF_FX,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[au2]" \
-map "[v]" -map "[au]" -c:v libx264 -crf 16 -pix_fmt yuv420p -c:a aac -b:a 192k output/<p>-music-vN.mp4 \
-map "[v2]" -map "[au2]" -c:v libx264 -crf 16 -pix_fmt yuv420p -c:a aac -b:a 192k output/<p>-sfx-vN.mp4
```
Notes on this build:
- **Music** goes in only when the user asks for it (CGI ads often suit a soft, dreamy track). Use a track they have rights to, with its sidecar `music/<track>.json` (`bpm`, `drops`); pick `-ss <music_offset>` so a beat lands on the hook. Without music, drop the third input and build only the SFX version.
- **Levels:** the music sits about 5 LU under the effects.
- **Check:** decode both outputs (`ffmpeg -v error -i f -f null -`) and grab a frame where the text matters, before telling the user.

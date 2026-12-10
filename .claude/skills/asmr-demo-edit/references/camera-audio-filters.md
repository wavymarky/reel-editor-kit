# Camera audio cleanup filters

Loudness normalization lifts steady background noise, which then sounds like a hum or faint music under the ASMR. Spectrogram the cut first:
```bash
ffmpeg -i work/<take>/cut.mp4 -vn -lavfi showspectrumpic=s=1400x420:scale=log:fscale=log:legend=1 work/<take>/spec.png
```
- A steady band under ~300 Hz = room rumble or hum.
- A thin horizontal line = a tone (a fridge, a light). Note its frequency.
- Bands above 1 kHz that run for a stretch = an appliance hiss (fan, cooker, kettle).

## Standard chain (every take)
High-pass 220 Hz, notch the tone, denoise, gentle gate. Change the notch frequency (here 2877 Hz) to the tone you found, or drop the two `bandreject` filters if there is none:
```
highpass=f=220:poles=2,highpass=f=220:poles=2,bandreject=f=2877:width_type=q:w=10,bandreject=f=2877:width_type=q:w=10,afftdn=nr=20:nf=-50:tn=1,agate=threshold=0.003:ratio=3:range=0.2:attack=4:release=200
```
```bash
ffmpeg -i work/<take>/cut.mp4 -c:v copy -af "<chain>" work/<take>/cut_clean.mp4
```
Point the sfx plan's `video` at `cut_clean.mp4`. Never gate hard: it chops the ASMR.

## Steady hiss over one stretch
Apply the strong denoiser ONLY where the hiss runs (find it from the 5–9 kHz level of the quietest frames along the cut) and the EQ alone elsewhere, crossfaded with 0.3s volume ramps (`volume=...:eval=frame`). A whole-cut strong `afftdn` fills quiet moments with its own static, heard as "something moving in the background".
```
# hiss stretch only:
afftdn=nr=30:nf=-40:tn=1:tr=1,<EQ>
# everywhere else:
<EQ>
# EQ (move the centers to the bands you measured):
equalizer=f=6800:width_type=h:width=4200:g=-9,equalizer=f=1650:width_type=h:width=700:g=-5,equalizer=f=4500:width_type=h:width=1500:g=-4
```
Append these after the standard chain, then re-measure the quietest frames.

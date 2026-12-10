# Photos to textures

Tools: `template/make_textures.py` (warp, flatten, bump, tile, grid). Run with `python3` (needs numpy and Pillow).

## Straight-on face from a phone photo
1. **Perspective warp.** Click or estimate the 4 corners of the face in the photo, then warp to a rectangle at the real aspect ratio (e.g. a 0.83 face → 1016x1224). `make_textures.py warp` does it with Pillow `Image.transform(..., Image.PERSPECTIVE, coeffs)`.
   - Check the corners on a grid overlay (`make_textures.py grid` → `ref/*-grid.jpg`) before using the result.
   - Rounded corners: warp to the bounding rectangle. The table showing in the corners is handled in the next step.
2. **Replace the background in the corners.**
   - Mask the table by color (a wood table: `r-b > 38`, the `--bg` option).
   - Fill the mask with the material's mean color.
3. **Flatten baked light.** Divide by a heavy blur (σ≈160) of the luminance, keeping about 45% of it so it isn't dead flat. Pull the saturation down a little (×0.7) and lift the brightness a little (×1.06). (`make_textures.py flatten`)
4. **Bump map** from a high-pass (`make_textures.py bump`):
   ```
   gray - blur(gray, 6) → 128 + hp*3
   ```
   - Use it as `bumpMap`, with bumpScale about 1.2 to 1.5 for leather.
   - Keep the grain fine and soft. A harsh, gritty grain looks wrong.

## Repeating grain (inside walls, edges, magnets)
Crop a clean ~400px patch of the material from a photo (`make_textures.py tile`) and tile it with `MirroredRepeatWrapping`, so there are no seams. Set the repeat per surface: edge tube `(12, 0.4)`, walls `(2.5, 3.2)`.

## Synthesized details (when a photo can't give them clean)
Drawn with Pillow on top of a grain base:
- **Seams:** a dark line with a light line just under it.
- **Stitching:** dashes along an inset outline path with rounded corners. Dash 22, gap 6, width 4, in the real thread color. Keep the inset **the same on every side**; uneven stitching gets spotted straight away.
- **Debossed logo:** a text mask, a shadow offset up-left, a highlight offset down-right, both blurred σ≈1.6, and the middle darkened slightly.
- **Lining:** a band of material at the top, a colored stitch line, then the film area.

## Parody labels (competitor look-alike)
Draw the label at 1024px or more:
- the category's usual colors and layout;
- a made-up name;
- the flavor and strength (or size) in a similar type style.

Make the color split a straight line if the real one is straight. Look at a real product photo while drawing it. Use the same font *style*, never the real logo file.

## Fonts
- Antonio Variable (`template/assets/Antonio-Variable.ttf`, OFL) for on-screen CGI text by default, or the user's `--font-display` from `brand-kit/`.
- A clean geometric sans (any OFL font you add to `effects/fonts/` or the project's `assets/`) for drawn logos.
- Load fonts with `@font-face` from the project's `assets/`.

# Geometry cookbook

Everything is procedural Three.js (three@0.181.2 via importmap). Units: the product is about 0.7 wide, the camera is a 28° FOV perspective at z≈4.2, and the frame is 1080x1920. The template's `index.html` has working `slab`, `tin` and `bottle` shapes; the recipes below are for building beyond them.

## Slim flexible case: wallet, pouch case, card holder
- **Two walls** (front +z, back -z), each an (NU+1)x(NV+1) grid. `xMax(y)` gives the outline: square top corners and rounded bottom corners of radius RC. Vertex x = `u * xMax(y)`.
- **Thickness and puff.**
  - z = `sign*(HALF_T + PILLOW*lens*sin(PI*v) + OPEN_MAX*open*v^1.8*lens)`, where `lens = cos(PI/2*u)`.
  - Closed it's a slight pillow. Open it makes a pointed, eye-shaped mouth (a squeeze purse).
  - UVs: front `x/CW+0.5`, back mirrored `0.5-x/CW`, so the back photo isn't flipped.
- **Inside lining** = the same grid on `BackSide` with a lining texture, offset inward. Bumps under the material (magnets) are pushed into this grid as cosine hills: `h = H*(0.5+0.5*cos(PI*r/R))`. That's better than separate meshes.
- **Rolled edge** around the sides and bottom: a `TubeGeometry` along a CatmullRom curve of the outline. Top rims are rebuilt from the open amount each time it changes.
- **Clear plastic film** over the lower inside: a third grid that rides just inside the lining, with crinkles from summed sharp sine ridges (`1-|sin(k*d+ph)|`) plus soft folds. The material:
  ```js
  MeshPhysicalMaterial({ color: 0x0c0d10, roughness: 0.05, clearcoat: 1, blending: AdditiveBlending, depthWrite: false, transparent: true, side: BackSide, bumpMap })
  ```
  Set `renderOrder = 2`. A spotlight aimed into the mouth (intensity tied to `open`) gives it glints.
- **Reshape only when `open` changes** (`lastOpen` guard), then call `computeVertexNormals()`.

## Puck, tin, jar with a lid (template `"tin"`)
- **Body:** an open-ended `CylinderGeometry(TR, TR*0.97, H, 72, 1, true)` with the side label texture wrapped around it. Add a `BackSide` inner cylinder and a floor disc.
- **Lid:** a group made of:
  - a top cylinder;
  - a torus bead at the rim;
  - a `CircleGeometry` printed label on top (`MeshStandardMaterial`, roughness about 0.42, opaque);
  - a **solid underside disc**, so it never looks clear.
- **Pop or slam:** animate the lid's local position and rotation with `sin(PI*k)` for a hop that lands back.
- **Lid falling off a tipped tin:** at the release time, pose the tin as it was then (`setTinPose(DETACH)`), then `lid.matrixWorld.decompose(...)` into a world-space clone. Add screen-space gravity (`y -= g*k^2`) plus tumble.
- **Spilling contents:** take the mouth point and the out direction from `tin.matrixWorld` *every frame*. Each item starts at the mouth, slides out along the opening, then falls. Hide the matching items inside the tin as they leave.

## Bottle, can, tube, cup (lathe, template `"bottle"`)
Use `LatheGeometry(points, 96)` with a profile of `Vector2(radius, y)` from base to cap; read the profile off a side photo. The label is a separate cylinder band slightly larger than the body, with the label texture. Glass:
```js
MeshPhysicalMaterial({ transmission: 1, thickness: 0.3, roughness: 0.05, ior: 1.5 })
```
Test it early. If it looks muddy, fall back to the additive trick used for the film.

## Box, phone, device, card (template `"slab"`)
`RoundedBoxGeometry` from `three/addons/geometries/RoundedBoxGeometry.js`. Give each face its own material through a group, or a 6-material array on `BoxGeometry`, with the front photo, back photo and edge photos. For a hinged lid, nest the lid in a pivot group at the hinge edge and rotate the pivot.

## Small items dropping in: pouches, pills, cards, candy
- A soft pillow is `BoxGeometry(w,h,t,10,20,2)` with z scaled by `puff = (1-|x|^3)*(1-|y|^6)`, which gives a puffy middle and crimped ends.
- Each item gets:
  - a start point above the mouth;
  - a rest point inside;
  - a start time `t0 = DROP0 + i*GAP`;
  - gravity `k^2` over FALL;
  - a settle wobble `0.012*exp(-12dt)*sin(40dt)`.
- Seed everything with `rng(seed)`. Keep the rest points inside the open width at that height.
- Squeeze the item group in z by the open amount as the walls close.

## Fabric drape: pocket bulge, cloth over a product
A `PlaneGeometry(…, 120, 120)` rotated flat. Keep the flat positions, and each frame set `y = heightFn(x,z) * drape`.
- `heightFn` is a smoothstep mound for whatever is under the fabric, plus a thin ridge where a rim presses through.
- Fabric photo texture (denim works) plus a bump map, `DoubleSide`.
- View it from low (`rotation.x ≈ 0.42`) with a low grazing side light so the bump throws shade.

## Comparison layout (two cards)
Flat centered camera, so you can place objects by screen pixel:
```js
HALF_H = z*tan(FOV/2)
wx = (px/1080 - 0.5)*2*HALF_W
```
Put each product in a holder group for position, scale and roll, and keep yaw and pitch on the inner group. HTML cards and labels sit behind the canvas (the canvas is transparent with `alpha: true`).

## Lighting that worked
- `RoomEnvironment` PMREM, intensity 0.55 to 0.6.
- Hemisphere light, cool sky over a dark ground color, 1.1 (tint both toward the background color).
- Key light from top-left front, 2.3.
- Rim light from behind right, 2.0, tinted toward the background color.
- Top light into the mouth, 1.2.
- Renderer: ACES Filmic, exposure 0.95, sRGB output, `preserveDrawingBuffer: true`, pixel ratio 1.

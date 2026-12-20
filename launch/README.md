# Rehoboam motion graphics

This 24-second trailer uses trial 03 of the ten recorded validation draws. The three-step stock decline is taken from epochs 13 to 16 of the reference scenario. The win grid reads the ten actual comparisons from rehoboam_examples/watch.json. Shortfall totals count missing food or water once per person per epoch. The music is synthesized locally.

Install Node.js, @napi-rs/canvas, Python with NumPy, FFmpeg with libx264, and the Space Grotesk and DejaVu Sans Mono fonts. From the repository root run `bash launch/render.sh trailer.mp4` with a fresh output path. For a six-scene contact sheet source, `node launch/trailer.cjs --proof` writes PNGs to /tmp/shot0.png through /tmp/shot5.png.

[Play the challenge](https://kulraj69.github.io/vivarium/). The site serves demo/Rehoboam.html as index.html from the root of the gh-pages branch with a .nojekyll marker. After updating the source, regenerate the static case and verify the public copy matches it.

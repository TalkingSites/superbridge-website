# Superbridge brand backgrounds

**The brand background is Metro**: `backgrounds/sb-bg-metro.svg` (light) and `backgrounds/sb-bg-metro-night.svg` (dark).

Rooms on a dot grid. Every line leaves its room on a diagonal, then turns square for a longer run to its stop, and some lines share a trunk before splitting. Mostly five lines a room, never four. The field stays grey and calm; the platform colours gather in the bottom-right corner.

**Sign-in pages use Ember Login**: `backgrounds/sb-bg-metro-ember-login-light.svg`. Same Metro grammar, but the rooms glow in the brand oranges along the whole bottom edge, so they frame a centred card. The theme for it is `authentik/superbridge.css` (preview: `authentik/preview.html`).

Everything else in `backgrounds/` is exploration, kept for reference. Browse it all in `backgrounds.html`.

## Using it

```html
<link rel="stylesheet" href="assets/brand/tokens.css">
<body class="sb-bg-metro"> … </body>
```

Each SVG is 1920×1080 with `preserveAspectRatio="… slice"`. `tokens.css` crops toward the corner the colour gathers in (`background-position: 74% 74%`), so tall screens keep the colour.

## Regenerating

```
python3 generate.py
```

Seeded and standard library only, so output is byte-stable. Change a seed to reshuffle a layout, or a palette value to retune every background at once.

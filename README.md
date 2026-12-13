# Band 10 Faces

Three custom watch faces for the **Xiaomi Smart Band 10** (212x520), compiled to
`.bin` / `.face` files.

| Face | Style | What it shows |
|---|---|---|
| **Aura** | Modern, software-style | Soft navy glow, big white clock, date, steps / heart / battery rows, step-goal bar |
| **Glyph** | Nothing-style | Dot-matrix clock and date, red accent dot, dim edge dot column, steps and segmented battery bar |
| **Meridian** | Rolex-inspired analogue | Gold minute track wrapping the whole screen edge, applied hour markers, gold dauphine hands, red seconds, gold date |

## Building

Faces are described by [faces/gen/generate.py](faces/gen/generate.py), which
draws every asset with Pillow and writes `manifest.json` + `layout.json`.
[GitHub Actions](.github/workflows/build.yml) fetches the open-source
[band10-toolkit](https://github.com/utsabfdahal/band10-toolkit) packer, generates
the assets, validates and packages each face, and uploads the `.bin`/`.face`
files (plus previews) as a workflow artifact.

## Installing

- **Android**: open the Notify for Mi Band (or Gadgetbridge) app -> Watchface ->
  import the `.face` file -> sync to the band.
- **iPhone**: Mi Fitness does not accept custom faces; see the toolkit's
  [installation notes](https://github.com/utsabfdahal/band10-toolkit/blob/main/docs/installation.md).

`.face` and `.bin` are byte-identical; only the extension differs.

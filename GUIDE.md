# Theme Matrix function guide

Theme Matrix is one command with six subcommands. Two of them work anywhere:

- `themes`
- `lint`

Four need an Omarchy session:

- `run`
- `grid`
- `readme`
- `restore`

| Command | Needs a screen | Time |
|---|---|---|
| `themes` | no | instant |
| `lint` | no (CI-safe) | about 1 s |
| `run` | yes | about 30–40 s per theme, depending on the machine |
| `grid` | no (needs ImageMagick) | seconds |
| `readme` | no | instant |
| `restore` | yes | about 30 s |

## How contrast is judged

Contrast follows the WCAG 2.x ratio, the same one browsers' accessibility tools use:

- at least **4.5:1** is ok, and `--min-contrast` changes this threshold;
- **3.0 to 4.5** is a *warn*;
- below **3.0** is a *fail*.

The ratio runs from 1:1 (invisible) to 21:1 (black on white).

The ratio is computed two ways:

1. **Measured** (`run`): the ratio is taken from the screenshot. Theme Matrix takes the
   widget's background color, then the strongest text color among the pixels that make
   up most of the widget.
2. **Palette** (`lint`, and in every `run` report): Theme Matrix reads your QML and JS
   for `Color.*` roles and hardcoded `"#rrggbb"` colors. It looks each one up in every
   theme's `colors.toml` and `shell.toml`, using the same fallbacks as Omarchy's shell,
   and compares it with the surface it sits on. This catches states a screenshot didn't
   show, such as the urgent color.

Colors your plugin only **inherits** from Omarchy's `WidgetButton` (`bar.text`,
`bar.active`) are shown as *info* and never fail the check. They come from the theme
itself and affect every widget.

---

## `theme-matrix themes [--json]`

This lists every installed theme (built-in plus `~/.config/omarchy/themes`) with its
light or dark mode. It also shows the contrast of the theme's own text, accent, muted and
urgent colors against its bar.

*Use cases:*
- Pick which themes to test first: `--mode light` covers the few light themes, which is
  where most problems show up.
- Theme authors can check a new theme before sharing it. In 4.0.4, Miasma's urgent color
  is 2.3:1 and Solitude's is 2.78:1.
- Feed `--json` into your own scripts.

## `theme-matrix lint PLUGIN_DIR [options]`

This is the palette check with no screen needed. It prints the roles your code uses,
then every theme and role below target, then a summary. It exits with 1 if any of your
own colors fail.

Options:

- `--themes-dir DIR` checks the themes in DIR instead of the installed ones. You can
  repeat it, for example to add community themes.
- `--min-contrast R` sets the warn threshold (default 4.5).
- `--strict` fails on warnings too.
- `--json` prints machine-readable rows.

When `GITHUB_STEP_SUMMARY` is set, `lint` also writes a Markdown table to the job
summary.

*Use cases:*
- **CI gate:** the bundled GitHub Action runs this against Omarchy's latest themes on
  every push.
- **Choosing a color:** about to show secondary text in `Color.muted`? Lint first. Muted
  fails in 19 of the 22 built-in themes. `Color.bar.text` passes in all of them, and
  `Color.accent` only warns in three.
- **Hardcoded color audit:** finds `"#777777"`-style colors that ignore the theme.
- **Community themes:** `--themes-dir ~/themes-i-like` adds them to the check.

## `theme-matrix run PLUGIN_DIR [options]`

This is the main event. For every theme and bar position it:

1. backs up your theme, `shell.json` and plugin settings, and copies the plugin into
   `~/.config/omarchy/plugins` if it isn't installed there yet;
2. finds the widget. It places the widget at the start of the bar's right section and
   compares the bar with and without it. Flicker such as the clock ticking or icons
   redrawing is ignored, and it waits until two readings agree;
3. applies each theme with `omarchy-theme-set`, waits until the bar has finished
   redrawing, and screenshots the widget with a bit of bar around it;
4. flips the bar between positions, alternating the order so each theme needs only one
   switch;
5. restores everything, then writes `matrix.json`, `report.md`, `grid-<position>.png` and
   `shots/`.

Options:

| Option | What it does |
|---|---|
| `--themes 'Nord,Tokyo Night'` | only these themes |
| `--mode light\|dark\|all` | only light or only dark themes |
| `--positions top,left` | any of top, bottom, left, right |
| `--out DIR` | output folder (default `./theme-matrix-<plugin-id>`) |
| `--setup CMD`, `--teardown CMD` | run once before and after, e.g. to create demo data so the widget has something to show |
| `--context PX` | how much bar to show around the widget (default 48) |
| `--scale N` | grid zoom (default 2) |
| `--min-contrast R` | warn threshold |
| `--debug` | keep the frames used to find the widget in `OUT/debug/` |

It exits with 1 if any shot fails (below 3:1, or the widget is invisible).

*Use cases:*
- **Before publishing:** one run gives you the README grid and a list of themes to fix.
- **Widgets that hide when idle:** pass `--setup` to give them something to show:
  `--setup "later add 'in 2h' --cmd true --label Stand-up --quiet" --teardown "later cancel --all"`
- **Vertical bar check:** `--positions left,right` shows whether your text truncates or
  overflows on a 28 px bar.
- **A quick look:** `--themes 'Tokyo Night,White,Miasma'` covers a dark, a light and a
  low-contrast theme in about 2 minutes.
- **Theme authors:** run any widget against just your theme to see how plugins will look
  in it.

## `theme-matrix grid OUT_DIR [--scale N]`

This rebuilds the grids and `report.md` from an earlier run's `matrix.json` and
screenshots, without re-shooting.

*Use cases:*
- A bigger zoom for a blog post: `--scale 3`.
- Regenerate after editing `matrix.json`, for example to drop a theme you don't support.

## `theme-matrix readme OUT_DIR README.md`

This inserts (or updates) a block in your README between
`<!-- theme-matrix:start -->` and `<!-- theme-matrix:end -->`. The block holds the grid
images and a one-line summary: how many themes, which positions, and the lowest
contrast. Running it again replaces the block, so it never duplicates.

*Use case:* keep your README's screenshots honest after every release. Run `run`, then
`readme`, then commit.

## `theme-matrix restore`

This puts back the theme, `shell.json` (bar position, layout, plugin settings) and
removes a temporarily copied plugin, if a run was killed before it could clean up. If
there's nothing to restore it says so.

*Use case:* your laptop slept or the terminal closed mid-run. `run` refuses to start
again until you restore.

---

## The GitHub Action (`action.yml`)

```yaml
- uses: tylergbrown/omarchy-theme-matrix@v0.1.0
  with:
    plugin-path: .          # folder with manifest.json
    omarchy-ref: master     # Omarchy branch or tag to take the themes from
    min-contrast: "4.5"
    strict: "false"         # "true" also fails on warnings
    extra-themes: ""        # optional folder of more themes
```

The action sparse-clones only `themes/` from `basecamp/omarchy` and runs `lint`. A copy
of the workflow is in `examples/workflows/theme-matrix.yml`.

*Use cases:*
- Block a pull request that switches your label to `Color.muted`.
- Pin `omarchy-ref` to a release tag to test against what your users actually have.

## The demo widget (`examples/swatch-widget`)

This is a tiny bar widget that draws Txt, Acc, Mut and Urg in their theme colors, and
stacks them on a vertical bar.

*Use cases:*
- Try Theme Matrix before pointing it at your own plugin.
- Compare color roles across themes in one picture.

## Known limits

- **Only bar widgets are screenshotted.** Panels, overlays and services get `lint` only.
- **The widget is measured at the start of the right section.** A widget that looks
  different in the center section (for example because of hover-reveal) isn't captured
  there.
- **Hover and click states aren't shot.** The cursor is moved away first. The palette
  check covers the urgent role.
- **Transparent bars:** the measurement uses whatever the wallpaper shows behind the
  widget, and the palette check assumes an opaque bar.
- **Runs are slow under software emulation.** A software-emulated VM takes about 35 s
  per theme. Real hardware is faster, but theme switches still restart parts of the
  desktop.
- **Your desktop changes while it runs.** It switches themes and moves the bar, so
  don't use the machine during a run, and close full-screen apps first.

# Theme Matrix: see your Omarchy plugin under every theme

**Theme Matrix** is a tool for Omarchy 4 plugin authors. It puts your bar widget through
every installed theme, light and dark, with the bar on top and on the side. It
screenshots each one, measures text contrast from the pixels, and gives you:

- a **screenshot grid** you can paste into your README;
- a **report** listing every theme where your widget is hard to read;
- a **GitHub Action** that fails a pull request when a color stops being readable in
  some theme.

![A demo widget under all 22 Omarchy themes on a top bar](samples/01-grid-top.png)

The demo above is `examples/swatch-widget`. It draws one sample of each color role:
**Txt**, **Acc**(ent), **Mut**(ed) and **Urg**(ent). The grid shows straight away that
*muted* text nearly disappears in most themes.

It works on real plugins too. Here is Later's countdown under every light theme, run
with `--setup` so the widget has a job to show:

![Later's bar countdown under the five light themes](samples/04-later-light-themes.png)

## Why

There are 22 built-in themes and many more community ones. Most authors test in
the one theme they use. Theme Matrix shows you all of them in one picture, and the CI
check keeps it that way.

## Install

```bash
git clone https://github.com/tylergbrown/omarchy-theme-matrix ~/.local/share/theme-matrix
ln -s ~/.local/share/theme-matrix/bin/theme-matrix ~/.local/bin/theme-matrix
```

It needs Omarchy 4 with the shell plugin system (4.0.3 or later). The tools it uses
(`grim`, `magick`, `hyprctl`, Python 3) come with Omarchy. It's a single Python file
and needs no extra packages.

## Quick start

```bash
theme-matrix lint ~/code/my-widget        # 1 second: palette check, no screen needed
theme-matrix run  ~/code/my-widget        # about 15 min: every theme, top and left bar
theme-matrix readme theme-matrix-my.widget ~/code/my-widget/README.md
```

`run` puts your theme, bar position and plugin settings back exactly as they were when
it finishes, even if you press Ctrl+C. If anything was left behind, `theme-matrix restore`
fixes it.

### GitHub Action

```yaml
# .github/workflows/theme-matrix.yml
on: [push, pull_request]
jobs:
  contrast:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: tylergbrown/omarchy-theme-matrix@v0.1.0
```

The action checks the colors your QML uses against every theme in Omarchy's repo and
writes a table to the job summary.

Every command, option and use case is in **[GUIDE.md](GUIDE.md)**.

## Status

This is version 0.1.0. It was tested on Omarchy 4.0.4 (stable) with Hyprland 0.56.2,
running in a software-emulated VM. It screenshots **bar widgets**. Panels and other
plugin kinds get the palette `lint` only for now.

## License

MIT. See [LICENSE](LICENSE).

# helide-web

helide (hx) in the browser, made for the iPad. It runs on a Linux machine you own, next to your code, and the browser reaches it over your own network, for example Tailscale. It is not meant to be open to the internet: whoever reaches the page has a shell on that machine.

How it fits together: ttyd serves its own page (xterm.js), with a few additions, from dist/index.html, and runs deploy/attach.sh for every visit. attach.sh attaches to one hx kept alive by dtach, so closing the tab or the iPad sleeping loses nothing, then sends hx SIGCONT. On SIGCONT hx re-sends its terminal modes (alternate screen, mouse, paste, kitty keys) and redraws the whole screen, the same as after Ctrl+Z. Fonts, the icon and the manifest come from a small server on 127.0.0.1:7689 (deploy/assets-server.py), which also takes uploads of pasted images. A reverse proxy in front sends / to ttyd (127.0.0.1:7682) and /assets to that server.

What the additions do (src/head.html, src/helide.js; vendor/ is ttyd 1.7.7's page, MIT):
- Ctrl+digit goes out as a kitty key (CSI 49;5u for Ctrl+1); xterm.js has no encoding for it. helix-web.toml forces kitty keys on, since xterm.js does not answer helix's kitty query. So helide's Ctrl+1 to Ctrl+5 panels work as on the desktop.
- Cmd+. is Escape. Ctrl+[ is Escape anyway; on the iPad, Caps Lock can be mapped to Escape.
- Pasting an image (a screenshot, a photo) uploads it to ~/.local/share/helide-web/uploads on the server (kept 7 days, at most 25 MB) and pastes its path at the cursor instead, wherever that is: an agent pane, the shell, helide. claude and opencode attach an image path pasted like that. Text on the clipboard still pastes as text. There is no image viewer: helide-web is a terminal.
- OSC 52 copies go to the clipboard; when iPadOS refuses, a "tap to copy" note appears. helix-web.toml pins clipboard-provider to termcode, and run.sh drops DISPLAY and WAYLAND_DISPLAY, in case the server also runs a desktop.
- Tap clicks and a swipe scrolls hx.
- Fits the terminal again after ttyd's font and line-height settings arrive, and after coming back to the app.
- Pins the page so Safari cannot scroll it when the terminal takes focus; PWA tags, icon and the Monaspice font.
- ?debug=1 shows key events in the corner and logs them to $XDG_RUNTIME_DIR/helide-web-assets.log on the server.

One device at a time: the terminal has one size, the last device to connect or resize sets it. A second device sees "open on another device" and tries again.

The web version has its own theme, paper (themes/gen.py writes themes/web-paper.toml and src/themes.json; build.sh turns the latter into dist/theme.json for ttyd -t), and its own helix config, deploy/helix-web.toml.

## Install

The server needs helide's hx, ttyd 1.7.7, dtach and python3 on its PATH (~/.local/bin counts). Building needs python3 with fontTools and Monaspice Nerd Font installed; set MONASPICE_DIR if its OTF files are not in /usr/share/fonts/OTF.

```
./build.sh
mkdir -p ~/.local/share/helide-web/app ~/.config/helix/themes ~/.config/systemd/user
cp -r dist deploy/run.sh deploy/attach.sh deploy/assets-server.py deploy/helix-web.toml ~/.local/share/helide-web/app/
cp themes/web-paper.toml ~/.config/helix/themes/
cp deploy/helide-web.service ~/.config/systemd/user/
systemctl --user daemon-reload && systemctl --user enable --now helide-web
```

Settings go in ~/.config/helide-web/env, one per line: HELIDE_ROOT (the folder hx opens, your home by default), HELIDE_PORT (7682), HELIDE_ASSETS_PORT (7689), HELIDE_SOCK (the dtach socket). Restart the service after changing them; that ends the running hx, so save first.

With Tailscale, serve both on one HTTPS port of the tailnet:

```
tailscale serve --bg --https=8445 http://127.0.0.1:7682
tailscale serve --bg --https=8445 --set-path=/assets http://127.0.0.1:7689/
```

On the iPad: open the page in Safari, Share, Add to Home Screen. Map Caps Lock to Escape in Settings, General, Keyboard, Hardware Keyboard, Modifier Keys.

To test changes, run a second copy with its own HELIDE_PORT, HELIDE_ASSETS_PORT, HELIDE_SOCK and HELIDE_ROOT, not the one you work in: a test attaches to the running hx and resizes it.

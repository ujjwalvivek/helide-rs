# Helide media

Helide's logo, wordmark and icons. The green set is the main one, the same as the website's.
Everything here comes from build.py; change the colours or shapes there and run it again with
`python3 media/build.py` (it needs rsvg-convert and ImageMagick). It also refreshes the copies
in www/, book/theme/ and contrib/.

The mark is Helix's helix glyph turned 45 degrees. The wordmark draws the welcome screen's block
letters cell by cell, so the two always match.

| File | Use |
|---|---|
| svg/helide.svg | Main icon: the mark in a square frame on dark green |
| svg/helide-mark.svg | Without the frame, filling the square, for places that round corners themselves (iOS, web app icons) |
| svg/helide-wordmark.svg | Wordmark for dark backgrounds, transparent |
| svg/helide-wordmark-light.svg | Wordmark for light backgrounds, transparent |
| svg/helide-glyph.svg | One-colour icon for monochrome icon themes: the mark in a 1 px square frame, middle left empty, pixel art in a 22 px box so it stays crisp in panels; takes the desktop's text colour (KDE ColorScheme-Text), green elsewhere |
| svg/helide-amethyst*.svg | The same set in datacenter's amethyst colours |
| png/helide-{16..1024}.png | The main icon at the usual sizes |
| png/helide-mark-{180,512,1024}.png | The frameless icon (180 is the iOS home screen size) |
| png/helide-wordmark.png | The wordmark as a PNG, 1032 px wide |
| helide.ico, helide-amethyst.ico | Windows icons, 16 to 256 px |

Colours: green #67e4b0 with #2f8f6b on #091610; amethyst #c98ae6 with #5a4a70 on #0a0017;
light-background wordmark #0c463c with #57a174.

The first Helide, the Windows app, keeps its own purple, rounded icon in its own repository.

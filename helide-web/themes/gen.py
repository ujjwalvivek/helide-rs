# Makes the web-only helix themes (web-*.toml) and src/themes.json for the page.
# Scopes come from base.toml (datacenter's role mapping); only the palette changes.
import json, re, pathlib
here = pathlib.Path(__file__).parent

SPECS = {
  # Off-white with a little cream; picked 2026-12-03 over lantern, tidewater, graphite.
  'paper':     dict(bg='#f8f1e3', fg='#2b2620', muted='#6f665a', outline='#9c9183',
                    primary='#9a3b26', secondary='#2f5f8a', tertiary='#4f7a3a',
                    error='#b3261e', warning='#8a6200', info='#2f5f8a', hint='#4f7a3a', plus='#3f7a2a'),
}

def rgb(h): return [int(h[i:i+2], 16) for i in (1, 3, 5)]
def hexc(c): return '#' + ''.join(f'{max(0, min(255, round(v))):02x}' for v in c)
def mix(a, b, t): return hexc([x + (y - x) * t for x, y in zip(rgb(a), rgb(b))])

def roles(s):
    bg, fg = s['bg'], s['fg']
    r = dict(background=bg, surface=bg, onBackground=fg, onSurface=fg,
             onSurfaceVariant=s['muted'], outline=s['outline'], outlineVariant=mix(bg, s['outline'], .6),
             surfaceVariant=mix(bg, fg, .12),
             surfaceContainerLowest=mix(bg, fg, .03), surfaceContainerLow=mix(bg, fg, .06),
             surfaceContainer=mix(bg, fg, .09), surfaceContainerHigh=mix(bg, fg, .13),
             surfaceContainerHighest=mix(bg, fg, .17))
    for k in ('primary', 'secondary', 'tertiary', 'error'):
        c = s[k]; K = k[0].upper() + k[1:]
        r[k] = c; r['on' + K] = bg
        r[k + 'Container'] = mix(bg, c, .30); r['on' + K + 'Container'] = mix(fg, c, .15)
    r['surfaceTint'] = s['primary']
    for k in ('warning', 'info', 'hint', 'plus'): r[k] = s[k]
    r['delta'] = s['info']
    return r

base = (here / 'base.toml').read_text()
scopes = base.split('[palette]')[0]
scopes = re.sub(r'\A(#.*\n)+', '', scopes)
page = {}
for name, s in SPECS.items():
    r = roles(s)
    pal = '\n'.join(f'{k} = "{v}"' for k, v in r.items())
    (here / f'web-{name}.toml').write_text(
        f'# helide-web theme "{name}": made by themes/gen.py, edit SPECS there.\n'
        f'# Scope mapping from datacenter\'s uv-native-amethyst.toml.\n\n{scopes}[palette]\n{pal}\n')
    light = sum(rgb(s['bg'])) > 384
    ansi = [mix(s['bg'], s['fg'], .18), s['error'], s['plus'], s['warning'], s['info'], s['primary'], s['tertiary'], mix(s['bg'], s['fg'], .75)]
    bright = [s['outline']] + [mix(c, s['fg'] if not light else s['bg'], .25) for c in ansi[1:7]] + [s['fg']]
    names = ['black', 'red', 'green', 'yellow', 'blue', 'magenta', 'cyan', 'white']
    t = dict(background=s['bg'], foreground=s['fg'], cursor=s['primary'], cursorAccent=s['bg'],
             selectionBackground=r['primaryContainer'], selectionForeground=r['onPrimaryContainer'])
    for n, c in zip(names, ansi): t[n] = c
    for n, c in zip(names, bright): t['bright' + n[0].upper() + n[1:]] = c
    page[name] = dict(term=t, panel=r['surfaceContainerLow'], edge=s['outline'])
(here.parent / 'src' / 'themes.json').write_text(json.dumps(page, indent=1) + '\n')
print('wrote', ', '.join(page))

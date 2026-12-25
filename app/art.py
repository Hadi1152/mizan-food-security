"""الرسوم المتجهة: حقل القمح والسنبلة."""
import random


def _ear(x, y, s, a):
    g = ""
    for i in range(7):
        t = -i * 11
        g += (f'<path d="M0 {t}c-11-3-12-13-7-19c7 4 9 11 7 19z" fill="#E0A100"/>'
              f'<path d="M0 {t}c11-3 12-13 7-19c-7 4-9 11-7 19z" fill="#F4C430"/>'
              f'<path d="M-6 {t - 16}l-9-25M6 {t - 16}l9-25" stroke="#D59A08"/>')
    return (f'<g transform="translate({x:.0f} {y:.0f}) rotate({a:.1f}) scale({s:.2f})">'
            '<path d="M0 0C2 60 0 120-4 260" stroke="#B98A0C" stroke-width="3.5" fill="none"/>'
            '<path d="M0 95c22-10 38-34 42-62c-24 12-38 32-42 62z" fill="#8FAE3A"/>'
            f'{g}<path d="M0-77c-7-8-6-17 0-24c6 7 7 16 0 24z" fill="#F4C430"/></g>')


def field():
    r = random.Random(42)
    far = "".join(_ear(i * 27 + r.random() * 14 - 10, 312 + r.random() * 14, .42 + r.random() * .08, r.random() * 14 - 7)
                  for i in range(46))
    near = "".join(_ear(i * 58 + r.random() * 26 - 10, 366 + r.random() * 30 - (24 if i < 9 else 0),
                        .86 + r.random() * .2, r.random() * 16 - 8) for i in range(22))
    return ('<svg viewBox="0 0 1200 450" preserveAspectRatio="xMidYMax slice" aria-hidden="true"><defs>'
            '<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#A9DBF6"/><stop offset=".7" stop-color="#F8FBEE"/></linearGradient>'
            '<linearGradient id="gold" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#F8D658"/><stop offset="1" stop-color="#E3AC1C"/></linearGradient></defs>'
            '<rect width="1200" height="450" fill="url(#sky)"/><circle cx="215" cy="115" r="46" fill="#FFDA4F"/>'
            '<path d="M0 262C160 209 300 226 470 244S820 199 1200 240V450H0z" fill="#AEDDAE"/>'
            '<path d="M0 286C240 244 420 262 640 270S1000 240 1200 266V450H0z" fill="#46A65B"/>'
            '<path d="M0 312C260 280 520 300 760 294S1080 284 1200 294V450H0z" fill="url(#gold)"/>'
            f'{far}<path d="M0 379C300 354 700 366 1200 356V450H0z" fill="#EDB92E"/>{near}</svg>')


def gauge(percent):
    """سنبلة تمتلئ من الأسفل بحسب نسبة الاكتفاء. الرقم يُكتب أسفلها."""
    g = aw = ""
    for i in range(9):
        y, s = 330 - i * 27, 1 - (i - 6) * .13 if i > 6 else 1
        for d in (-1, 1):
            g += (f'<path d="M120 {y}c{d * 46 * s:.1f} -4 {d * 58 * s:.1f} -34 {d * 38 * s:.1f} -56'
                  f'c{-d * 30 * s:.1f} 8 {-d * 42 * s:.1f} 30 {-d * 38 * s:.1f} 56z"/>')
            if i > 1:
                aw += f'M{120 + d * 37 * s:.1f} {y - 50}L{120 + d * (37 * s + 20):.1f} {max(6, y - 100)}'
    g += '<path d="M120 100c-20-14-18-30 0-48c18 18 20 34 0 48z"/>'
    top = 330 - 278 * min(max(percent, 0), 100) / 100
    return (f'<svg viewBox="0 0 240 400" role="img" aria-label="سنبلة ممتلئة بنسبة {percent:.0f}%"><defs><clipPath id="cl">'
            f'<rect y="{top:.1f}" width="240" height="400"/></clipPath></defs>'
            f'<path d="{aw}M120 54V6" stroke="#D9B64A" stroke-width="1.6" fill="none"/>'
            '<path d="M120 330C121 355 119 375 114 398" stroke="#8FAE3A" stroke-width="6" fill="none" stroke-linecap="round"/>'
            f'<g fill="#F3E6BC" stroke="#FFF8E1" stroke-width="2.5">{g}</g>'
            f'<g fill="#E0A100" stroke="#FFF8E1" stroke-width="2.5" clip-path="url(#cl)">{g}</g></svg>')

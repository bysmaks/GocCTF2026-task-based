import html


def make_hero_svg(title: str, subtitle: str, accent: str, footer: str) -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="630" viewBox="0 0 1200 630">
  <defs>
    <linearGradient id="bg" x1="0" x2="1" y1="0" y2="1">
      <stop offset="0%" stop-color="#111728" />
      <stop offset="100%" stop-color="{accent}" />
    </linearGradient>
  </defs>
  <rect width="1200" height="630" fill="url(#bg)" />
  <circle cx="915" cy="220" r="146" fill="rgba(255,255,255,0.10)" />
  <rect x="116" y="116" width="438" height="390" rx="48" fill="rgba(5,10,18,0.28)" />
  <text x="120" y="208" fill="#ffffff" font-family="Verdana, sans-serif" font-size="76" font-weight="700">{html.escape(title)}</text>
  <text x="120" y="284" fill="#ffd047" font-family="Verdana, sans-serif" font-size="34">{html.escape(subtitle)}</text>
  <text x="120" y="560" fill="#d6dcef" font-family="Verdana, sans-serif" font-size="18">{html.escape(footer)}</text>
</svg>"""


def make_logo_svg(label: str, accent: str) -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="320" height="320" viewBox="0 0 320 320">
  <rect width="320" height="320" rx="64" fill="#111728" />
  <circle cx="160" cy="160" r="110" fill="{accent}" />
  <text x="160" y="178" fill="#0c1020" font-family="Verdana, sans-serif" font-size="40" font-weight="700" text-anchor="middle">{html.escape(label)}</text>
</svg>"""

import base64
import html


def ensure_svg(data: bytes, content_type: str) -> bytes:
    if "image/svg+xml" in content_type.lower():
        return data
    prefix = data[:256].decode(errors="ignore").lstrip()
    if prefix.startswith("<svg") or prefix.startswith("<?xml"):
        return data
    raise ValueError("renderer only accepts SVG assets")


def to_data_uri(svg_bytes: bytes) -> str:
    encoded = base64.b64encode(svg_bytes).decode()
    return f"data:image/svg+xml;base64,{encoded}"


def compose_banner(title: str, price: str, background_svg: bytes, logo_svg: bytes | None) -> str:
    bg_uri = to_data_uri(background_svg)
    logo_fragment = ""
    if logo_svg:
        logo_fragment = (
            f'<image href="{to_data_uri(logo_svg)}" x="930" y="42" width="200" height="200" '
            'preserveAspectRatio="xMidYMid meet" />'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="630" viewBox="0 0 1200 630">
  <rect width="1200" height="630" fill="#0e1223" />
  <image href="{bg_uri}" x="0" y="0" width="1200" height="630" preserveAspectRatio="xMidYMid slice" />
  <rect x="48" y="410" width="520" height="158" rx="26" fill="rgba(8,12,24,0.82)" />
  <text x="80" y="478" fill="#f8fbff" font-family="Verdana, sans-serif" font-size="52" font-weight="700">{html.escape(title)}</text>
  <text x="80" y="542" fill="#ffd047" font-family="Verdana, sans-serif" font-size="40" font-weight="700">{html.escape(price)}</text>
  {logo_fragment}
</svg>"""

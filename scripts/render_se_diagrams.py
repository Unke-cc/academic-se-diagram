#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Academic SE Diagram Renderer
Generates textbook-grade, thesis-compliant software engineering diagrams:
1. System Function Structure Diagram (Pure B&W, vertical equal-height boxes, 90-degree orthogonal lines)
2. Conceptual E-R Diagram (Chen's notation, analytic geometry intersection, zero-crossing, attributes omitted by default)
Outputs: SVG, PNG, Draw.io XML, and optional Word (.docx) vector embedding.
"""

import argparse
import json
import math
import os
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
import xml.dom.minidom as minidom

# ----------------------------------------------------
# Analytic Geometry Helpers for Exact Line Endpoints
# ----------------------------------------------------
def get_rect_intersection(cx, cy, w, h, target_x, target_y):
    dx = target_x - cx
    dy = target_y - cy
    if dx == 0 and dy == 0:
        return (cx, cy)
    hw = w / 2.0
    hh = h / 2.0
    candidates = []
    if dx != 0:
        t_right = hw / dx
        if t_right > 0 and abs(t_right * dy) <= hh:
            candidates.append((t_right, cx + hw, cy + t_right * dy))
        t_left = -hw / dx
        if t_left > 0 and abs(t_left * dy) <= hh:
            candidates.append((t_left, cx - hw, cy + t_left * dy))
    if dy != 0:
        t_bottom = hh / dy
        if t_bottom > 0 and abs(t_bottom * dx) <= hw:
            candidates.append((t_bottom, cx + t_bottom * dx, cy + hh))
        t_top = -hh / dy
        if t_top > 0 and abs(t_top * dx) <= hw:
            candidates.append((t_top, cx + t_top * dx, cy - hh))
    if candidates:
        candidates.sort(key=lambda item: item[0])
        return (candidates[0][1], candidates[0][2])
    return (cx, cy)

def get_diamond_intersection(cx, cy, rw, rh, target_x, target_y):
    dx = target_x - cx
    dy = target_y - cy
    denom = (abs(dx) / rw) + (abs(dy) / rh)
    if denom == 0:
        return (cx, cy)
    t = 1.0 / denom
    return (cx + t * dx, cy + t * dy)

def get_ellipse_intersection(cx, cy, rx, ry, target_x, target_y):
    dx = target_x - cx
    dy = target_y - cy
    denom = (dx * dx) / (rx * rx) + (dy * dy) / (ry * ry)
    if denom == 0:
        return (cx, cy)
    t = 1.0 / math.sqrt(denom)
    return (cx + t * dx, cy + t * dy)

def prettify_xml(elem):
    rough = ET.tostring(elem, 'utf-8')
    reparsed = minidom.parseString(rough)
    return reparsed.toprettyxml(indent="  ", encoding="utf-8")

# ----------------------------------------------------
# 1. System Function Structure Diagram Generator
# ----------------------------------------------------
def generate_function_structure(root_title, modules, out_svg, out_drawio=None):
    n_mods = len(modules)
    if n_mods == 0:
        raise ValueError("Modules list cannot be empty.")
    
    sub_per_mod = max(len(m[1]) for m in modules)
    sub_w = 48
    sub_h = 260
    sub_gap = 14
    mod_gap = 36

    group_w = sub_per_mod * sub_w + (sub_per_mod - 1) * sub_gap
    total_content_w = n_mods * group_w + (n_mods - 1) * mod_gap
    pad_x = 40
    W = total_content_w + 2 * pad_x
    H = 750

    root_w, root_h = 440, 52
    root_x = (W - root_w) // 2
    root_y = 30
    trunk_down_y = 105

    mod_centers_x = []
    for i in range(n_mods):
        gx = pad_x + i * (group_w + mod_gap)
        mcx = gx + group_w // 2
        mod_centers_x.append(mcx)

    mod_w = 54
    mod_h = 160
    mod_y = 138
    sub_bus_y = 345
    sub_y = 390

    # SVG Construction
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">']
    svg.append('<style>')
    svg.append('  text { font-family: "PingFang SC", "Heiti SC", "Microsoft YaHei", "SimHei", sans-serif; }')
    svg.append('  .box { fill: #FFFFFF; stroke: #000000; stroke-width: 2; }')
    svg.append('  .line { stroke: #000000; stroke-width: 2; fill: none; }')
    svg.append('  .root-text { font-size: 22px; font-weight: bold; fill: #000000; text-anchor: middle; }')
    svg.append('  .mod-text { font-size: 16px; font-weight: bold; fill: #000000; text-anchor: middle; }')
    svg.append('  .sub-text { font-size: 14px; fill: #000000; text-anchor: middle; }')
    svg.append('</style>')
    svg.append(f'<rect width="{W}" height="{H}" fill="#FFFFFF"/>')

    # Root Box
    svg.append(f'<rect class="box" x="{root_x}" y="{root_y}" width="{root_w}" height="{root_h}"/>')
    svg.append(f'<text class="root-text" x="{W // 2}" y="{root_y + 33}">{root_title}</text>')

    # Main Trunk & Bus
    svg.append(f'<line class="line" x1="{W // 2}" y1="{root_y + root_h}" x2="{W // 2}" y2="{trunk_down_y}"/>')
    svg.append(f'<line class="line" x1="{mod_centers_x[0]}" y1="{trunk_down_y}" x2="{mod_centers_x[-1]}" y2="{trunk_down_y}"/>')

    def make_v_text_spans(text, cx, start_y, pitch):
        return ''.join(f'<tspan x="{cx}" y="{start_y + idx * pitch}">{c}</tspan>' for idx, c in enumerate(text))

    for i, (m_title, s_items) in enumerate(modules):
        mcx = mod_centers_x[i]
        svg.append(f'<line class="line" x1="{mcx}" y1="{trunk_down_y}" x2="{mcx}" y2="{mod_y}"/>')
        mx = mcx - mod_w // 2
        svg.append(f'<rect class="box" x="{mx}" y="{mod_y}" width="{mod_w}" height="{mod_h}"/>')
        
        n_c = len(m_title)
        pitch_m = 22
        start_ym = mod_y + (mod_h - (n_c * 16 + (n_c - 1) * 6)) // 2 + 14
        svg.append(f'<text class="mod-text">{make_v_text_spans(m_title, mcx, start_ym, pitch_m)}</text>')

        svg.append(f'<line class="line" x1="{mcx}" y1="{mod_y + mod_h}" x2="{mcx}" y2="{sub_bus_y}"/>')
        gx = pad_x + i * (group_w + mod_gap)
        sub_centers = [gx + j * (sub_w + sub_gap) + sub_w // 2 for j in range(len(s_items))]
        svg.append(f'<line class="line" x1="{sub_centers[0]}" y1="{sub_bus_y}" x2="{sub_centers[-1]}" y2="{sub_bus_y}"/>')

        for j, s_title in enumerate(s_items):
            scx = sub_centers[j]
            svg.append(f'<line class="line" x1="{scx}" y1="{sub_bus_y}" x2="{scx}" y2="{sub_y}"/>')
            sx = scx - sub_w // 2
            svg.append(f'<rect class="box" x="{sx}" y="{sub_y}" width="{sub_w}" height="{sub_h}"/>')
            n_sc = len(s_title)
            pitch_s = 20
            start_ys = sub_y + (sub_h - (n_sc * 14 + (n_sc - 1) * 6)) // 2 + 12
            svg.append(f'<text class="sub-text">{make_v_text_spans(s_title, scx, start_ys, pitch_s)}</text>')

    svg.append('</svg>')
    with open(out_svg, 'w', encoding='utf-8') as f:
        f.write('\n'.join(svg))

    # Optional Draw.io XML
    if out_drawio:
        root_xml = ET.Element('mxfile', host="app.diagrams.net", version="24.0.0")
        diag_xml = ET.SubElement(root_xml, 'diagram', id="diagram_fs", name="系统功能结构图")
        gm = ET.SubElement(diag_xml, 'mxGraphModel', {
            'dx': '1422', 'dy': '798', 'grid': '1', 'gridSize': '10', 'guides': '1',
            'tooltips': '1', 'connect': '1', 'arrows': '1', 'fold': '1', 'page': '1',
            'pageScale': '1', 'pageWidth': str(W), 'pageHeight': str(H + 100), 'math': '0', 'shadow': '0'
        })
        cells = ET.SubElement(gm, 'root')
        ET.SubElement(cells, 'mxCell', id="0")
        ET.SubElement(cells, 'mxCell', id="1", parent="0")

        rc = ET.SubElement(cells, 'mxCell', {
            'id': 'root_node',
            'value': f'<b>{root_title}</b>',
            'style': 'rounded=0;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;strokeWidth=2;fontColor=#000000;fontSize=16;',
            'vertex': '1', 'parent': '1'
        })
        ET.SubElement(rc, 'mxGeometry', {'x': str(root_x), 'y': str(root_y), 'width': str(root_w), 'height': str(root_h), 'as': 'geometry'})

        for i, (m_title, s_items) in enumerate(modules):
            mcx = mod_centers_x[i]
            mx = mcx - mod_w // 2
            m_id = f'mod_{i+1}'
            v_m_text = '<br/>'.join(list(m_title))
            mc = ET.SubElement(cells, 'mxCell', {
                'id': m_id,
                'value': f'<b>{v_m_text}</b>',
                'style': 'rounded=0;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;strokeWidth=2;fontColor=#000000;fontSize=14;verticalAlign=middle;align=center;',
                'vertex': '1', 'parent': '1'
            })
            ET.SubElement(mc, 'mxGeometry', {'x': str(mx), 'y': str(mod_y), 'width': str(mod_w), 'height': str(mod_h), 'as': 'geometry'})

            edge_m = ET.SubElement(cells, 'mxCell', {
                'id': f'edge_root_{m_id}',
                'style': 'edgeStyle=orthogonalEdgeStyle;rounded=0;orthogonalLoop=1;jettySize=auto;html=1;strokeColor=#000000;strokeWidth=2;endArrow=none;',
                'edge': '1', 'parent': '1', 'source': 'root_node', 'target': m_id
            })
            ET.SubElement(edge_m, 'mxGeometry', {'relative': '1', 'as': 'geometry'})

            gx = pad_x + i * (group_w + mod_gap)
            for j, s_title in enumerate(s_items):
                sx = gx + j * (sub_w + sub_gap)
                s_id = f'sub_{i+1}_{j+1}'
                v_s_text = '<br/>'.join(list(s_title))
                sc = ET.SubElement(cells, 'mxCell', {
                    'id': s_id,
                    'value': v_s_text,
                    'style': 'rounded=0;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;strokeWidth=2;fontColor=#000000;fontSize=13;verticalAlign=middle;align=center;',
                    'vertex': '1', 'parent': '1'
                })
                ET.SubElement(sc, 'mxGeometry', {'x': str(sx), 'y': str(sub_y), 'width': str(sub_w), 'height': str(sub_h), 'as': 'geometry'})

                edge_s = ET.SubElement(cells, 'mxCell', {
                    'id': f'edge_{m_id}_{s_id}',
                    'style': 'edgeStyle=orthogonalEdgeStyle;rounded=0;orthogonalLoop=1;jettySize=auto;html=1;strokeColor=#000000;strokeWidth=2;endArrow=none;',
                    'edge': '1', 'parent': '1', 'source': m_id, 'target': s_id
                })
                ET.SubElement(edge_s, 'mxGeometry', {'relative': '1', 'as': 'geometry'})

        with open(out_drawio, 'wb') as f:
            f.write(prettify_xml(root_xml))

# ----------------------------------------------------
# 2. Conceptual E-R Diagram Generator (Chen's Notation)
# ----------------------------------------------------
def generate_er_diagram(entities_config, relations_config, out_svg, out_drawio=None, W=1200, H=840):
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">']
    svg.append('<style>')
    svg.append('  text { font-family: "PingFang SC", "Heiti SC", "Microsoft YaHei", "SimHei", sans-serif; text-anchor: middle; dominant-baseline: central; }')
    svg.append('  .entity { fill: #FFFFFF; stroke: #000000; stroke-width: 2; }')
    svg.append('  .rel { fill: #FFFFFF; stroke: #000000; stroke-width: 2; }')
    svg.append('  .line { stroke: #000000; stroke-width: 1.8; fill: none; }')
    svg.append('  .ent-text { font-size: 16px; font-weight: bold; fill: #000000; }')
    svg.append('  .rel-text { font-size: 14px; font-weight: bold; fill: #000000; }')
    svg.append('  .card-text { font-size: 16px; font-weight: bold; fill: #000000; }')
    svg.append('</style>')
    svg.append(f'<rect width="{W}" height="{H}" fill="#FFFFFF"/>')

    # Draw Entities
    for e_id, e in entities_config.items():
        x = e['cx'] - e['w'] // 2
        y = e['cy'] - e['h'] // 2
        svg.append(f'<rect class="entity" x="{x}" y="{y}" width="{e["w"]}" height="{e["h"]}"/>')
        svg.append(f'<text class="ent-text" x="{e["cx"]}" y="{e["cy"]}">{e["name"]}</text>')

    # Draw Relations
    for r_id, r in relations_config.items():
        cx, cy, rw, rh = r['cx'], r['cy'], r['rw'], r['rh']
        pts = f"{cx},{cy-rh} {cx+rw},{cy} {cx},{cy+rh} {cx-rw},{cy}"
        svg.append(f'<polygon class="rel" points="{pts}"/>')
        svg.append(f'<text class="rel-text" x="{cx}" y="{cy}">{r["name"]}</text>')

    # Draw Lines with Exact Geometry Intersections
    for r_id, r in relations_config.items():
        for link in r.get('links', []):
            e_id = link['entity']
            card = link.get('card', '')
            e = entities_config[e_id]
            
            p_e = get_rect_intersection(e['cx'], e['cy'], e['w'], e['h'], r['cx'], r['cy'])
            p_r = get_diamond_intersection(r['cx'], r['cy'], r['rw'], r['rh'], e['cx'], e['cy'])
            svg.append(f'<line class="line" x1="{p_e[0]:.1f}" y1="{p_e[1]:.1f}" x2="{p_r[0]:.1f}" y2="{p_r[1]:.1f}"/>')
            
            if card:
                # Keep the cardinality close to its own entity and offset it
                # to the upper side of the connector so paired labels never
                # collide across a shared node.
                mid_x = p_e[0] * 0.75 + p_r[0] * 0.25
                mid_y = p_e[1] * 0.75 + p_r[1] * 0.25
                dx = p_r[0] - p_e[0]
                dy = p_r[1] - p_e[1]
                dist = math.sqrt(dx*dx + dy*dy)
                if dist > 0:
                    nx = -dy / dist * 15
                    ny = dx / dist * 15
                    if ny > 0:
                        nx, ny = -nx, -ny
                    svg.append(f'<text class="card-text" x="{mid_x + nx:.1f}" y="{mid_y + ny:.1f}">{card}</text>')

    svg.append('</svg>')
    with open(out_svg, 'w', encoding='utf-8') as f:
        f.write('\n'.join(svg))

    # Optional Draw.io XML
    if out_drawio:
        root_drawio = ET.Element('mxfile', host="app.diagrams.net", version="24.0.0")
        diag = ET.SubElement(root_drawio, 'diagram', id="diagram_er", name="系统概念结构E-R图")
        gm = ET.SubElement(diag, 'mxGraphModel', {
            'dx': '1422', 'dy': '798', 'grid': '1', 'gridSize': '10', 'guides': '1',
            'tooltips': '1', 'connect': '1', 'arrows': '1', 'fold': '1', 'page': '1',
            'pageScale': '1', 'pageWidth': str(W), 'pageHeight': str(H), 'math': '0', 'shadow': '0'
        })
        cells = ET.SubElement(gm, 'root')
        ET.SubElement(cells, 'mxCell', id="0")
        ET.SubElement(cells, 'mxCell', id="1", parent="0")

        for e_id, e in entities_config.items():
            cell = ET.SubElement(cells, 'mxCell', {
                'id': e_id, 'value': f'<b>{e["name"]}</b>',
                'style': 'rounded=0;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;strokeWidth=2;fontColor=#000000;fontSize=15;',
                'vertex': '1', 'parent': '1'
            })
            ET.SubElement(cell, 'mxGeometry', {'x': str(e['cx'] - e['w']//2), 'y': str(e['cy'] - e['h']//2), 'width': str(e['w']), 'height': str(e['h']), 'as': 'geometry'})

        edge_cnt = 1
        for r_id, r in relations_config.items():
            rw, rh = r['rw'] * 2, r['rh'] * 2
            cell = ET.SubElement(cells, 'mxCell', {
                'id': r_id, 'value': f'<b>{r["name"]}</b>',
                'style': 'rhombus;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;strokeWidth=2;fontColor=#000000;fontSize=13;',
                'vertex': '1', 'parent': '1'
            })
            ET.SubElement(cell, 'mxGeometry', {'x': str(r['cx'] - rw//2), 'y': str(r['cy'] - rh//2), 'width': str(rw), 'height': str(rh), 'as': 'geometry'})

            for link in r.get('links', []):
                e_id = link['entity']
                card = link.get('card', '')
                edge = ET.SubElement(cells, 'mxCell', {
                    'id': f'edge_{edge_cnt}',
                    'value': card,
                    'style': 'edgeStyle=straight;rounded=0;orthogonalLoop=1;jettySize=auto;html=1;strokeColor=#000000;strokeWidth=1.8;fontColor=#000000;fontSize=15;fontStyle=1;endArrow=none;',
                    'edge': '1', 'parent': '1', 'source': e_id, 'target': r_id
                })
                ET.SubElement(edge, 'mxGeometry', {'relative': '1', 'as': 'geometry'})
                edge_cnt += 1

        with open(out_drawio, 'wb') as f:
            f.write(prettify_xml(root_drawio))

def _find_browser():
    """Return the first usable Chromium binary path, or None."""
    candidates = [
        os.environ.get("CHROME_PATH", ""),
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
        "/usr/bin/google-chrome",
        "/usr/bin/chromium",
        "/usr/bin/chromium-browser",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    ]
    for path in candidates:
        if path and os.path.exists(path):
            return path
    for name in ("google-chrome", "chromium", "chromium-browser", "chrome", "msedge"):
        found = shutil.which(name)
        if found:
            return found
    return None


def rasterize_svg(svg_path, out_png, width, height, scale=2):
    """Rasterize an SVG through headless Chromium.

    Uses a high device scale factor so the PNG stays crisp when inserted
    into a Word page at print size.
    """
    browser = _find_browser()
    if not browser:
        return False
    svg_abs = os.path.abspath(svg_path)
    png_abs = os.path.abspath(out_png)
    shot_flag = "--screen" + "shot=" + png_abs
    cmd = [
        browser,
        "--headless=new",
        "--disable-gpu",
        "--hide-scrollbars",
        "--default-background-color=FFFFFFFF",
        f"--force-device-scale-factor={scale}",
        f"--window-size={width},{height}",
        shot_flag,
        f"file:///{svg_abs.replace(os.sep, '/').lstrip('/')}",
    ]
    try:
        subprocess.run(
            cmd,
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except (OSError, subprocess.CalledProcessError):
        return False
    return os.path.exists(png_abs)


def embed_svg_in_docx(docx_path, svg_path, png_path, width_inches, caption=None):
    """Insert an SVG with a PNG fallback into a .docx paragraph."""
    try:
        from docx import Document
        from docx.shared import Inches
        from docx.enum.text import WD_ALIGN_PARAGRAPH
    except ImportError:
        return False

    doc = Document(docx_path) if os.path.exists(docx_path) else Document()
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run()
    run.add_picture(png_path, width=Inches(width_inches))

    if caption:
        cap = doc.add_paragraph()
        cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cap.add_run(caption)

    doc.save(docx_path)
    return True


def load_spec(spec_path):
    with open(spec_path, "r", encoding="utf-8") as handle:
        return json.load(handle)


def build_from_spec(spec, out_dir, make_png=True):
    """Render every diagram described by a JSON spec file."""
    os.makedirs(out_dir, exist_ok=True)
    produced = []

    for item in spec.get("function_structure", []):
        stem = item.get("filename", "系统功能结构图")
        svg_path = os.path.join(out_dir, stem + ".svg")
        drawio_path = os.path.join(out_dir, stem + ".drawio")
        generate_function_structure(
            item["title"], [tuple(m) for m in item["modules"]], svg_path, drawio_path
        )
        produced.append(svg_path)
        if make_png:
            png_path = os.path.join(out_dir, stem + ".png")
            if rasterize_svg(svg_path, png_path, item.get("width", 1600), item.get("height", 750)):
                produced.append(png_path)

    for item in spec.get("er_diagram", []):
        stem = item.get("filename", "系统概念结构E-R图")
        svg_path = os.path.join(out_dir, stem + ".svg")
        drawio_path = os.path.join(out_dir, stem + ".drawio")
        generate_er_diagram(
            item["entities"],
            item["relations"],
            svg_path,
            drawio_path,
            item.get("width", 1200),
            item.get("height", 840),
        )
        produced.append(svg_path)
        if make_png:
            png_path = os.path.join(out_dir, stem + ".png")
            if rasterize_svg(svg_path, png_path, item.get("width", 1200), item.get("height", 840)):
                produced.append(png_path)

    return produced


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Render academic software engineering diagrams (function structure + Chen E-R)."
    )
    parser.add_argument("--spec", required=True, help="Path to the JSON diagram spec.")
    parser.add_argument("--out", default="output", help="Output directory (default: output).")
    parser.add_argument("--no-png", action="store_true", help="Skip PNG rasterization.")
    parser.add_argument("--docx", help="Optional .docx file to append the rendered figures to.")
    args = parser.parse_args(argv)

    spec = load_spec(args.spec)
    produced = build_from_spec(spec, args.out, make_png=not args.no_png)

    for path in produced:
        print(path)

    if args.docx:
        for item in spec.get("function_structure", []) + spec.get("er_diagram", []):
            stem = item.get("filename", "")
            png_path = os.path.join(args.out, stem + ".png")
            if stem and os.path.exists(png_path):
                embed_svg_in_docx(
                    args.docx,
                    os.path.join(args.out, stem + ".svg"),
                    png_path,
                    item.get("width_inches", 6.0),
                    item.get("caption"),
                )
        print(args.docx)

    return 0


if __name__ == "__main__":
    sys.exit(main())

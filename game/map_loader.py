import pygame

def load_map_from_txt(path):
    lines = []
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        for raw in f:
            s = raw.strip()
            if not s: 
                continue
            if set(s) <= set("01"):
                lines.append(s)
    if not lines:
        raise ValueError("No valid map lines with 0/1 found")
    width = len(lines[0])
    for ln in lines:
        if len(ln) != width:
            raise ValueError("Map lines have inconsistent widths")
    height = len(lines)
    return lines, width, height

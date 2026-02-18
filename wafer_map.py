#!/usr/bin/env python3
"""
12" Wafer Die Failure Map
=========================
Grid  : 14 columns (X: 1–14)  x  18 rows (Y: 1–18)
Wafer : 300 mm diameter (150 mm radius)

Commands
--------
  x,y        – mark die as FAIL
  clear x,y  – remove fail mark
  list       – show all failing dies
  reset      – clear all fails
  save       – save map as PNG
  quit       – exit
"""

import sys
import math

# ── Try to import matplotlib ──────────────────────────────────────────────────
try:
    import matplotlib
    matplotlib.use("Agg")          # non-interactive fallback
    try:
        matplotlib.use("TkAgg")    # prefer interactive window
    except Exception:
        pass
    import matplotlib.pyplot as plt
    import matplotlib.patches as mpatches
    HAS_MPL = True
except ImportError:
    HAS_MPL = False
    print("[WARNING] matplotlib not found – ASCII map mode only.\n")

# ── Wafer / die configuration ─────────────────────────────────────────────────
NUM_COLS   = 14       # X direction (columns)
NUM_ROWS   = 18       # Y direction (rows)
DIE_W      = 16.0     # die width  [mm]
DIE_H      = 16.0     # die height [mm]
WAFER_R    = 150.0    # 12" wafer radius [mm]
EDGE_EXCL  = 3.0      # edge exclusion ring [mm]

# Grid is centred on wafer centre (0, 0)
GRID_X0 = -(NUM_COLS / 2.0) * DIE_W   # left edge [mm]
GRID_Y0 = -(NUM_ROWS / 2.0) * DIE_H   # bottom edge [mm]

# ── Geometry helpers ──────────────────────────────────────────────────────────

def die_center(col: int, row: int) -> tuple:
    """Return the centre (mm) of a 0-based (col, row) die."""
    cx = GRID_X0 + (col + 0.5) * DIE_W
    cy = GRID_Y0 + (row + 0.5) * DIE_H
    return cx, cy


def in_wafer(col: int, row: int) -> bool:
    """True when the die centre is inside (WAFER_R − EDGE_EXCL)."""
    cx, cy = die_center(col, row)
    return math.hypot(cx, cy) <= (WAFER_R - EDGE_EXCL)


# Pre-compute wafer membership (row-major: ON_WAFER[row][col])
ON_WAFER = [[in_wafer(c, r) for c in range(NUM_COLS)]
            for r in range(NUM_ROWS)]

# ── Die state ─────────────────────────────────────────────────────────────────
failing: set = set()   # stores 0-based (col, row) tuples

# ── Colour palette ────────────────────────────────────────────────────────────
C_GOOD  = "#4CAF50"    # green  – pass
C_FAIL  = "#F44336"    # red    – fail
C_OFF   = "#757575"    # grey   – outside wafer boundary
C_WAFER = "#FFF9C4"    # cream  – wafer background
C_BG    = "#263238"    # dark   – figure background
C_EDGE  = "#37474F"    # dark grey – wafer edge ring

# ── Matplotlib drawing ────────────────────────────────────────────────────────

def _init_figure():
    fig, ax = plt.subplots(figsize=(9, 11))
    fig.patch.set_facecolor(C_BG)
    plt.subplots_adjust(left=0.10, right=0.90, top=0.93, bottom=0.06)
    return fig, ax


def draw_map(fig, ax):
    ax.clear()
    ax.set_aspect("equal")
    ax.set_facecolor(C_BG)

    # Wafer disc ---------------------------------------------------------------
    ax.add_patch(plt.Circle((0, 0), WAFER_R, color=C_WAFER, zorder=1))
    # Edge ring
    ax.add_patch(plt.Circle((0, 0), WAFER_R, color=C_EDGE,
                             fill=False, linewidth=2.5, zorder=5))
    # Edge-exclusion dashed ring
    ax.add_patch(plt.Circle((0, 0), WAFER_R - EDGE_EXCL, color="#BDBDBD",
                             fill=False, linewidth=0.8, linestyle="--", zorder=5))

    # Flat (notch indicator at bottom) ----------------------------------------
    n_pts   = 200
    start_a = math.pi * 1.08
    end_a   = math.pi * 1.92
    angles  = [start_a + (end_a - start_a) * i / (n_pts - 1) for i in range(n_pts)]
    flat_x  = [WAFER_R * math.cos(a) for a in angles]
    flat_y  = [WAFER_R * math.sin(a) for a in angles]
    ax.plot(flat_x, flat_y, color=C_EDGE, linewidth=3, zorder=6)

    fail_count = good_count = total_on = 0

    for r in range(NUM_ROWS):
        for c in range(NUM_COLS):
            cx, cy = die_center(c, r)
            lx = cx - DIE_W / 2 + 0.6   # slight inset for gap between dies
            ly = cy - DIE_H / 2 + 0.6
            w  = DIE_W - 1.2
            h  = DIE_H - 1.2

            if not ON_WAFER[r][c]:
                colour = C_OFF
            elif (c, r) in failing:
                colour = C_FAIL
                fail_count += 1
                total_on   += 1
            else:
                colour = C_GOOD
                good_count += 1
                total_on   += 1

            rect = mpatches.FancyBboxPatch(
                (lx, ly), w, h,
                boxstyle="round,pad=0.8",
                linewidth=0.3,
                edgecolor="#37474F",
                facecolor=colour,
                zorder=2,
            )
            ax.add_patch(rect)

            # Coordinate label (1-based, tiny font)
            label_color = "#FFFFFF" if (c, r) in failing else "#212121"
            if not ON_WAFER[r][c]:
                label_color = "#424242"
            ax.text(cx, cy, f"{c + 1},{r + 1}",
                    ha="center", va="center",
                    fontsize=4, color=label_color, zorder=3,
                    fontfamily="monospace")

    # Axis cosmetics -----------------------------------------------------------
    margin = 25
    ax.set_xlim(-WAFER_R - margin, WAFER_R + margin)
    ax.set_ylim(-WAFER_R - margin, WAFER_R + margin)
    ax.set_xlabel("X  (column →)", color="white", fontsize=9)
    ax.set_ylabel("Y  (row ↑)",    color="white", fontsize=9)
    ax.tick_params(colors="white", labelsize=7)
    for spine in ax.spines.values():
        spine.set_visible(False)

    # Centre cross-hair --------------------------------------------------------
    ax.axhline(0, color="#546E7A", linewidth=0.4, linestyle=":", zorder=0)
    ax.axvline(0, color="#546E7A", linewidth=0.4, linestyle=":", zorder=0)

    # Stats & title ------------------------------------------------------------
    yield_pct = (good_count / total_on * 100) if total_on else 0.0
    ax.set_title(
        f'12″ Wafer Die Map  ·  '
        f'Fails: {fail_count}   Good: {good_count}   '
        f'Yield: {yield_pct:.1f}%',
        color="white", fontsize=11, pad=12,
    )

    # Legend -------------------------------------------------------------------
    legend_handles = [
        mpatches.Patch(color=C_GOOD, label="Good"),
        mpatches.Patch(color=C_FAIL, label="Fail"),
        mpatches.Patch(color=C_OFF,  label="Off-wafer"),
    ]
    ax.legend(handles=legend_handles, loc="lower right",
              facecolor="#37474F", framealpha=0.7,
              labelcolor="white", fontsize=8, edgecolor="none")

    fig.canvas.draw_idle()
    plt.pause(0.05)

# ── ASCII fallback ────────────────────────────────────────────────────────────

def ascii_map():
    lines = []
    header = "  Y\\X " + " ".join(f"{c + 1:2d}" for c in range(NUM_COLS))
    lines.append(header)
    lines.append("  " + "─" * (len(header) - 2))
    for r in range(NUM_ROWS - 1, -1, -1):   # top row first
        row_str = f"{r + 1:3d} │"
        for c in range(NUM_COLS):
            if not ON_WAFER[r][c]:
                ch = " ·"
            elif (c, r) in failing:
                ch = " X"
            else:
                ch = " O"
            row_str += ch
        lines.append(row_str)
    lines.append("")
    lines.append("  O = Good   X = Fail   · = Off-wafer")
    total_on = sum(ON_WAFER[r][c] for r in range(NUM_ROWS) for c in range(NUM_COLS))
    fail_c   = len(failing)
    good_c   = total_on - fail_c
    yld      = (good_c / total_on * 100) if total_on else 0.0
    lines.append(f"  Fails: {fail_c}  Good: {good_c}  Yield: {yld:.1f}%")
    return "\n".join(lines)

# ── Input parsing ─────────────────────────────────────────────────────────────

def parse_coord(token: str):
    """Parse 'x,y' or 'x y' and return 0-based (col, row), or None on error."""
    token = token.replace(" ", ",")
    parts = [p.strip() for p in token.split(",") if p.strip()]
    if len(parts) < 2:
        return None
    try:
        x, y = int(parts[0]), int(parts[1])
    except ValueError:
        return None
    if not (1 <= x <= NUM_COLS and 1 <= y <= NUM_ROWS):
        return None
    return x - 1, y - 1   # 0-based

# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    # Setup matplotlib if available
    if HAS_MPL:
        plt.ion()
        fig, ax = _init_figure()
        draw_map(fig, ax)
        plt.show(block=False)
    else:
        print(ascii_map())

    print()
    print("=" * 54)
    print("  12\" Wafer Die Map  –  Interactive Input")
    print("=" * 54)
    print(f"  Grid : {NUM_COLS} cols (X: 1–{NUM_COLS})  x  "
          f"{NUM_ROWS} rows (Y: 1–{NUM_ROWS})")
    print()
    print("  Commands:")
    print("    x,y        – mark die (col x, row y) as FAIL")
    print("    clear x,y  – remove fail mark from die")
    print("    list       – list all failing dies")
    print("    reset      – clear all fails")
    if HAS_MPL:
        print("    save       – save map image as PNG")
    print("    quit       – exit")
    print()

    while True:
        try:
            raw = input("  > ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n  Exiting.")
            break

        if not raw:
            continue

        cmd = raw.lower()

        # ── quit ──────────────────────────────────────────────
        if cmd in ("quit", "exit", "q"):
            print("  Goodbye.")
            break

        # ── reset ─────────────────────────────────────────────
        if cmd == "reset":
            failing.clear()
            print("  All fails cleared.")
            _refresh(fig, ax)
            continue

        # ── list ──────────────────────────────────────────────
        if cmd == "list":
            if not failing:
                print("  No failing dies recorded.")
            else:
                items = sorted((c + 1, r + 1) for c, r in failing)
                print("  Failing dies (x,y):")
                row_str = "    " + ",  ".join(f"({x},{y})" for x, y in items)
                print(row_str)
            continue

        # ── save ──────────────────────────────────────────────
        if cmd == "save" and HAS_MPL:
            fname = "wafer_map.png"
            fig.savefig(fname, dpi=180, bbox_inches="tight",
                        facecolor=C_BG)
            print(f"  Saved → {fname}")
            continue

        # ── clear x,y ─────────────────────────────────────────
        if cmd.startswith("clear"):
            rest = raw[5:].strip()
            coord = parse_coord(rest)
            if coord is None:
                print(f"  Invalid. Usage: clear x,y  (X: 1–{NUM_COLS}, Y: 1–{NUM_ROWS})")
                continue
            col, row = coord
            if (col, row) in failing:
                failing.discard((col, row))
                print(f"  Cleared ({col + 1},{row + 1}).")
            else:
                print(f"  Die ({col + 1},{row + 1}) was not marked as fail.")
            _refresh(fig, ax)
            continue

        # ── x,y – mark fail ───────────────────────────────────
        coord = parse_coord(raw)
        if coord is not None:
            col, row = coord
            if not ON_WAFER[row][col]:
                print(f"  Die ({col + 1},{row + 1}) is outside the wafer boundary.")
            elif (col, row) in failing:
                print(f"  Die ({col + 1},{row + 1}) is already marked as FAIL.")
            else:
                failing.add((col, row))
                print(f"  Marked ({col + 1},{row + 1}) as FAIL.")
            _refresh(fig, ax)
            continue

        print("  Unknown command. Type 'quit' to exit.")

    if HAS_MPL:
        plt.ioff()
        plt.close("all")


def _refresh(fig=None, ax=None):
    """Redraw GUI map or reprint ASCII map."""
    if HAS_MPL and fig is not None:
        draw_map(fig, ax)
    else:
        print()
        print(ascii_map())
        print()


if __name__ == "__main__":
    main()

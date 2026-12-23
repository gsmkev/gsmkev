"""Draws assets/search.svg: checking boxes one by one against a quantum search.

The quantum odds come from running Grover's algorithm on three qubits in Qiskit.
Needs: pip install qiskit fonttools
"""
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector

HERE = Path(__file__).resolve().parent
TARGET = 6  # the prize is in the seventh box
BG, INK, DIM, PANEL, LINE = "#05040c", "#f4f1ff", "#a79fd0", "#14102b", "#3a3170"
CYAN, PINK = "#40deff", "#f74dcc"
FONT = TTFont(HERE / "fonts" / "HankenGrotesk-SemiBold.ttf")
GLYPHS, CMAP, UNITS = FONT.getGlyphSet(), FONT.getBestCmap(), FONT["head"].unitsPerEm
PERIOD, BOX, GAP, LEFT = 10, 84, 14, 364


def odds():
    """Chance of finding the prize in each box: at the start, after one step and after two."""
    circuit, history = QuantumCircuit(3), []
    zeros = [q for q in range(3) if not TARGET >> q & 1]
    circuit.h(range(3))
    history.append(Statevector(circuit).probabilities())
    for _ in range(2):
        circuit.x(zeros)
        circuit.ccz(0, 1, 2)
        circuit.x(zeros)
        circuit.h(range(3))
        circuit.x(range(3))
        circuit.ccz(0, 1, 2)
        circuit.x(range(3))
        circuit.h(range(3))
        history.append(Statevector(circuit).probabilities())
    return history


def text(x, y, string, size, fill=INK, anchor="start"):
    scale, names = size / UNITS, [CMAP[ord(c)] for c in string]
    x -= {"start": 0, "middle": .5, "end": 1}[anchor] * sum(GLYPHS[n].width for n in names) * scale
    path = ""
    for name in names:
        pen = SVGPathPen(GLYPHS, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
        GLYPHS[name].draw(TransformPen(pen, (scale, 0, 0, -scale, x, y)))
        path += pen.getCommands()
        x += GLYPHS[name].width * scale
    return f'<path fill="{fill}" d="{path}"/>'


def shown(content, start, end=.96):
    """Visible only between two moments of the loop. The final frame is the default."""
    last = end >= .96
    a, b = f"{start:.3f}", f"{end:.3f}"
    keys, values = (f"0;{a};{a};{b};{b};1", "0;0;1;1;0;0") if start else (f"0;{b};{b};1", "1;1;0;0")
    return (f'<g opacity="{int(last)}">{content}<animate attributeName="opacity" dur="{PERIOD}s" '
            f'repeatCount="indefinite" keyTimes="{keys}" values="{values}"/></g>')


def draw():
    out = [text(56, 78, "Finding one prize hidden in eight boxes", 42)]
    top, bottom = 146, 370
    out.append(text(56, top + 38, "Ordinary computer", 30, PINK) + text(56, top + 72, "opens one box at a time", 22, DIM))
    out.append(text(56, bottom + 38, "Quantum computer", 30, CYAN) + text(56, bottom + 72, "weighs all of them at once", 22, DIM))
    history = odds()
    moments = [.08 + i * .1 for i in range(TARGET + 1)]
    steps = [.08, .18]
    for i in range(8):
        x = LEFT + i * (BOX + GAP)
        cx = x + BOX / 2
        for y in (top, bottom):
            out.append(f'<rect x="{x}" y="{y}" width="{BOX}" height="{BOX}" rx="12" fill="{PANEL}" stroke="{LINE}" stroke-width="2.5"/>')
        if i < TARGET:
            miss = f'<rect x="{x}" y="{top}" width="{BOX}" height="{BOX}" rx="12" fill="{LINE}"/><path d="M{cx-14} {top+30}l28 28m0-28l-28 28" stroke="{DIM}" stroke-width="5" stroke-linecap="round"/>'
            out.append(shown(miss, moments[i]))
        elif i == TARGET:
            star = f'<rect x="{x}" y="{top}" width="{BOX}" height="{BOX}" rx="12" fill="{PINK}"/><path d="M{cx-18} {top+46}l13 13 24-29" fill="none" stroke="{BG}" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>'
            out.append(shown(star, moments[i]))
        heights = [max(3, BOX * h[i]) for h in history]
        keys, hs, ys = "0", f"{heights[0]:.1f}", f"{bottom+BOX-heights[0]:.1f}"
        for s, before, after in zip(steps, heights, heights[1:]):
            keys += f";{s};{s+.05:.2f}"
            hs += f";{before:.1f};{after:.1f}"
            ys += f";{bottom+BOX-before:.1f};{bottom+BOX-after:.1f}"
        keys, hs, ys = keys + ";.96;1", hs + f";{heights[-1]:.1f};{heights[0]:.1f}", ys + f";{bottom+BOX-heights[-1]:.1f};{bottom+BOX-heights[0]:.1f}"
        common = f'dur="{PERIOD}s" repeatCount="indefinite" keyTimes="{keys}"'
        out.append(f'<clipPath id="c{i}"><rect x="{x}" y="{bottom}" width="{BOX}" height="{BOX}" rx="12"/></clipPath>'
                   f'<rect clip-path="url(#c{i})" x="{x}" y="{bottom+BOX-heights[-1]:.1f}" width="{BOX}" height="{heights[-1]:.1f}" fill="{CYAN}">'
                   f'<animate attributeName="height" {common} values="{hs}"/><animate attributeName="y" {common} values="{ys}"/></rect>')
        ends = [steps[0], steps[1], .96]
        for start, end, h in zip([0, *steps], ends, history):
            out.append(shown(text(cx, bottom + BOX + 32, f"{h[i]:.0%}", 23, INK if h[i] > .1 else DIM, "middle"), start, end))
    for i, m in enumerate(moments):
        found = i == TARGET
        end = .96 if found else moments[i + 1]
        out.append(shown(text(LEFT, top + BOX + 38, f"Found after {i+1} checks" if found else f"Check {i+1}", 25, PINK if found else DIM), m, end))
    out.append(shown(text(LEFT, bottom + BOX + 78, f"{history[2][TARGET]:.0%} sure after 2 steps", 25, CYAN), steps[1]))
    out.append(shown(text(LEFT, bottom + BOX + 78, "Step 1", 25, DIM), steps[0], steps[1]))
    label = "An ordinary computer opens boxes one at a time and needs 7 checks. A quantum search is 95% sure after 2 steps."
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 580" role="img" aria-label="{label}">'
            f'<rect width="1200" height="580" fill="{BG}"/>{"".join(out)}</svg>')


if __name__ == "__main__":
    (HERE.parent / "assets" / "search.svg").write_text(draw())

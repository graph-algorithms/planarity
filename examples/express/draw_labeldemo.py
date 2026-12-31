"""Run from the desired output directory to generate vertex label examples.

The tests can't judge how the labels look, so view the images to check that each
one shows the effect named in its filename.
"""

import planarity


def k5_minus_edge(a, b, c, d, e):
    """Edges of K5 on the given labels, without the edge (a, b)."""
    # fmt: off
    return [
        (a, c), (a, d), (a, e),
        (b, c), (b, d), (b, e),
        (c, d), (c, e),
        (d, e),
    ]
    # fmt: on


edgelist = k5_minus_edge("a", "b", "c", "d", "e")

options = {
    "default": {},
    "color_name": {"vertex_label_text.color": "red"},
    "color_hex": {"vertex_label_text.color": "#0000ff"},
    "family_serif": {"vertex_label_fontconfig": {"font.family": "serif"}},
    "family_sans-serif": {"vertex_label_fontconfig": {"font.family": "sans-serif"}},
    # Matplotlib warns and uses another font if this one is not installed.
    "family_name": {"vertex_label_fontconfig": {"font.family": "Times New Roman"}},
    "serif_list": {
        "vertex_label_fontconfig": {
            "font.family": "serif",
            "font.serif": ["Times New Roman", "DejaVu Serif"],
        }
    },
    "sans-serif_list": {
        "vertex_label_fontconfig": {
            "font.family": "sans-serif",
            "font.sans-serif": ["Arial", "DejaVu Sans"],
        }
    },
    "size": {"vertex_label_fontconfig": {"font.size": 18}},
    "bold": {"vertex_label_fontconfig": {"font.weight": "bold"}},
    "italic": {"vertex_label_fontconfig": {"font.style": "italic"}},
    "combined": {
        "vertex_label_text.color": "darkgreen",
        "vertex_label_fontconfig": {
            "font.family": "serif",
            "font.size": 18,
            "font.weight": "bold",
            "font.style": "italic",
        },
    },
}

for name, kwargs in options.items():
    planarity.draw(edgelist, outfileName=f"labeldemo_{name}.png", **kwargs)

# Matplotlib renders text between dollar signs as math, using a subset of LaTeX.
latex_edgelist = k5_minus_edge(
    r"$\underline{\mathrm{h\hat{o}tel}}$",
    r"$\mathrm{fr\grave{e}re}$",
    r"$\mathrm{s'il\ vous\ pla\hat{\imath}t}$",
    r"$\mathrm{th\acute{e}}$",
    r"$x_{i,j}^2$",
)
planarity.draw(latex_edgelist, outfileName="labeldemo_latex.png", figsize=(10, 6))

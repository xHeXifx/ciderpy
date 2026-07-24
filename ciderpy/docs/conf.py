# ciderpy/docs/conf.py
project = "ciderpy"
author = "you"
release = "0.1.0"

extensions = [
    "sphinx.ext.autodoc",
    "sphinx.ext.napoleon",
    "sphinx.ext.viewcode",
]

napoleon_google_docstring = True
napoleon_numpy_docstring = False
autodoc_typehints = "description"

html_theme = "sphinx_rtd_theme"
html_baseurl = "https://xhexifx.github.io/ciderpy"
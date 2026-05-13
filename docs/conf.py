# Sphinx configuration for Contacts Application
#
# This file configures the Sphinx documentation generator.

import os
import sys

sys.path.insert(0, os.path.abspath('..'))

# -- Project information -----------------------------------------------------
project = 'Contacts Application'
copyright = '2026, sanyanut'
author = 'sanyanut'
release = '0.1.0'

# -- General configuration ---------------------------------------------------
extensions = [
    'sphinx.ext.autodoc',
    'sphinx.ext.napoleon',
    'sphinx.ext.viewcode',
]

templates_path = ['_templates']
exclude_patterns = ['_build', 'Thumbs.db', '.DS_Store']

# -- Options for HTML output -------------------------------------------------
html_theme = 'alabaster'
html_static_path = ['_static']

# -- Napoleon settings -------------------------------------------------------
napoleon_google_docstyle = True
napoleon_numpy_docstyle = True
napoleon_include_init_with_doc = True

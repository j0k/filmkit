"""FilmKit — simple toolchain for making narrated, cursor-animated films.

Workflow (4 steps):
  1. python -m filmkit doctor              # check environment
  2. python -m filmkit new <name>          # scaffold a film workspace
  3. edit films/<name>/film.json           # scenes, voice, music
  4. python -m filmkit build films/<name>  # render -> mp4

See README.md.
"""
__version__ = "0.1.0"

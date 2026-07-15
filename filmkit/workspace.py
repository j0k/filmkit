"""filmkit workspace — scaffold and load a film project."""
import json
import os

TEMPLATE = {
    "title": "Untitled",
    "lang": "ru",
    "voice": "silero:xenia",
    "music": "calm",
    "fps": 30,
    "output": "film.mp4",
    "scenes": [
        {"shot": "example.png", "text": "Это FilmKit. Замените сцены в film.json.", "cursor": None},
    ],
}


def new_workspace(path, title=None):
    for sub in ("assets", "voice", "out"):
        os.makedirs(os.path.join(path, sub), exist_ok=True)
    fj = os.path.join(path, "film.json")
    if not os.path.exists(fj):
        man = dict(TEMPLATE)
        if title:
            man["title"] = title
            man["output"] = title.lower().replace(" ", "_") + ".mp4"
        json.dump(man, open(fj, "w"), ensure_ascii=False, indent=2)
    return fj


def load(path):
    return json.load(open(os.path.join(path, "film.json")))

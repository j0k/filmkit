"""FilmKit CLI:  python -m filmkit <command>

  doctor              check the environment
  voices              list available voices
  new <path> [title]  scaffold a film workspace
  build <path>        render the workspace to mp4  (--publish <file> to copy out)
"""
import sys


def main(argv=None):
    argv = argv if argv is not None else sys.argv[1:]
    cmd = argv[0] if argv else "help"

    if cmd == "doctor":
        from .doctor import report
        return 0 if report() else 1

    if cmd == "voices":
        from .voices import VOICES
        print("FilmKit voices:")
        for vid, s in VOICES.items():
            print("  %-16s %s" % (vid, s["desc"]))
        return 0

    if cmd == "new":
        if len(argv) < 2:
            print("usage: python -m filmkit new <path> [title]")
            return 2
        from .workspace import new_workspace
        title = argv[2] if len(argv) > 2 else None
        fj = new_workspace(argv[1], title)
        print("workspace ready:", argv[1])
        print("  edit:", fj)
        print("  put screenshots in:", argv[1] + "/assets/")
        return 0

    if cmd == "build":
        if len(argv) < 2:
            print("usage: python -m filmkit build <path> [--publish <file>]")
            return 2
        publish = None
        if "--publish" in argv:
            publish = argv[argv.index("--publish") + 1]
        from .build import build
        final, total = build(argv[1], publish_to=publish)
        print("OK:", final, "(%.1fs)" % total)
        return 0

    print(__doc__)
    return 0 if cmd in ("help", "-h", "--help") else 2


if __name__ == "__main__":
    sys.exit(main())

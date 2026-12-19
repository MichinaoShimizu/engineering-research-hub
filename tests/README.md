# Isolated editorial tests

Run `python -m unittest discover -s tests -v` with PyYAML installed. All candidate fixtures are generated in temporary directories; no Economics posts are read or modified. Tests cover candidate validation and skill file structure, not semantic research quality, real publishing, concurrency, RSS or Mermaid rendering. Those require separate isolated integration or scenario tests. CI has read-only repository permissions.

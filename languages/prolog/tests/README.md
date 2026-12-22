# Tests

Run from the repository root:

```sh
docker build -t mplab-prolog:10.1.21 languages/prolog/docker
python3 -m unittest discover -s languages/prolog/tests -v
```

- `test_mapping.py`: every mapping rule and request check, with made-up runner results. No Docker needed.
- `test_prolog_module.py`: real programs through `execute`. The Task B cases, stdin, UTF-8, output over 64 KB, malformed JSON, wrong language, no network, read-only files, parallel runs, no leftover containers or temp dirs, the controller's own snippets and the five examples. Also a program's own `halt(124)` to `halt(127)` and `halt(137)`, and stderr over 64 KB. Skipped without Docker and the image.

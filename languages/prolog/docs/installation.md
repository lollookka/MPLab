# Task B: installation and configuration

Move the Task B write-up (Osman, Moaaz, Arkana) here: install steps, the commands you ran, the 8 test cases and their results.

Keep these facts consistent with the module README:

- SWI-Prolog version: 10.1.21 (Docker image `swipl:10.1.21`, pinned by digest in `docker/Dockerfile`)
- Run command: `swipl --on-error=status -f none -q -g main -t halt /code/main.pl` inside `timeout 5`
- Exit codes seen: 0 success, 1 goal failed, 2 uncaught error, 124 timeout, 137 killed (memory)
- Build: `docker build -t mplab-prolog:10.1.21 languages/prolog/docker`

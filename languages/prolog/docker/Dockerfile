# Part 3: the sandbox image for the MPLab Prolog module.
#
# Build from the repository root:
#   docker build -t mplab-prolog:10.1.21 languages/prolog/docker
#
# Pinned to SWI-Prolog 10.1.21 (the version used in Task B) by tag AND digest,
# so a rebuild months from now gives the same interpreter. Never use :latest.
FROM swipl:10.1.21@sha256:5cc79c913b60dffe0ad42bdc794880acd7c1a25b28b98745013a1fff071a6bb8

LABEL org.mplab.language="prolog" \
      org.mplab.group="10" \
      org.mplab.swipl-version="10.1.21"

# Fail the build if the interpreter or coreutils `timeout` is missing.
RUN swipl --version && timeout --version > /dev/null

# The executor also passes --user, so submitted code never runs as root.
USER 65534:65534
WORKDIR /code
ENV HOME=/tmp LANG=C.UTF-8

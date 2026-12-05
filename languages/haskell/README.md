# Haskell Module

**Owner:** Group 9
**Compiler / interpreter:** GHC / GHCi
**Task A and B contributor:** DONG MINGKANG (22121729)

## Member 1 deliverables

- [Task A language investigation](docs/language-investigation.md): paradigm, characteristics, compilation and interactive execution, types, binding, scope, errors and dependencies.
- [Task B installation and configuration](docs/installation.md): reproducible container setup, commands, manual demonstration and environment boundaries.
- [Toolchain Dockerfile](toolchain/Dockerfile): GHC 9.6.7 with GHCi and runghc, running as a non-root user.
- [Verification launcher](toolchain/check-toolchain.sh) and [trusted fixtures](toolchain/fixtures/): successful compilation, stdin/stdout, GHCi, source execution, syntax/type rejection and runtime exception.
- [Actual execution evidence](toolchain/evidence/): logs and environment metadata from the local isolated run.

From the repository root:

```sh
docker build -t mplab-haskell-toolchain:9.6.7 languages/haskell/toolchain
languages/haskell/toolchain/check-toolchain.sh
```

On the local Colima test host, prefix Docker commands and the launcher with
`DOCKER_CONTEXT=colima-mplab-haskell`. This is unnecessary on a configured faculty Docker host.

## Integration status

This contribution completes the investigation and reproducible local toolchain demonstration for Tasks A/B. It is not the Task C execution module. The Haskell API entry point is not supplied here, so this contribution does not make Haskell available through MPLab.

Member 2 must implement an executable `languages/haskell/execute` following [API_SPEC.md](../../API_SPEC.md), particularly sections 3, 4 and 7, and [the controller contract](../../controller/README.md). Member 3 owns the five concept examples demonstrated through MPLab. Member 4 owns end-to-end integration tests. Faculty approval and deployment verification must be recorded on the designated host.

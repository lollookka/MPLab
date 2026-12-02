package mplab.javarunner;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;
import java.util.concurrent.TimeUnit;

/**
 * Turns a logical tool invocation ({@code javac ...} / {@code java ...}) into the real command line.
 *
 * <ul>
 *   <li>{@link Docker} — default mode. Runs inside a throw-away container named {@code mplab-*} with
 *       no network, capped memory (256 MB per API_SPEC.md §4), CPU/PIDs limits, read-only root
 *       filesystem, and all capabilities dropped.</li>
 *   <li>{@link Local} — runs the host JDK directly as a child process. For local development only.</li>
 * </ul>
 */
public interface Sandbox {

    String name();

    /**
     * @param tool           "javac" or "java"
     * @param args           arguments to the tool
     * @param workDir        host directory containing the source / class files
     * @param writable       whether the program may write to workDir (true for compilation only)
     * @param timeoutMs      limit enforced inside the sandbox as well as by the host
     * @param containerName  unique {@code mplab-*} container name (used by Docker)
     */
    List<String> command(String tool, List<String> args, Path workDir, boolean writable, long timeoutMs, String containerName);

    default List<String> command(String tool, List<String> args, Path workDir, boolean writable, long timeoutMs) {
        return command(tool, args, workDir, writable, timeoutMs, newContainerName());
    }

    /** Generates a unique container name prefixed with {@code mplab-} per API_SPEC.md §7.6. */
    static String newContainerName() {
        return "mplab-java-" + UUID.randomUUID().toString().substring(0, 12);
    }

    /** Best-effort forced removal of a container if a host timeout occurred. */
    default void cleanupContainer(String containerName) {
        // no-op for local sandbox
    }

    /** Exit code meaning "killed by sandbox timeout", or null if the sandbox has none. */
    default Integer timeoutExitCode() {
        return null;
    }

    /** Exit code meaning "killed for exceeding memory", or null if the sandbox has none. */
    default Integer memoryKilledExitCode() {
        return null;
    }

    static Sandbox fromConfig(ExecutorConfig config) {
        if ("local".equalsIgnoreCase(config.sandbox)) {
            return new Local(config.javaHome);
        }
        return new Docker(config.dockerImage, config.memoryMb);
    }

    /** Development mode: run the host JDK directly. */
    final class Local implements Sandbox {
        private final String javaHome;

        public Local(String javaHome) {
            this.javaHome = javaHome;
        }

        @Override
        public String name() {
            return "local";
        }

        @Override
        public List<String> command(String tool, List<String> args, Path workDir, boolean writable, long timeoutMs, String containerName) {
            List<String> cmd = new ArrayList<>();
            cmd.add(resolve(tool));
            cmd.addAll(args);
            return cmd;
        }

        private String resolve(String tool) {
            if (javaHome != null && !javaHome.isBlank()) {
                Path bin = Path.of(javaHome, "bin");
                for (String candidate : new String[] {tool, tool + ".exe"}) {
                    Path p = bin.resolve(candidate);
                    if (Files.isRegularFile(p)) {
                        return p.toString();
                    }
                }
            }
            return tool; // fall back to PATH lookup
        }
    }

    /** Container mode: one short-lived container per compile/run step. */
    final class Docker implements Sandbox {
        private final String image;
        private final int memoryMb;

        public Docker(String image, int memoryMb) {
            this.image = image;
            this.memoryMb = memoryMb;
        }

        @Override
        public String name() {
            return "docker";
        }

        @Override
        public List<String> command(String tool, List<String> args, Path workDir, boolean writable, long timeoutMs, String containerName) {
            long seconds = Math.max(1, (timeoutMs + 999) / 1000);
            String cName = (containerName == null || containerName.isBlank()) ? newContainerName() : containerName;
            List<String> cmd = new ArrayList<>(List.of(
                    "docker", "run", "--rm", "-i",
                    "--name", cName,
                    "--network", "none",
                    "--memory", memoryMb + "m",
                    "--memory-swap", memoryMb + "m",
                    "--cpus", "1",
                    "--pids-limit", "128",
                    "--read-only",
                    "--tmpfs", "/tmp:rw,size=64m",
                    "--cap-drop", "ALL",
                    "--security-opt", "no-new-privileges",
                    "--user", "65534:65534",               // nobody
                    "-v", workDir.toAbsolutePath() + ":/code" + (writable ? "" : ":ro"),
                    "-w", "/code",
                    image));
            if (writable) {
                // umask 000 ensures any package subdirectories created by javac (as nobody)
                // remain world-writable so the host user can always delete the temp directory.
                cmd.addAll(List.of("sh", "-c", "umask 000 && exec timeout --kill-after=1 \"$1\" \"$2\" \"$@\"",
                        "_", String.valueOf(seconds), tool));
                cmd.addAll(args);
            } else {
                cmd.addAll(List.of("timeout", "--kill-after=1", String.valueOf(seconds), tool));
                cmd.addAll(args);
            }
            return cmd;
        }

        @Override
        public void cleanupContainer(String containerName) {
            if (containerName == null || containerName.isBlank()) {
                return;
            }
            try {
                Process p = new ProcessBuilder("docker", "rm", "-f", containerName)
                        .redirectErrorStream(true)
                        .start();
                p.waitFor(5, TimeUnit.SECONDS);
            } catch (IOException | InterruptedException ignored) {
                if (ignored instanceof InterruptedException) {
                    Thread.currentThread().interrupt();
                }
            }
        }

        @Override
        public Integer timeoutExitCode() {
            return 124; // GNU coreutils `timeout`
        }

        @Override
        public Integer memoryKilledExitCode() {
            return 137; // SIGKILL from the cgroup OOM killer
        }
    }
}

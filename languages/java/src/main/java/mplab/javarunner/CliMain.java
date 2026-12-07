package mplab.javarunner;

import java.nio.charset.StandardCharsets;

/**
 * CLI entry point invoked by {@code languages/java/execute} (API_SPEC.md v1.1 Section 7).
 *
 * <p>Reads one JSON request from stdin, runs {@link JavaExecutor}, writes one five-field JSON
 * response to stdout, and exits with code 0. Diagnostic errors go to stderr only.
 */
public final class CliMain {

    public static void main(String[] args) {
        ExecutionResult result;
        try {
            String input = new String(System.in.readAllBytes(), StandardCharsets.UTF_8);
            ExecutionRequest req = ExecutionRequest.fromJson(Json.parse(input));
            JavaExecutor executor = new JavaExecutor(ExecutorConfig.fromEnvironment());
            result = executor.execute(req);
        } catch (Throwable t) {
            System.err.println("Java module error: " + t.getMessage());
            result = ExecutionResult.of(ExecutionStatus.INTERNAL_ERROR, "Internal module error")
                    .stderr(t.getMessage() == null ? "Internal module error\n" : t.getMessage() + "\n")
                    .exitCode(null)
                    .executionTimeMs(null);
        }
        System.out.println(result.toSpecJson());
        System.out.flush();
    }
}

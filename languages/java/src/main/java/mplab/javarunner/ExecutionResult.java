package mplab.javarunner;

import java.util.LinkedHashMap;
import java.util.Map;

/**
 * Execution result following MPLab API_SPEC.md v1.1 (Sections 2 & 3).
 *
 * <p>Core spec fields: {@code status}, {@code stdout}, {@code stderr}, {@code exit_code},
 * {@code execution_time_ms}.
 */
public final class ExecutionResult {

    private ExecutionStatus status;
    private String stdout = "";
    private String stderr = "";
    private Integer exitCode;
    private Long executionTimeMs;
    private String stage;
    private String message;
    private Long compileTimeMs;
    private boolean truncated;
    private String language = "java";
    private String version;

    public static ExecutionResult of(ExecutionStatus status, String message) {
        ExecutionResult r = new ExecutionResult();
        r.status = status;
        r.message = message;
        return r;
    }

    public ExecutionStatus status() { return status; }
    public String stdout() { return stdout; }
    public String stderr() { return stderr; }
    public Integer exitCode() { return exitCode; }
    public Long executionTimeMs() { return executionTimeMs; }
    public String stage() { return stage; }
    public String message() { return message; }
    public Long compileTimeMs() { return compileTimeMs; }
    public boolean truncated() { return truncated; }

    public ExecutionResult status(ExecutionStatus s) { this.status = s; return this; }
    public ExecutionResult stdout(String s) { this.stdout = s == null ? "" : s; return this; }
    public ExecutionResult stderr(String s) { this.stderr = s == null ? "" : s; return this; }
    public ExecutionResult exitCode(Integer c) { this.exitCode = c; return this; }
    public ExecutionResult executionTimeMs(Long t) { this.executionTimeMs = t; return this; }
    public ExecutionResult stage(String s) { this.stage = s; return this; }
    public ExecutionResult message(String m) { this.message = m; return this; }
    public ExecutionResult compileTimeMs(Long t) { this.compileTimeMs = t; return this; }
    public ExecutionResult truncated(boolean t) { this.truncated = t; return this; }
    public ExecutionResult language(String l) { this.language = l; return this; }
    public ExecutionResult version(String v) { this.version = v; return this; }

    /** Exact five-field map required by API_SPEC.md Section 2. */
    public Map<String, Object> toSpecMap() {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("status", status.wire());
        m.put("stdout", stdout);
        m.put("stderr", stderr);
        m.put("exit_code", exitCode);
        m.put("execution_time_ms", executionTimeMs);
        return m;
    }

    /** Exact five-field JSON object returned by languages/java/execute. */
    public String toSpecJson() {
        return Json.write(toSpecMap());
    }

    /** Extended map used by the local dev ApiServer (includes all 5 spec fields). */
    public Map<String, Object> toMap() {
        Map<String, Object> m = toSpecMap();
        m.put("language", language);
        m.put("version", version);
        m.put("stage", stage);
        m.put("message", message);
        m.put("compile_time_ms", compileTimeMs);
        m.put("truncated", truncated);
        return m;
    }

    public String toJson() {
        return Json.write(toMap());
    }
}

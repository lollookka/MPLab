package mplab.javarunner;

/** Status values defined by MPLab API_SPEC.md v1.1 (Section 3). */
public enum ExecutionStatus {
    SUCCESS("success"),
    COMPILE_ERROR("compile_error"),
    RUNTIME_ERROR("runtime_error"),
    TIMEOUT("timeout"),
    UNSUPPORTED_LANGUAGE("unsupported_language"),
    INTERNAL_ERROR("internal_error");

    private final String wire;

    ExecutionStatus(String wire) {
        this.wire = wire;
    }

    /** The lowercase value used in JSON. */
    public String wire() {
        return wire;
    }
}

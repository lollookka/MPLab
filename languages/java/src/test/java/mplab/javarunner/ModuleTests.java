package mplab.javarunner;

import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.io.PrintStream;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.charset.StandardCharsets;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Set;

/**
 * Dependency-free test suite for the Java module checking conformance to API_SPEC.md v1.1.
 * Run with scripts/test.ps1 or scripts/test.sh. Exit code is non-zero if any test fails.
 */
public final class ModuleTests {

    private static final List<String> failures = new ArrayList<>();
    private static int passed;

    private static JavaExecutor executor;
    private static long testTimeLimitMs = 3000;

    public static void main(String[] args) throws Exception {
        ExecutorConfig config = ExecutorConfig.fromEnvironment();
        config.runTimeLimitMs = testTimeLimitMs;
        config.maxOutputBytes = 10_000;
        if ("local".equalsIgnoreCase(config.sandbox)) {
            config.memoryMb = 64;
        }
        executor = new JavaExecutor(config);
        System.out.println("Toolchain: " + executor.version() + "   sandbox: " + executor.sandboxName());
        System.out.println();

        // --- unit: spec defaults, Docker command hygiene, JSON, source analysis -----------------
        test("spec: only the 6 API_SPEC statuses exist", () -> {
            check(ExecutionStatus.values().length == 6, "count=" + ExecutionStatus.values().length);
            Set<String> expected = Set.of("success", "compile_error", "runtime_error",
                    "timeout", "unsupported_language", "internal_error");
            for (ExecutionStatus s : ExecutionStatus.values()) {
                check(expected.contains(s.wire()), "unexpected status " + s.wire());
            }
        });
        test("spec: ExecutorConfig defaults match API_SPEC §4 & docker", () -> {
            ExecutorConfig d = new ExecutorConfig();
            check("docker".equals(d.sandbox), "sandbox=" + d.sandbox);
            check(d.compileTimeLimitMs == 10_000, "compileLimit=" + d.compileTimeLimitMs);
            check(d.runTimeLimitMs == 5_000, "runLimit=" + d.runTimeLimitMs);
            check(d.memoryMb == 256, "memoryMb=" + d.memoryMb);
            check(d.maxOutputBytes == 65_536, "maxOutputBytes=" + d.maxOutputBytes);
        });
        test("spec: Docker sandbox uses 256m, mplab- name, umask 000", () -> {
            Sandbox.Docker docker = new Sandbox.Docker("eclipse-temurin:21-jdk", 256);
            String cname = Sandbox.newContainerName();
            check(cname.startsWith("mplab-"), "name=" + cname);
            List<String> cmd = docker.command("javac", List.of("Main.java"), Path.of("/tmp/work"), true, 10_000, cname);
            int nameIdx = cmd.indexOf("--name");
            check(nameIdx >= 0 && cmd.get(nameIdx + 1).equals(cname), "missing --name");
            int memIdx = cmd.indexOf("--memory");
            check(memIdx >= 0 && "256m".equals(cmd.get(memIdx + 1)), "memory=" + cmd.get(memIdx + 1));
            int swapIdx = cmd.indexOf("--memory-swap");
            check(swapIdx >= 0 && "256m".equals(cmd.get(swapIdx + 1)), "swap=" + cmd.get(swapIdx + 1));
            check(cmd.contains("--network") && cmd.contains("none"), "missing --network none");
            check(cmd.stream().anyMatch(s -> s.contains("umask 000")), "missing umask 000 for package cleanup");
            int shIdx = cmd.indexOf("-c");
            check(shIdx >= 0 && cmd.get(shIdx + 1).contains("exec timeout --kill-after=1 \"$@\""),
                    "unexpected sh -c wrapper: " + (shIdx >= 0 ? cmd.get(shIdx + 1) : "missing"));
            check(cmd.subList(shIdx + 2, cmd.size()).equals(List.of("_", "10", "javac", "Main.java")),
                    "unexpected trailing args: " + cmd.subList(shIdx + 2, cmd.size()));
        });
        test("json round trip", () -> {
            Object o = Json.parse("{\"a\":\"x\\n\\u00e9\",\"b\":[1,2.5,true,null]}");
            check(Json.write(o).equals("{\"a\":\"x\\né\",\"b\":[1,2.5,true,null]}"), "got " + Json.write(o));
        });
        test("json rejects malformed body", () -> {
            try {
                Json.parse("{\"language\": ");
                check(false, "no exception");
            } catch (IllegalArgumentException expected) {
                // ok
            }
        });
        test("analyzer: default class name Main", () -> {
            SourceAnalyzer.Analysis a = SourceAnalyzer.analyze("class Main { public static void main(String[] a){} }");
            check(a.fileBaseName.equals("Main") && a.mainClass.equals("Main"), a.fileBaseName + "/" + a.mainClass);
        });
        test("analyzer: public class decides file name", () -> {
            SourceAnalyzer.Analysis a = SourceAnalyzer.analyze(
                    "// class Fake\nimport java.util.*;\npublic class Calculator {\n static class Helper{}\n"
                            + " public static void main(String[] args){ String s = \"class Nope\"; }\n}");
            check(a.fileBaseName.equals("Calculator") && a.mainClass.equals("Calculator"), a.fileBaseName + "/" + a.mainClass);
        });
        test("analyzer: package + main in second class", () -> {
            SourceAnalyzer.Analysis a = SourceAnalyzer.analyze(
                    "package demo.app;\nclass Util { static int f(){return 1;} }\n"
                            + "class App { public static void main(String[] a){ } }");
            check(a.fileBaseName.equals("App") && a.mainClass.equals("demo.app.App"), a.fileBaseName + "/" + a.mainClass);
        });

        // --- executor: API_SPEC §2, §3, §4 conformance ------------------------------------------
        test("success: hello world (exit 0, time >= 0)", () -> {
            ExecutionResult r = run("public class Main { public static void main(String[] a) { System.out.println(10 + 20); } }", "");
            expect(r, ExecutionStatus.SUCCESS);
            check(r.stdout().equals("30\n"), "stdout=" + r.stdout());
            check(Integer.valueOf(0).equals(r.exitCode()), "exit=" + r.exitCode());
            check(r.executionTimeMs() != null && r.executionTimeMs() >= 0, "time=" + r.executionTimeMs());
        });
        test("success: reads stdin", () -> {
            ExecutionResult r = run("import java.util.Scanner;\npublic class Main { public static void main(String[] a) {"
                    + " Scanner sc = new Scanner(System.in); int x = sc.nextInt(), y = sc.nextInt();"
                    + " System.out.println(\"Sum = \" + (x + y)); } }", "7 35\n");
            expect(r, ExecutionStatus.SUCCESS);
            check(r.stdout().equals("Sum = 42\n"), "stdout=" + r.stdout());
        });
        test("success: unicode output", () -> {
            ExecutionResult r = run("public class Main { public static void main(String[] a) { System.out.println(\"Selamat datang ✓ é\"); } }", "");
            expect(r, ExecutionStatus.SUCCESS);
            check(r.stdout().equals("Selamat datang ✓ é\n"), "stdout=" + r.stdout());
        });
        test("success: custom public class name", () -> {
            ExecutionResult r = run("public class Calculator { public static void main(String[] a) { System.out.print(\"ok\"); } }", "");
            expect(r, ExecutionStatus.SUCCESS);
            check(r.stdout().equals("ok"), "stdout=" + r.stdout());
        });
        test("success: package declaration", () -> {
            ExecutionResult r = run("package demo;\npublic class Hello { public static void main(String[] a) { System.out.print(\"pkg\"); } }", "");
            expect(r, ExecutionStatus.SUCCESS);
            check(r.stdout().equals("pkg"), "stdout=" + r.stdout());
        });
        test("success: stderr output with exit 0 is still success", () -> {
            ExecutionResult r = run("public class Main { public static void main(String[] a) { System.err.println(\"warn\"); } }", "");
            expect(r, ExecutionStatus.SUCCESS);
            check(r.stderr().equals("warn\n"), "stderr=" + r.stderr());
        });
        test("compile error: missing semicolon (null exit & time)", () -> {
            ExecutionResult r = run("public class Main {\n  public static void main(String[] a) {\n    int x = 5\n  }\n}", "");
            expect(r, ExecutionStatus.COMPILE_ERROR);
            check(r.exitCode() == null, "exit_code must be null, got " + r.exitCode());
            check(r.executionTimeMs() == null, "execution_time_ms must be null, got " + r.executionTimeMs());
            check(r.stderr().contains("Main.java:3: error: ';' expected"), "stderr=" + r.stderr());
            check(!r.stderr().contains("mplab-java-"), "temp path leaked: " + r.stderr());
        });
        test("compile error: type mismatch (null exit & time)", () -> {
            ExecutionResult r = run("public class Main { public static void main(String[] a) { int n = \"text\"; } }", "");
            expect(r, ExecutionStatus.COMPILE_ERROR);
            check(r.exitCode() == null && r.executionTimeMs() == null, "exit=" + r.exitCode() + " time=" + r.executionTimeMs());
            check(r.stderr().contains("incompatible types"), "stderr=" + r.stderr());
        });
        test("compile timeout -> compile_error (null exit & time)", () -> {
            ExecutorConfig fast = ExecutorConfig.fromEnvironment();
            fast.compileTimeLimitMs = 1; // force javac timeout
            // Use local sandbox here because Docker's `timeout` rounds limits up to whole seconds.
            JavaExecutor fastExec = new JavaExecutor(fast, new Sandbox.Local(fast.javaHome));
            ExecutionResult r = fastExec.execute(new ExecutionRequest("java",
                    "public class Main { public static void main(String[] a) { System.out.println(1); } }", ""));
            expect(r, ExecutionStatus.COMPILE_ERROR);
            check(r.exitCode() == null && r.executionTimeMs() == null, "exit=" + r.exitCode() + " time=" + r.executionTimeMs());
            check(!r.stderr().isBlank(), "stderr must explain compile timeout");
        });
        test("runtime error: uncaught exception", () -> {
            ExecutionResult r = run("public class Main {\n public static void main(String[] a) {\n  int z = 0;\n  System.out.println(10 / z);\n }\n}", "");
            expect(r, ExecutionStatus.RUNTIME_ERROR);
            check(Integer.valueOf(1).equals(r.exitCode()), "exit=" + r.exitCode());
            check(r.executionTimeMs() != null && r.executionTimeMs() >= 0, "time=" + r.executionTimeMs());
            check(r.stderr().contains("java.lang.ArithmeticException: / by zero"), "stderr=" + r.stderr());
        });
        test("runtime error: System.exit(3)", () -> {
            ExecutionResult r = run("public class Main { public static void main(String[] a) { System.exit(3); } }", "");
            expect(r, ExecutionStatus.RUNTIME_ERROR);
            check(Integer.valueOf(3).equals(r.exitCode()), "exit=" + r.exitCode());
            check(r.executionTimeMs() != null, "time=null");
        });
        test("runtime error: no main method", () -> {
            ExecutionResult r = run("public class Main { static void hello() {} }", "");
            expect(r, ExecutionStatus.RUNTIME_ERROR);
            check(r.exitCode() != null && r.exitCode() != 0, "exit=" + r.exitCode());
        });
        test("timeout: exit_code=null, execution_time_ms=limit", () -> {
            ExecutionResult r = run("public class Main { public static void main(String[] a) { while (true) { } } }", "");
            expect(r, ExecutionStatus.TIMEOUT);
            check(r.exitCode() == null, "exit=" + r.exitCode());
            check(Long.valueOf(testTimeLimitMs).equals(r.executionTimeMs()),
                    "expected exact limit " + testTimeLimitMs + " but got " + r.executionTimeMs());
        });
        test("memory limit: huge allocation -> runtime_error", () -> {
            ExecutionResult r = run("public class Main { public static void main(String[] a) { long[][] x = new long[1000][];"
                    + " for (int i = 0; i < 1000; i++) x[i] = new long[1_000_000]; } }", "");
            expect(r, ExecutionStatus.RUNTIME_ERROR);
            check(r.exitCode() != null && r.exitCode() != 0, "exit=" + r.exitCode());
            check(r.executionTimeMs() != null, "time=null");
        });
        test("output limit: output is truncated", () -> {
            ExecutionResult r = run("public class Main { public static void main(String[] a) { for (int i = 0; i < 100000; i++) System.out.println(i); } }", "");
            check(r.truncated(), "truncated=false");
            check(r.stdout().length() <= 10_000, "len=" + r.stdout().length());
        });
        test("empty source -> compile_error (null exit & time)", () -> {
            ExecutionResult r = run("   ", "");
            expect(r, ExecutionStatus.COMPILE_ERROR);
            check(r.exitCode() == null && r.executionTimeMs() == null, "exit=" + r.exitCode() + " time=" + r.executionTimeMs());
        });
        test("unsupported language (null exit & time)", () -> {
            ExecutionResult r = executor.execute(new ExecutionRequest("python", "print(1)", ""));
            expect(r, ExecutionStatus.UNSUPPORTED_LANGUAGE);
            check(r.exitCode() == null && r.executionTimeMs() == null, "exit=" + r.exitCode() + " time=" + r.executionTimeMs());
        });
        test("docker: compile/run exits 125, 126, 127 -> internal_error", () -> {
            for (int code : new int[] {125, 126, 127}) {
                JavaExecutor compileErr = new JavaExecutor(new ExecutorConfig(), fakeDockerSandbox(code, 0, 0, ""));
                ExecutionResult cr = compileErr.execute(new ExecutionRequest("java", "class Main{}", ""));
                expect(cr, ExecutionStatus.INTERNAL_ERROR);
                check(cr.exitCode() == null && cr.executionTimeMs() == null,
                        "compile exit " + code + ": exit=" + cr.exitCode() + " time=" + cr.executionTimeMs());

                JavaExecutor runErr = new JavaExecutor(new ExecutorConfig(),
                        fakeDockerSandbox(0, code, 0, "docker: Error response from daemon"));
                ExecutionResult rr = runErr.execute(new ExecutionRequest("java", "class Main{}", ""));
                expect(rr, ExecutionStatus.INTERNAL_ERROR);
                check(rr.exitCode() == null && rr.executionTimeMs() == null,
                        "run exit " + code + ": exit=" + rr.exitCode() + " time=" + rr.executionTimeMs());
            }
        });
        test("docker: user System.exit(127) -> runtime_error (not internal_error)", () -> {
            JavaExecutor userExit = new JavaExecutor(new ExecutorConfig(), fakeDockerSandbox(0, 127, 0, ""));
            ExecutionResult r = userExit.execute(new ExecutionRequest("java", "class Main{}", ""));
            expect(r, ExecutionStatus.RUNTIME_ERROR);
            check(Integer.valueOf(127).equals(r.exitCode()), "exit=" + r.exitCode());
        });
        test("docker: slow startup + exit 0 is success, not timeout", () -> {
            ExecutorConfig slowCfg = new ExecutorConfig();
            slowCfg.runTimeLimitMs = 200;
            JavaExecutor slowExec = new JavaExecutor(slowCfg, fakeDockerSandbox(0, 0, 1300));
            ExecutionResult r = slowExec.execute(new ExecutionRequest("java", "class Main{}", ""));
            expect(r, ExecutionStatus.SUCCESS);
            check(Integer.valueOf(0).equals(r.exitCode()), "exit=" + r.exitCode());
            check(r.executionTimeMs() != null && r.executionTimeMs() > slowCfg.runTimeLimitMs + 1000,
                    "expected elapsed > limit+1000, got " + r.executionTimeMs());
        });

        // --- CLI contract (API_SPEC §7): stdin -> 5-field JSON on stdout ------------------------
        test("cli: CliMain outputs exact 5 spec fields", () -> {
            InputStream origIn = System.in;
            PrintStream origOut = System.out;
            try {
                String reqJson = "{\"language\":\"java\",\"source_code\":\"public class Main{public static void main(String[] a){System.out.print(42);}}\",\"stdin\":\"\"}";
                System.setIn(new ByteArrayInputStream(reqJson.getBytes(StandardCharsets.UTF_8)));
                ByteArrayOutputStream baos = new ByteArrayOutputStream();
                System.setOut(new PrintStream(baos, true, StandardCharsets.UTF_8));
                CliMain.main(new String[0]);
                String out = baos.toString(StandardCharsets.UTF_8).trim();
                Map<?, ?> m = (Map<?, ?>) Json.parse(out);
                check(m.keySet().equals(Set.of("status", "stdout", "stderr", "exit_code", "execution_time_ms")),
                        "keys=" + m.keySet());
                check("success".equals(m.get("status")) && "42".equals(m.get("stdout"))
                        && Long.valueOf(0).equals(m.get("exit_code")), out);
            } finally {
                System.setIn(origIn);
                System.setOut(origOut);
            }
        });

        // --- Dev ApiServer HTTP integration (API_SPEC §6 & §2) ----------------------------------
        ApiServer server = new ApiServer("127.0.0.1", 0, null, config);
        server.start();
        String base = "http://127.0.0.1:" + server.port();
        HttpClient http = HttpClient.newHttpClient();
        try {
            test("http: GET /api/languages matches API_SPEC §6 array", () -> {
                HttpResponse<String> res = get(http, base + "/api/languages");
                List<?> list = (List<?>) Json.parse(res.body());
                check(list.size() == 10, "size=" + list.size());
                Map<?, ?> javaEntry = (Map<?, ?>) list.get(2);
                check("java".equals(javaEntry.get("value")) && "Java".equals(javaEntry.get("name"))
                        && Boolean.TRUE.equals(javaEntry.get("available")), res.body());
            });
            test("http: POST /api/execute java", () -> {
                HttpResponse<String> res = post(http, base + "/api/execute",
                        "{\"language\":\"java\",\"source_code\":\"public class Main{public static void main(String[] a){System.out.println(10 + 20);}}\",\"stdin\":\"\"}");
                Map<?, ?> m = (Map<?, ?>) Json.parse(res.body());
                check(res.statusCode() == 200, "http " + res.statusCode());
                check("success".equals(m.get("status")) && "30\n".equals(m.get("stdout"))
                        && Long.valueOf(0).equals(m.get("exit_code")), res.body());
            });
            test("http: unsupported language -> 400 unsupported_language", () -> {
                HttpResponse<String> res = post(http, base + "/api/execute", "{\"language\":\"cobol\",\"source_code\":\"x\"}");
                Map<?, ?> m = (Map<?, ?>) Json.parse(res.body());
                check(res.statusCode() == 400 && "unsupported_language".equals(m.get("status"))
                        && m.get("exit_code") == null && m.get("execution_time_ms") == null, res.body());
            });
            test("http: malformed JSON -> 400 internal_error", () -> {
                HttpResponse<String> res = post(http, base + "/api/execute", "{oops");
                Map<?, ?> m = (Map<?, ?>) Json.parse(res.body());
                check(res.statusCode() == 400 && "internal_error".equals(m.get("status"))
                        && m.get("exit_code") == null && m.get("execution_time_ms") == null, res.body());
            });
            test("http: GET /api/execute -> 405", () ->
                    check(get(http, base + "/api/execute").statusCode() == 405, "expected 405"));
        } finally {
            server.stop();
        }

        System.out.println();
        System.out.printf("%d passed, %d failed%n", passed, failures.size());
        for (String f : failures) {
            System.out.println("  FAILED: " + f);
        }
        System.exit(failures.isEmpty() ? 0 : 1);
    }

    // ---------------------------------------------------------------- mini framework

    interface Body {
        void run() throws Exception;
    }

    private static void test(String name, Body body) {
        long t = System.currentTimeMillis();
        try {
            body.run();
            passed++;
            System.out.printf("  PASS  %-55s %5d ms%n", name, System.currentTimeMillis() - t);
        } catch (Throwable e) {
            failures.add(name + " -> " + e.getMessage());
            System.out.printf("  FAIL  %-55s %s%n", name, e.getMessage());
        }
    }

    private static void check(boolean cond, String detail) {
        if (!cond) {
            throw new AssertionError(detail);
        }
    }

    private static void expect(ExecutionResult r, ExecutionStatus s) {
        check(r.status() == s, "expected " + s.wire() + " but was " + r.status().wire()
                + " (message=" + r.message() + ", stderr=" + r.stderr().strip() + ")");
    }

    private static ExecutionResult run(String code, String stdin) {
        return executor.execute(new ExecutionRequest("java", code, stdin));
    }

    private static HttpResponse<String> get(HttpClient c, String url) throws Exception {
        return c.send(HttpRequest.newBuilder(URI.create(url)).GET().build(), HttpResponse.BodyHandlers.ofString());
    }

    private static HttpResponse<String> post(HttpClient c, String url, String json) throws Exception {
        return c.send(HttpRequest.newBuilder(URI.create(url)).header("Content-Type", "application/json")
                .POST(HttpRequest.BodyPublishers.ofString(json)).build(), HttpResponse.BodyHandlers.ofString());
    }

    public static final class FakeChild {
        public static void main(String[] args) throws Exception {
            long sleepMs = Long.parseLong(args[0]);
            int code = Integer.parseInt(args[1]);
            String err = args.length > 2 ? args[2] : "";
            if (sleepMs > 0) {
                Thread.sleep(sleepMs);
            }
            if (!err.isEmpty()) {
                System.err.println(err);
            }
            System.exit(code);
        }
    }

    private static Sandbox fakeDockerSandbox(int compileExit, int runExit, long runSleepMs) {
        return fakeDockerSandbox(compileExit, runExit, runSleepMs, "");
    }

    private static Sandbox fakeDockerSandbox(int compileExit, int runExit, long runSleepMs, String runStderr) {
        String javaBin = ProcessHandle.current().info().command().orElse("java");
        String cp = System.getProperty("java.class.path");
        return new Sandbox() {
            @Override public String name() { return "docker"; }
            @Override public Integer timeoutExitCode() { return 124; }
            @Override public Integer memoryKilledExitCode() { return 137; }
            @Override public List<String> command(String tool, List<String> args, Path workDir, boolean writable, long timeoutMs, String containerName) {
                boolean isRun = !"javac".equals(tool);
                int code = isRun ? runExit : compileExit;
                long sleep = isRun ? runSleepMs : 0;
                String err = (isRun && runStderr != null) ? runStderr : "";
                return List.of(javaBin, "-cp", cp, FakeChild.class.getName(),
                        String.valueOf(sleep), String.valueOf(code), err);
            }
        };
    }
}

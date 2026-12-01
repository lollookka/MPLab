package mplab.javarunner;

import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;

/**
 * Dependency-free test suite for the Java module (unit + HTTP integration).
 * Run with scripts/test.ps1 or scripts/test.sh. Exit code is non-zero if any test fails.
 */
public final class ModuleTests {

    private static final List<String> failures = new ArrayList<>();
    private static int passed;

    private static JavaExecutor executor;

    public static void main(String[] args) throws Exception {
        ExecutorConfig config = ExecutorConfig.fromEnvironment();
        config.runTimeLimitMs = 3000;
        config.maxOutputBytes = 10_000;
        config.memoryMb = 64;
        executor = new JavaExecutor(config);
        System.out.println("Toolchain: " + executor.version() + "   sandbox: " + executor.sandboxName());
        System.out.println();

        // --- unit: JSON + source analysis -------------------------------------------------------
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

        // --- executor: the four scenarios required by Task E -----------------------------------
        test("success: hello world", () -> {
            ExecutionResult r = run("public class Main { public static void main(String[] a) { System.out.println(10 + 20); } }", "");
            expect(r, ExecutionStatus.SUCCESS);
            check(r.stdout().equals("30\n"), "stdout=" + r.stdout());
            check(r.exitCode() == 0, "exit=" + r.exitCode());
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
        test("compile error: missing semicolon", () -> {
            ExecutionResult r = run("public class Main {\n  public static void main(String[] a) {\n    int x = 5\n  }\n}", "");
            expect(r, ExecutionStatus.COMPILE_ERROR);
            check("compile".equals(r.stage()), "stage=" + r.stage());
            check(r.stderr().contains("Main.java:3: error: ';' expected"), "stderr=" + r.stderr());
            check(!r.stderr().contains("mplab-java-"), "temp path leaked: " + r.stderr());
        });
        test("compile error: type mismatch (static type checking)", () -> {
            ExecutionResult r = run("public class Main { public static void main(String[] a) { int n = \"text\"; } }", "");
            expect(r, ExecutionStatus.COMPILE_ERROR);
            check(r.stderr().contains("incompatible types"), "stderr=" + r.stderr());
        });
        test("runtime error: uncaught exception", () -> {
            ExecutionResult r = run("public class Main {\n public static void main(String[] a) {\n  int z = 0;\n  System.out.println(10 / z);\n }\n}", "");
            expect(r, ExecutionStatus.RUNTIME_ERROR);
            check(r.exitCode() == 1, "exit=" + r.exitCode());
            check(r.stderr().contains("java.lang.ArithmeticException: / by zero"), "stderr=" + r.stderr());
            check(r.message().contains("ArithmeticException"), "message=" + r.message());
        });
        test("runtime error: System.exit(3)", () -> {
            ExecutionResult r = run("public class Main { public static void main(String[] a) { System.exit(3); } }", "");
            expect(r, ExecutionStatus.RUNTIME_ERROR);
            check(r.exitCode() == 3, "exit=" + r.exitCode());
        });
        test("runtime error: no main method", () -> {
            ExecutionResult r = run("public class Main { static void hello() {} }", "");
            expect(r, ExecutionStatus.RUNTIME_ERROR);
        });
        test("timeout: infinite loop is killed", () -> {
            ExecutionResult r = run("public class Main { public static void main(String[] a) { while (true) { } } }", "");
            expect(r, ExecutionStatus.TIMEOUT);
            check(r.exitCode() == null, "exit=" + r.exitCode());
        });
        test("memory: huge allocation", () -> {
            ExecutionResult r = run("public class Main { public static void main(String[] a) { long[][] x = new long[1000][];"
                    + " for (int i = 0; i < 1000; i++) x[i] = new long[1_000_000]; } }", "");
            expect(r, ExecutionStatus.MEMORY_LIMIT_EXCEEDED);
        });
        test("output limit: output is truncated", () -> {
            ExecutionResult r = run("public class Main { public static void main(String[] a) { for (int i = 0; i < 100000; i++) System.out.println(i); } }", "");
            check(r.truncated(), "truncated=false");
            check(r.stdout().length() <= 10_000, "len=" + r.stdout().length());
        });
        test("invalid request: empty source", () -> expect(run("   ", ""), ExecutionStatus.INVALID_REQUEST));
        test("unsupported language passed to java module", () ->
                expect(executor.execute(new ExecutionRequest("python", "print(1)", "")), ExecutionStatus.UNSUPPORTED_LANGUAGE));

        // --- HTTP integration --------------------------------------------------------------------
        ApiServer server = new ApiServer("127.0.0.1", 0, null, config);
        server.start();
        String base = "http://127.0.0.1:" + server.port();
        HttpClient http = HttpClient.newHttpClient();
        try {
            test("http: GET /api/health", () -> {
                HttpResponse<String> res = get(http, base + "/api/health");
                check(res.statusCode() == 200 && res.body().contains("\"status\":\"ok\""), res.body());
            });
            test("http: GET /api/languages lists 10 languages", () -> {
                HttpResponse<String> res = get(http, base + "/api/languages");
                Map<?, ?> m = (Map<?, ?>) Json.parse(res.body());
                check(((List<?>) m.get("languages")).size() == 10, res.body());
            });
            test("http: POST /api/execute java (brief example)", () -> {
                HttpResponse<String> res = post(http, base + "/api/execute",
                        "{\"language\":\"java\",\"source_code\":\"public class Main{public static void main(String[] a){System.out.println(10 + 20);}}\",\"stdin\":\"\"}");
                Map<?, ?> m = (Map<?, ?>) Json.parse(res.body());
                check(res.statusCode() == 200, "http " + res.statusCode());
                check("success".equals(m.get("status")) && "30\n".equals(m.get("stdout"))
                        && Long.valueOf(0).equals(m.get("exit_code")), res.body());
            });
            test("http: unsupported language -> 400 unsupported_language", () -> {
                HttpResponse<String> res = post(http, base + "/api/execute", "{\"language\":\"cobol\",\"source_code\":\"x\"}");
                check(res.statusCode() == 400 && res.body().contains("\"unsupported_language\""), res.statusCode() + " " + res.body());
            });
            test("http: malformed JSON -> 400 invalid_request", () -> {
                HttpResponse<String> res = post(http, base + "/api/execute", "{oops");
                check(res.statusCode() == 400 && res.body().contains("\"invalid_request\""), res.statusCode() + " " + res.body());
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
}

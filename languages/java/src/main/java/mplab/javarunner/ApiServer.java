package mplab.javarunner;

import com.sun.net.httpserver.Headers;
import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;

import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.stream.Collectors;
import java.util.stream.Stream;

/**
 * Local-development HTTP adapter for the Java module, built only on the JDK's
 * {@code com.sun.net.httpserver}.
 *
 * <p><strong>Development only — do NOT run on the faculty VM.</strong> In production, the Group 2
 * execution controller invokes {@code languages/java/execute} directly per {@code API_SPEC.md} §7.
 *
 * <p>Endpoints:
 * <ul>
 *   <li>{@code POST /api/execute} — shared execution API (Java handled here; the other nine languages
 *       answer {@code unsupported_language});</li>
 *   <li>{@code GET /api/languages} — language list in {@code API_SPEC.md} §6 format;</li>
 *   <li>{@code GET /api/health} — liveness / version probe;</li>
 *   <li>{@code GET /*} — serves the shared web interface (frontend/) for local development.</li>
 * </ul>
 */
public final class ApiServer {

    private static final int MAX_BODY_BYTES = 256 * 1024;

    /** id, display name, toolchain, owning group. Order is the order shown in the UI. */
    static final String[][] LANGUAGES = {
            {"c", "C", "GCC", "1"},
            {"cpp", "C++", "G++", "2"},
            {"java", "Java", "OpenJDK", "3"},
            {"python", "Python", "CPython", "4"},
            {"javascript", "JavaScript", "Node.js", "5"},
            {"go", "Go", "Go toolchain", "6"},
            {"ruby", "Ruby", "Ruby interpreter", "7"},
            {"php", "PHP", "PHP CLI", "8"},
            {"haskell", "Haskell", "GHC", "9"},
            {"prolog", "Prolog", "SWI-Prolog", "10"},
    };

    private final HttpServer server;
    private final JavaExecutor java;
    private final Path staticRoot;

    public ApiServer(String host, int port, Path staticRoot, ExecutorConfig config) throws IOException {
        this.java = new JavaExecutor(config);
        this.staticRoot = staticRoot == null ? null : staticRoot.toAbsolutePath().normalize();
        this.server = HttpServer.create(new InetSocketAddress(host, port), 64);
        ExecutorService pool = Executors.newFixedThreadPool(Math.max(4, config.maxConcurrent * 2));
        server.setExecutor(pool);
        server.createContext("/api/execute", this::handleExecute);
        server.createContext("/api/languages", this::handleLanguages);
        server.createContext("/api/health", this::handleHealth);
        server.createContext("/api/examples", this::handleExamples);
        server.createContext("/", this::handleStatic);
    }

    /** Directory holding the Java concept examples (Task D). Defaults to ./examples. */
    private Path examplesDir = Path.of("examples");

    public ApiServer examplesDir(Path dir) {
        this.examplesDir = dir;
        return this;
    }

    public void start() {
        server.start();
    }

    public void stop() {
        server.stop(0);
        if (server.getExecutor() instanceof ExecutorService) {
            ((ExecutorService) server.getExecutor()).shutdownNow();
        }
    }

    public int port() {
        return server.getAddress().getPort();
    }

    // ---------------------------------------------------------------- handlers

    private void handleExecute(HttpExchange ex) throws IOException {
        try {
            if (preflight(ex)) {
                return;
            }
            if (!"POST".equals(ex.getRequestMethod())) {
                sendJson(ex, 405, error(ExecutionStatus.INTERNAL_ERROR, "Use POST /api/execute"));
                return;
            }
            byte[] body = readBody(ex.getRequestBody());
            if (body == null) {
                sendJson(ex, 413, error(ExecutionStatus.INTERNAL_ERROR, "Request body larger than " + MAX_BODY_BYTES + " bytes"));
                return;
            }
            ExecutionRequest req;
            try {
                req = ExecutionRequest.fromJson(Json.parse(new String(body, StandardCharsets.UTF_8)));
            } catch (IllegalArgumentException e) {
                sendJson(ex, 400, error(ExecutionStatus.INTERNAL_ERROR, e.getMessage()));
                return;
            }
            String lang = req.language() == null ? "" : req.language().trim().toLowerCase();
            long started = System.currentTimeMillis();
            ExecutionResult result;
            if ("java".equals(lang)) {
                result = java.execute(req);
            } else {
                result = unsupported(lang);
            }
            log(ex, lang, result, System.currentTimeMillis() - started);
            int http = result.status() == ExecutionStatus.UNSUPPORTED_LANGUAGE ? 400
                    : result.status() == ExecutionStatus.INTERNAL_ERROR ? 500 : 200;
            sendJson(ex, http, result.toJson());
        } catch (RuntimeException e) {
            sendJson(ex, 500, error(ExecutionStatus.INTERNAL_ERROR, "Unexpected server error: " + e));
        }
    }

    private ExecutionResult unsupported(String lang) {
        for (String[] l : LANGUAGES) {
            if (l[0].equals(lang)) {
                return ExecutionResult.of(ExecutionStatus.UNSUPPORTED_LANGUAGE,
                                l[1] + " is not integrated into this server yet (owned by Group " + l[3] + ")")
                        .language(lang);
            }
        }
        return ExecutionResult.of(ExecutionStatus.UNSUPPORTED_LANGUAGE,
                "Unknown language '" + lang + "'. Supported ids: c, cpp, java, python, javascript, go, ruby, php, haskell, prolog")
                .language(lang.isEmpty() ? null : lang);
    }

    /** GET /api/languages in API_SPEC.md v1.1 Section 6 format: [{value, name, available}]. */
    private void handleLanguages(HttpExchange ex) throws IOException {
        if (preflight(ex)) {
            return;
        }
        List<Object> list = new ArrayList<>();
        for (String[] l : LANGUAGES) {
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("value", l[0]);
            m.put("name", l[1]);
            m.put("available", "java".equals(l[0]));
            list.add(m);
        }
        sendJson(ex, 200, Json.write(list));
    }

    private void handleHealth(HttpExchange ex) throws IOException {
        if (preflight(ex)) {
            return;
        }
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("status", "ok");
        m.put("module", "java");
        m.put("version", java.version());
        m.put("sandbox", java.sandboxName());
        sendJson(ex, 200, Json.write(m));
    }

    /**
     * GET /api/examples/java - demonstration programs. The title is the first "//" comment line and the
     * concept is the second one. Other languages return an empty list until their groups add examples.
     */
    private void handleExamples(HttpExchange ex) throws IOException {
        if (preflight(ex)) {
            return;
        }
        String lang = ex.getRequestURI().getPath().replaceFirst("^/api/examples/?", "").toLowerCase();
        List<Object> list = new ArrayList<>();
        if ("java".equals(lang) && Files.isDirectory(examplesDir)) {
            List<Path> files;
            try (Stream<Path> s = Files.list(examplesDir)) {
                files = s.filter(p -> p.toString().endsWith(".java")).sorted().collect(Collectors.toList());
            }
            for (Path p : files) {
                String code = Files.readString(p, StandardCharsets.UTF_8);
                List<String> comments = new ArrayList<>();
                for (String line : code.split("\n", 6)) {
                    if (line.startsWith("//")) {
                        comments.add(line.substring(2).trim());
                    }
                }
                String id = p.getFileName().toString().replaceFirst("\\.java$", "");
                Map<String, Object> m = new LinkedHashMap<>();
                m.put("id", id);
                m.put("title", comments.isEmpty() ? id : comments.get(0));
                m.put("concept", comments.size() > 1 ? comments.get(1) : "");
                m.put("source_code", code.replace("\r\n", "\n"));
                list.add(m);
            }
        }
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("language", lang);
        body.put("examples", list);
        sendJson(ex, 200, Json.write(body));
    }

    private void handleStatic(HttpExchange ex) throws IOException {
        if (staticRoot == null || !"GET".equals(ex.getRequestMethod()) && !"HEAD".equals(ex.getRequestMethod())) {
            send(ex, 404, "text/plain; charset=utf-8", "Not found".getBytes(StandardCharsets.UTF_8));
            return;
        }
        String raw = ex.getRequestURI().getPath();
        String rel = raw.equals("/") ? "index.html" : raw.substring(1);
        Path file = staticRoot.resolve(rel).normalize();
        if (!file.startsWith(staticRoot)) { // path traversal guard
            send(ex, 403, "text/plain; charset=utf-8", "Forbidden".getBytes(StandardCharsets.UTF_8));
            return;
        }
        if (Files.isDirectory(file)) {
            file = file.resolve("index.html");
        }
        if (!Files.isRegularFile(file)) {
            send(ex, 404, "text/plain; charset=utf-8", "Not found".getBytes(StandardCharsets.UTF_8));
            return;
        }
        ex.getResponseHeaders().set("Cache-Control", "no-cache");
        send(ex, 200, contentType(file), Files.readAllBytes(file));
    }

    // ---------------------------------------------------------------- helpers

    /** Handles CORS so the UI can also be served from a different origin (e.g. VS Code Live Server). */
    private static boolean preflight(HttpExchange ex) throws IOException {
        Headers h = ex.getResponseHeaders();
        h.set("Access-Control-Allow-Origin", "*");
        h.set("Access-Control-Allow-Methods", "GET, POST, OPTIONS");
        h.set("Access-Control-Allow-Headers", "Content-Type");
        if ("OPTIONS".equals(ex.getRequestMethod())) {
            ex.sendResponseHeaders(204, -1);
            ex.close();
            return true;
        }
        return false;
    }

    private static byte[] readBody(InputStream in) throws IOException {
        byte[] data = in.readNBytes(MAX_BODY_BYTES + 1);
        return data.length > MAX_BODY_BYTES ? null : data;
    }

    private static String error(ExecutionStatus status, String message) {
        return ExecutionResult.of(status, message)
                .stderr(message == null ? "" : message + "\n")
                .exitCode(null)
                .executionTimeMs(null)
                .language(null)
                .toJson();
    }

    private static void sendJson(HttpExchange ex, int code, String json) throws IOException {
        send(ex, code, "application/json; charset=utf-8", json.getBytes(StandardCharsets.UTF_8));
    }

    private static void send(HttpExchange ex, int code, String type, byte[] body) throws IOException {
        ex.getResponseHeaders().set("Content-Type", type);
        boolean head = "HEAD".equals(ex.getRequestMethod());
        ex.sendResponseHeaders(code, head ? -1 : body.length);
        if (!head) {
            try (OutputStream os = ex.getResponseBody()) {
                os.write(body);
            }
        }
        ex.close();
    }

    private static String contentType(Path file) {
        String n = file.getFileName().toString().toLowerCase();
        if (n.endsWith(".html")) return "text/html; charset=utf-8";
        if (n.endsWith(".css")) return "text/css; charset=utf-8";
        if (n.endsWith(".js")) return "text/javascript; charset=utf-8";
        if (n.endsWith(".json")) return "application/json; charset=utf-8";
        if (n.endsWith(".svg")) return "image/svg+xml";
        if (n.endsWith(".png")) return "image/png";
        if (n.endsWith(".ico")) return "image/x-icon";
        if (n.endsWith(".md") || n.endsWith(".txt") || n.endsWith(".java")) return "text/plain; charset=utf-8";
        return "application/octet-stream";
    }

    private static void log(HttpExchange ex, String lang, ExecutionResult r, long ms) {
        System.out.printf("%tT %s execute lang=%s status=%s exit=%s %dms%n",
                System.currentTimeMillis(), ex.getRemoteAddress().getAddress().getHostAddress(),
                lang.isEmpty() ? "-" : lang, r.status().wire(), r.exitCode(), ms);
    }

    // ---------------------------------------------------------------- main

    public static void main(String[] args) throws IOException {
        String host = "127.0.0.1";
        int port = 8080;
        Path staticRoot = null;
        Path examples = Path.of("examples");
        for (int i = 0; i < args.length; i++) {
            switch (args[i]) {
                case "--host": host = args[++i]; break;
                case "--port": port = Integer.parseInt(args[++i]); break;
                case "--static": staticRoot = Path.of(args[++i]); break;
                case "--examples": examples = Path.of(args[++i]); break;
                case "--help":
                    System.out.println("Usage: java -cp build/classes mplab.javarunner.ApiServer "
                            + "[--host 127.0.0.1] [--port 8080] [--static ../../frontend] [--examples examples]");
                    return;
                default:
                    System.err.println("Unknown option " + args[i]);
                    System.exit(2);
            }
        }
        ExecutorConfig config = ExecutorConfig.fromEnvironment();
        boolean loopback = "127.0.0.1".equals(host) || "localhost".equalsIgnoreCase(host) || "::1".equals(host);
        if (!loopback && "local".equalsIgnoreCase(config.sandbox)) {
            System.err.println("Refusing to bind ApiServer to non-loopback host '" + host
                    + "' with MPLAB_SANDBOX=local. ApiServer is for local development only.");
            System.exit(2);
        }
        ApiServer s = new ApiServer(host, port, staticRoot, config).examplesDir(examples);
        s.start();
        System.out.println("MPLab Java module listening on http://" + host + ":" + s.port());
        System.out.println("  toolchain : " + s.java.version());
        System.out.println("  sandbox   : " + s.java.sandboxName()
                + ("local".equals(s.java.sandboxName()) ? "  (development only - set MPLAB_SANDBOX=docker on the VM)" : ""));
        System.out.println("  limits    : time " + config.runTimeLimitMs + " ms, heap " + config.memoryMb + " MB");
        System.out.println("  web UI    : " + (staticRoot == null ? "(not served)" : staticRoot.toAbsolutePath().normalize()));
    }
}

const { spawnSync } = require("child_process");
const fs = require("fs");
const os = require("os");
const path = require("path");

let input = "";
process.stdin.setEncoding("utf8");
process.stdin.on("data", (chunk) => (input += chunk));
process.stdin.on("end", () => {
  let req;
  try {
    req = JSON.parse(input);
  } catch (e) {
    console.log(JSON.stringify({ stdout: "", stderr: "Invalid JSON input", exit_code: 1 }));
    return;
  }

  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "js-exec-"));
  const file = path.join(dir, "main.js");
  fs.writeFileSync(file, req.source_code || "");

  const result = spawnSync(process.execPath, [file], {
    input: req.stdin || "",
    encoding: "utf8",
    timeout: 10000,
  });

  fs.rmSync(dir, { recursive: true, force: true });

  console.log(
    JSON.stringify({
      stdout: result.stdout || "",
      stderr: result.stderr || (result.error ? String(result.error.message) : ""),
      exit_code: result.status === null ? 1 : result.status,
    })
  );
});
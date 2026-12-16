// Example 5: Reading Standard Input (stdin) and Control Flow
const fs = require("fs");

const raw = fs.readFileSync(0, "utf8").trim();
if (raw.length === 0) {
  console.log("Sum: 0");
  process.exit(0);
}

const numbers = raw.split(/\s+/).map(Number);
const sum = numbers.reduce((acc, n) => acc + n, 0);

console.log(`Count: ${numbers.length}`);
console.log(`Sum: ${sum}`);
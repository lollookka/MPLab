// Example 3: Higher-Order Functions and Array Pipelines
const scores = [58, 92, 74, 88, 45, 96];

const isPassing = (minScore) => (score) => score >= minScore;

const passed = scores.filter(isPassing(70));
const curved = passed.map((s) => Math.min(100, s + 3));
const average = curved.reduce((sum, s) => sum + s, 0) / curved.length;

console.log("Passed:", JSON.stringify(passed));
console.log("Curved:", JSON.stringify(curved));
console.log("Average:", average.toFixed(2));
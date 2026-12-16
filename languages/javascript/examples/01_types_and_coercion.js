// Example 1: Primitive Types, Type Coercion, and Equality
const values = [42, "42", true, null, undefined, Symbol("id"), 10n];

for (const v of values) {
  console.log(`${String(v).padEnd(10)} -> typeof: ${typeof v}`);
}

// Loose (==) vs Strict (===) equality
console.log("42 == '42':", 42 == "42");
console.log("42 === '42':", 42 === "42");
console.log("null == undefined:", null == undefined);
console.log("null === undefined:", null === undefined);

// Explicit type conversions
console.log("Number('15') + 27 =", Number("15") + 27);
console.log("Boolean('') =", Boolean(""));
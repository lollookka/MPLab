// Example 2: Lexical Scope and Closures
function scopeDemo() {
  var functionScoped = "visible outside block";
  if (true) {
    var functionScoped = "overwritten inside block";
    let blockScoped = "only inside if-block";
    console.log("Inside block:", blockScoped);
  }
  console.log("After block:", functionScoped);
}

function createCounter(initial = 0) {
  let count = initial; // private variable captured by closure
  return {
    increment() {
      count += 1;
      return count;
    },
    value() {
      return count;
    },
  };
}

scopeDemo();
const counter = createCounter(10);
console.log("After increment 1:", counter.increment());
console.log("After increment 2:", counter.increment());
console.log("Current value:", counter.value());
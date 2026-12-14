// Example 4: Recursion and Memoization
function factorial(n) {
  if (n <= 1) return 1;
  return n * factorial(n - 1);
}

function fibMemo(n, memo = {}) {
  if (n <= 1) return n;
  if (n in memo) return memo[n];
  memo[n] = fibMemo(n - 1, memo) + fibMemo(n - 2, memo);
  return memo[n];
}

console.log("factorial(6) =", factorial(6));
console.log("fib(10) =", fibMemo(10));
console.log("fib(30) =", fibMemo(30));
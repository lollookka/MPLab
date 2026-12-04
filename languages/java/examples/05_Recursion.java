// Recursion
// Base/recursive case, naive vs memoised Fibonacci, Towers of Hanoi, StackOverflowError (no TCO)

import java.util.HashMap;
import java.util.Map;

public class Recursion {
    private static long naiveCalls = 0;
    private static long memoCalls = 0;

    static long factorial(int n) {
        if (n <= 1) return 1; // base case
        return n * factorial(n - 1);
    }

    static long fibNaive(int n) {
        naiveCalls++;
        if (n <= 1) return n;
        return fibNaive(n - 1) + fibNaive(n - 2);
    }

    static long fibMemo(int n, Map<Integer, Long> cache) {
        memoCalls++;
        if (n <= 1) return n;
        Long cached = cache.get(n);
        if (cached != null) return cached;
        long result = fibMemo(n - 1, cache) + fibMemo(n - 2, cache);
        cache.put(n, result);
        return result;
    }

    static void hanoi(int n, char from, char to, char aux) {
        if (n == 0) return;
        hanoi(n - 1, from, aux, to);
        System.out.println("  Move disk " + n + " from " + from + " -> " + to);
        hanoi(n - 1, aux, to, from);
    }

    static int countdown(int n) {
        if (n == 0) return 0;
        return countdown(n - 1); // tail-recursive, but JVM does not optimise tail calls
    }

    public static void main(String[] args) {
        System.out.println("=== 1. Factorial (base + recursive case) ===");
        System.out.println("10! = " + factorial(10));

        System.out.println("\n=== 2. Naive vs memoised Fibonacci (n = 25) ===");
        long f1 = fibNaive(25);
        long f2 = fibMemo(25, new HashMap<>());
        System.out.printf("fibNaive(25) = %d  (%,d calls)%n", f1, naiveCalls);
        System.out.printf("fibMemo(25)  = %d  (%,d calls)%n", f2, memoCalls);

        System.out.println("\n=== 3. Towers of Hanoi (3 disks) ===");
        hanoi(3, 'A', 'C', 'B');

        System.out.println("\n=== 4. No tail-call optimisation (StackOverflowError) ===");
        try {
            countdown(1_000_000);
        } catch (StackOverflowError e) {
            System.out.println("Caught StackOverflowError: JVM has no tail-call optimisation.");
        }
    }
}

// Exception Handling
// Checked vs unchecked exceptions, multiple catch blocks, finally, custom exception, stdin parsing

import java.util.Scanner;

public class ExceptionHandling {
    // Custom checked exception (callers must declare or catch it)
    static class NegativeValueException extends Exception {
        NegativeValueException(int value) {
            super("Negative numbers are not allowed: " + value);
        }
    }

    static int divide100By(String token) throws NegativeValueException {
        int n = Integer.parseInt(token); // may throw unchecked NumberFormatException
        if (n < 0) {
            throw new NegativeValueException(n); // checked exception
        }
        return 100 / n; // may throw unchecked ArithmeticException when n == 0
    }

    public static void main(String[] args) {
        Scanner in = new Scanner(System.in);
        String line = in.hasNextLine() ? in.nextLine().trim() : "";
        if (line.isEmpty()) {
            line = "10 0 abc -5 4"; // default sample when stdin is empty
            System.out.println("No stdin provided — using default input: " + line);
        } else {
            System.out.println("Read from stdin: " + line);
        }

        System.out.println("\nComputing 100 / x for each token:");
        for (String token : line.split("\\s+")) {
            try {
                int result = divide100By(token);
                System.out.println("  100 / " + token + " = " + result);
            } catch (NumberFormatException e) {
                System.out.println("  '" + token + "' -> NumberFormatException (unchecked: not an integer)");
            } catch (ArithmeticException e) {
                System.out.println("  '" + token + "' -> ArithmeticException (unchecked: " + e.getMessage() + ")");
            } catch (NegativeValueException e) {
                System.out.println("  '" + token + "' -> NegativeValueException (checked: " + e.getMessage() + ")");
            } finally {
                // Always runs for each token, whether an exception occurred or not
            }
        }
        System.out.println("\nFinished processing all tokens safely.");
    }
}

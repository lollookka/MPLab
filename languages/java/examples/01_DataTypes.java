// Data Types
// Primitive sizes, integer overflow, casts, IEEE-754 floating point, == vs equals, Integer cache

public class DataTypes {
    public static void main(String[] args) {
        System.out.println("=== 1. Fixed primitive sizes (bytes) ===");
        System.out.printf("byte=%d, short=%d, int=%d, long=%d, float=%d, double=%d, char=%d%n",
                Byte.BYTES, Short.BYTES, Integer.BYTES, Long.BYTES,
                Float.BYTES, Double.BYTES, Character.BYTES);

        System.out.println("\n=== 2. Silent integer overflow (two's complement) ===");
        int max = Integer.MAX_VALUE;
        System.out.println("Integer.MAX_VALUE     = " + max);
        System.out.println("Integer.MAX_VALUE + 1 = " + (max + 1));

        System.out.println("\n=== 3. Widening vs narrowing casts ===");
        int wide = 200;
        double widened = wide;          // implicit widening
        byte narrowed = (byte) wide;    // explicit narrowing wraps modulo 256
        System.out.println("int 200 -> double : " + widened);
        System.out.println("(byte) 200        : " + narrowed);

        System.out.println("\n=== 4. IEEE-754 floating point ===");
        double sum = 0.1 + 0.2;
        System.out.println("0.1 + 0.2           = " + sum);
        System.out.println("(0.1 + 0.2) == 0.3  = " + (sum == 0.3));

        System.out.println("\n=== 5. == (reference) vs equals (value) ===");
        String s1 = new String("MPLab");
        String s2 = new String("MPLab");
        System.out.println("s1 == s2       : " + (s1 == s2));
        System.out.println("s1.equals(s2)  : " + s1.equals(s2));

        System.out.println("\n=== 6. Integer autoboxing cache (-128..127) ===");
        Integer a = 127, b = 127;
        Integer x = 1000, y = 1000;
        System.out.println("Integer 127 == 127   : " + (a == b));
        System.out.println("Integer 1000 == 1000 : " + (x == y));
        System.out.println("1000.equals(1000)    : " + x.equals(y));
    }
}

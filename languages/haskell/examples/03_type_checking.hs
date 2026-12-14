-- MPLab Haskell Example 3: Static Type Checking
-- Group 9 - Task D
--
-- This program demonstrates static type checking
-- and type inference in Haskell.
-- Type errors are detected before program execution.
-- No standard input is required.

-- Explicit type declaration
add :: Int -> Int -> Int
add a b = a + b

-- The compiler infers the type of this function.
double x = x * 2

main :: IO ()
main = do
    putStrLn "== Static Type Checking =="
    print (add 10 20)

    putStrLn "== Type Inference =="
    print (double 5 :: Int)
    print (double 2.5 :: Double)

    -- Uncomment the following line to demonstrate
    -- a compile-time type error:
    -- print (add 10 "hello")
    --
    -- GHC rejects this because add requires
    -- two Int arguments, not a String.

-- Expected Output:
-- == Static Type Checking ==
-- 30
-- == Type Inference ==
-- 10
-- 5.0

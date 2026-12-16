-- MPLab Haskell Example 4: Recursion
-- Group 9 - Task D
--
-- This program demonstrates recursion and pattern matching.
-- Recursive functions call themselves to solve smaller
-- instances of a problem until a base case is reached.
-- No standard input is required.

-- Recursive factorial function
factorial :: Integer -> Integer
factorial 0 = 1
factorial n = n * factorial (n - 1)

-- Recursive list summation
sumList :: [Int] -> Int
sumList [] = 0
sumList (x:xs) = x + sumList xs

main :: IO ()
main = do
    putStrLn "== Recursive Factorial =="
    print (factorial 0)
    print (factorial 5)

    putStrLn "== Recursive List Summation =="
    print (sumList [1, 2, 3, 4, 5])
    print (sumList [])

-- Expected Output:
-- == Recursive Factorial ==
-- 1
-- 120
-- == Recursive List Summation ==
-- 15
-- 0

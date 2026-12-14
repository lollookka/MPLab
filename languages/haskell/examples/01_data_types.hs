-- MPLab Haskell Example 1: Data Types
-- Group 9 - Task D
--
-- This program demonstrates Haskell's static typing
-- and basic data types: Int, Double, Char, String and Bool.
-- It also demonstrates integer and floating-point division.
-- No standard input is required.
main :: IO ()
main = do
    let age = 21 :: Int
        price = 19.99 :: Double
        grade = 'A' :: Char
        name = "Haskell" :: String
        active = True :: Bool

    putStrLn "== Basic Data Types =="
    print age
    print price
    print grade
    print name
    print active

    putStrLn "== Integer and Floating-Point Division =="
    print (7 `div` 2 :: Int)
    print (7 / 2 :: Double)

-- Expected Output:
-- == Basic Data Types ==
-- 21
-- 19.99
-- 'A'
-- "Haskell"
-- True
-- == Integer and Floating-Point Division ==
-- 3
-- 3.5

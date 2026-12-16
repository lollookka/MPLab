% 02 Recursion
% Every recursive predicate needs a base case and a step that moves toward it.

factorial(0, 1).
factorial(N, F) :-
    N > 0,
    N1 is N - 1,
    factorial(N1, F1),
    F is N * F1.

fib(0, 0).
fib(1, 1).
fib(N, F) :-
    N > 1,
    N1 is N - 1, N2 is N - 2,
    fib(N1, F1), fib(N2, F2),
    F is F1 + F2.

% Recursion over a relation: ancestor is parent, or parent of an ancestor.
parent(ali, omar).
parent(omar, layla).
parent(layla, noor).

ancestor(X, Y) :- parent(X, Y).
ancestor(X, Y) :- parent(X, Z), ancestor(Z, Y).

count_down(0) :- write(liftoff), nl.
count_down(N) :- N > 0, write(N), write(' '), N1 is N - 1, count_down(N1).

main :-
    factorial(5, F5), write('5! = '), write(F5), nl,
    factorial(10, F10), write('10! = '), write(F10), nl,
    fib(10, Fib10), write('fib(10) = '), write(Fib10), nl,
    findall(D, ancestor(ali, D), Descendants),
    write('descendants of ali: '), write(Descendants), nl,
    count_down(5).

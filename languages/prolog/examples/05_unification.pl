% 05 Unification
% = makes two terms equal by binding variables. It works both ways and on
% whole structures, which is how Prolog does pattern matching.

show(Label, Goal) :-
    write(Label), write(': '),
    ( call(Goal) -> write(yes) ; write(no) ), nl.

main :-
    X = hello, write('X = '), write(X), nl,
    point(A, 2) = point(1, B),
    write('point(A,2) = point(1,B) gives A = '), write(A),
    write(', B = '), write(B), nl,
    date(D, M, 2026) = date(16, december, Y),
    write('date unifies: '), write(D-M-Y), nl,
    [H|T] = [a, b, c],
    write('[H|T] = [a,b,c] gives H = '), write(H), write(', T = '), write(T), nl,
    show('foo(1) = foo(2)', foo(1) = foo(2)),
    show('f(X) = g(X)', f(_) = g(_)),
    show('a \\= b', a \= b),
    show('X == Y (two fresh variables)', _ == _),
    show('unify_with_occurs_check(Z, f(Z))', unify_with_occurs_check(Z, f(Z))),
    % Bindings flow through shared variables: binding C1 also binds C2.
    copy_term(pair(V, V), pair(C1, C2)),
    C1 = shared,
    write('after C1 = shared, C2 = '), write(C2), nl,
    ( var(V) -> write('the original V is still unbound') ; write('V changed') ), nl.

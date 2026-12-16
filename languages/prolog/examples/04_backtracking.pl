% 04 Backtracking
% When a goal fails, Prolog goes back to the last choice point and tries the
% next option. findall/3 collects every answer; the cut (!) removes choices.

color(red).
color(green).
color(blue).

% Colour three regions so neighbours differ: a-b, b-c, a-c all touch.
coloring(A, B, C) :-
    color(A), color(B), color(C),
    A \== B, B \== C, A \== C.

% Pairs of digits that add up to 5.
sum_to_five(X, Y) :- between(0, 5, X), Y is 5 - X.

max_of(X, Y, X) :- X >= Y, !.
max_of(_, Y, Y).

main :-
    coloring(A, B, C),
    write('first colouring: '), write([A, B, C]), nl,
    findall([P, Q, R], coloring(P, Q, R), All),
    length(All, Count),
    write('number of colourings: '), write(Count), nl,
    findall(X+Y, sum_to_five(X, Y), Pairs),
    write('pairs that sum to 5: '), write(Pairs), nl,
    write('trying colours: '),
    forall(color(K), (write(K), write(' '))), nl,
    max_of(7, 3, M1), max_of(2, 9, M2),
    write('max(7,3) = '), write(M1), write(', max(2,9) = '), write(M2), nl.

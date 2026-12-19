% 03 Lists
% A list is either [] or [Head|Tail]. Most list predicates recurse on Tail.

my_length([], 0).
my_length([_|T], N) :- my_length(T, N0), N is N0 + 1.

my_sum([], 0).
my_sum([H|T], S) :- my_sum(T, S0), S is S0 + H.

my_append([], L, L).
my_append([H|T], L, [H|R]) :- my_append(T, L, R).

my_reverse(L, R) :- rev_acc(L, [], R).
rev_acc([], Acc, Acc).
rev_acc([H|T], Acc, R) :- rev_acc(T, [H|Acc], R).

my_member(X, [X|_]).
my_member(X, [_|T]) :- my_member(X, T).

main :-
    L = [3, 1, 4, 1, 5],
    write('list: '), write(L), nl,
    my_length(L, N), write('length: '), write(N), nl,
    my_sum(L, S), write('sum: '), write(S), nl,
    my_append([a, b], [c, d], A), write('append: '), write(A), nl,
    my_reverse(L, R), write('reverse: '), write(R), nl,
    ( my_member(4, L) -> write('4 is a member') ; write('4 is not a member') ), nl,
    msort(L, Sorted), write('sorted: '), write(Sorted), nl,
    % append/3 run "backwards" splits a list every possible way
    findall(X-Y, my_append(X, Y, [1, 2]), Splits),
    write('splits of [1,2]: '), write(Splits), nl.

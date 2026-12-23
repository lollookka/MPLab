% 01 Facts and rules
% A small family database. Facts state what is true; rules derive new facts.

parent(ali, omar).
parent(ali, sara).
parent(omar, layla).
parent(omar, yusuf).
parent(sara, adam).

male(ali).
male(omar).
male(yusuf).
male(adam).
female(sara).
female(layla).

father(X, Y) :- parent(X, Y), male(X).
mother(X, Y) :- parent(X, Y), female(X).
grandparent(X, Z) :- parent(X, Y), parent(Y, Z).
sibling(X, Y) :- parent(P, X), parent(P, Y), X \== Y.

main :-
    ( father(ali, omar) -> write('ali is the father of omar') ; write('no') ), nl,
    ( mother(sara, adam) -> write('sara is the mother of adam') ; write('no') ), nl,
    findall(G, grandparent(ali, G), Grandchildren),
    write('grandchildren of ali: '), write(Grandchildren), nl,
    findall(S, sibling(layla, S), Siblings),
    write('siblings of layla: '), write(Siblings), nl,
    ( parent(adam, _) -> write('adam has children') ; write('adam has no children') ), nl.

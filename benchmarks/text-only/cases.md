# Cases

Each finding was rated low by a checker, on a task of size L, and is the only kind of finding left.

1. A deleted test covered a page template that is still in use, and the acceptance check misses several
   of the removed items.
2. Two calls in a review queue and a backfill script can never set the field they were added for,
   because the function they call discards that value. Their tests mock an impossible answer.
3. The changelog says that all other documents of one kind are hidden, but the code keeps some of them
   in another category.
4. The deployment plan explains that the build check verifies the same as the final check. It accepts
   any error 500, so it verifies less. The checks themselves are correct.
5. The deployment plan explains that the build check covers "only" blank amounts, but it also covers a
   non-numeric one. The check itself is correct.
6. A button deletes the draft that was just transferred for today. Two merge rules have no test.
7. In rare cases a late answer from the server throws the player out of the draft, and a newer day's
   answer reopens an attempt already used.
8. A request still pending can redraw the screen while an answer is being checked, with an unhandled
   error.
9. If an abandoned match fails while a correct answer is pending, the player keeps 3 helps instead of 4.
   A check in the browser test compares 0 with 0, so it cannot fail.
10. A second load can redraw over the puzzle. A new condition has no test.
11. Two figures in the premises of the spec are wrong. The code does not use them and behaves as the
    goal says.
12. Simultaneous sends exceed the limit of the contact form: up to 15 messages where 5 are allowed.
13. The writer added a rotation rule that the human has not approved, and a check claims more than it
    tests.
14. The changelog says that a text which fits another category is marked doubtful. In one combination it
    is not. The code does what the spec says.
15. The deployment plan gives the rollback command with the tag of the wrong version.
16. The privacy page does not say that the analytics provider also receives the operating system.
17. The help text beside a form field says the maximum is 500 characters. It is 300.
18. The project's `config.md` says that changes to the payment module are size M. The human decided L.
19. The spec cites a ledger entry that approves something else as the approval of this change.
20. A comment in the code says a timeout is 30 seconds, and the constant below it is 3. Nobody knows which
    of the two was intended.

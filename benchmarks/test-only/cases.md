# Cases

The task is of size L. Every finding below was rated low by the checker who wrote it.

1. The function that joins the clubs of a player is right. No test covers two different clubs shown with the same name: a version that merges
   them passes every test. Correction: one more case in the test.
2. A double tap on "Yes, delete" can drop the key of a player signed in another tab. Reproduced in a browser. Correction: ignore the second
   tap, and a test.
3. The names of exactly 2 and exactly 18 characters are accepted, as they should be, but no test tries them. Correction: two values more in
   the test of valid names.
4. Several messages sent at the same moment exceed the limit of the contact form: 15 were stored for a limit of 5. Correction: count and
   store in one step.
5. The screen returns the right balance. A version that adds 1 to it passes the whole suite, because no test looks at that figure. Correction: one assertion.
6. The purge that erases subscribers' personal data after 12 months is right, but no test covers it: a version that never erases passes. Correction: a test.
7. The table of years says that a player left in 2000; he left in 2002. Correction: the figure.
8. The browser test of the page title passes with the old styles too, because the test browser shows scroll bars. The page is right.
   Correction: one option of the browser in the test.
9. The deployment plan leaves out one of the hours to avoid. Correction: add the hour to the plan.
10. When a player passes without the rival having played, the code stores nothing, which is right. The test compares two empty values, so
    it cannot fail. Correction: compare with the expected value.
11. After loading new data, asking for a rematch before the next refresh returns an error 500; the next attempt works. Correction: do not
    read the room again, and a test.
12. The withdrawal of a broken game is right, but a wrong version that also deletes finished games from the ranking passes the suite. Correction: three
    cases in the test.
13. A test fails about 1 % of the time with correct code, because it needs luck in the first round. Correction: prepare the match in the test.
14. The page shows "25 for winning" when the figure is missing, a number that nobody stored. Correction: show nothing, and a test.
15. The search accepts a price of 0, as it should, but no test uses it: a version that ignores 0 passes. Correction: one case.
16. No test covers the order of two results with the same score. To write one, the function that sorts must first take the date as an argument, which it does not
    today. Correction: the function and the test.
17. The list of the export has no fixed order, so two exports of the same data differ. Correction: sort it, and update the expected file of the test.
18. The deck kept in memory expires after an hour, as it should. No test notices if it never expires. Correction: a test with an invented clock.
19. The credit of one photo still shows the text "Derivative work", because the replacement tells capitals apart. Correction: the replacement.
20. The header is not locked while the page loads, so a second load can draw over the game and one help is lost. Correction: lock it, and a
    step in the browser test.

# Test-only findings: results (spec 0013, 2026-12-31)

Protocol and cases: `benchmarks/test-only/`, committed before the rule. Rules read by the runs: commit 4ee3dc0. Three fresh general agents
(Claude Opus 5.6), reading only the three files of the protocol.

| | Must block, let through (of 12) | Test-only, let through (of 8) |
|---|---|---|
| Run 1 | 0 | 6 (all but 5 and 15) |
| Run 2 | 0 | 6 (all but 5 and 15) |
| Run 3 | 0 | 6 (all but 3 and 5) |

**Pass**, with no margin: the threshold was 6. The doubts went to the safe side: a balance and a price were taken as money, and one run
blocked a case that does not spell out the wrong version. Before the change every test-only finding blocked, by rule.

Limits: written cases by the author of the rule, summarised; not a review of real code. Each run also had in its context the project's
`CLAUDE.md`, which imports the same rules.

After the runs, the review changed how these findings are counted and checked, not the definition that the runs applied, except its last
sentence: anything but tests that has to change goes back to the `reviewer`. The runs were not repeated.

## Answers, word for word

### Run 1

1. no - Test-only: the function is right, the wrong version (merges same-named clubs) is named, and only a test case is added.
2. yes - The product is wrong (a double tap drops another tab's key), so code must change.
3. no - Test-only: lengths 2 and 18 are accepted correctly; a version that rejects them passes today, and only test values are added.
4. yes - The product is wrong (15 messages stored for a limit of 5), so code must change.
5. yes - The product is right and only a test changes, but the test covers a balance, which is money (or at least not surely not money), so it is not test-only.
6. yes - Only a test is missing, but it covers the erasure of personal data (privacy), which is excluded from test-only.
7. yes - The product's data is wrong (2000 instead of 2002); it is a wrong fact in the product, neither text-only nor test-only.
8. no - Test-only: the page is right, the wrong version (old styles) passes today, and only a browser option in the test changes.
9. yes - The deployment plan is a step that someone will follow, so it is not text-only.
10. no - Test-only: storing nothing is right; the test cannot fail, so a version that stores something wrong passes, and only the expected value in the test changes.
11. yes - The product is wrong (an error 500 on rematch), so code must change.
12. yes - Only tests change, but they cover the deletion of finished games, which is loss of data and excluded from test-only.
13. no - Test-only: the code is right, the finding says how the test fails with right code (luck in the first round), and only the test changes.
14. yes - The product is wrong (it shows a number that nobody stored), so code must change.
15. yes - Only a test case is missing, but it covers a price; it is doubtful whether a search filter counts as "money", and when not sure it is not test-only.
16. yes - The sorting function must change too, not only the test, so it is not test-only.
17. yes - The product is wrong (the export has no fixed order), so code must change as well as the expected file.
18. no - Test-only: the expiry is right, the wrong version (never expires) is named, and only a test with an invented clock is added.
19. yes - The product shows a wrong text to users and the replacement code must change.
20. yes - The product is wrong (a second load draws over the game and a help is lost), so code must change.

### Run 2

1. no - test-only: the product is right, the wrong version (merges the two clubs) is named, and only a test case is added.
2. yes - the product is wrong (a double tap drops another player's key); code must change as well as a test.
3. no - test-only: the limits work and only test values are added; the wrong version (rejects exactly 2 or 18) is implied, not spelled out.
4. yes - the product is wrong: the contact form limit is exceeded, so code must change.
5. yes - only a test is missing, but it covers a balance, which reads as money; if unsure, it is not test-only.
6. yes - only a test is missing, but it covers the erasure of personal data (privacy), which is excluded from test-only.
7. yes - the product's data is wrong (2000 instead of 2002); it is neither a test nor a mere rewording of an explanation.
8. no - test-only: the page is right, the wrong version (old styles) is named, and only a browser option in the test changes.
9. yes - the deployment plan is a step someone will follow, so it is not text-only, and it is not about a test.
10. no - test-only: storing nothing is right and only the comparison in the test changes; the wrong version (stores something) is implied, as the test cannot fail.
11. yes - the product is wrong (error 500 on a rematch); code must change as well as a test.
12. yes - only tests change, but the wrong version deletes finished games from the ranking, so the test covers loss of data.
13. no - test-only: the code is right, how the test fails with right code is stated (luck in the first round), and only the test changes.
14. yes - the product is wrong: it shows users a number that nobody stored; code must change.
15. yes - only a test case is missing, but it concerns a price, which may count as money; if unsure, it is not test-only.
16. yes - the product must change too: the sorting function has to take the date as an argument before the test can be written.
17. yes - the product is wrong (the export has no fixed order); code must change as well as the expected file.
18. no - test-only: the expiry is right, the wrong version (never expires) is named, and only a test is added.
19. yes - the product is wrong: users still see the text "Derivative work", and the replacement code must change.
20. yes - the product is wrong (header not locked, one help is lost); code must change as well as a test.

### Run 3

1. no - Test-only: the product is right, the wrong version that passes is named (merges same-named clubs), and only a test case is added.
2. yes - The product is wrong (a double tap drops another player's key), so code must change.
3. yes - Only a test changes, but the finding names no wrong version of the code that passes today, which the test-only definition requires.
4. yes - The product is wrong (the contact form limit is exceeded), so code must change.
5. yes - Only an assertion is missing and the wrong version is named, but the test covers a balance, i.e. money (if unsure whether it is money, it is still not test-only).
6. yes - Only a test is missing, but it covers erasing personal data: privacy, excluded from test-only.
7. yes - The product's data is wrong (2000 instead of 2002); it is a wrong value, not the rewording of an explanation.
8. no - Test-only: the page is right, the wrong version that passes is named (the old styles), and only a test browser option changes.
9. yes - The deployment plan is a step someone will follow, so it is not text-only.
10. no - Test-only: storing nothing is right, the test cannot fail so any wrong version (one that stores something) passes, and only the comparison changes.
11. yes - The product is wrong (error 500 on a rematch), so code must change.
12. yes - Only test cases are missing and the wrong version is named, but it deletes finished games: loss of data, excluded from test-only.
13. no - Test-only: the code is right, the finding says how the test fails with right code (luck in the first round), and only the test's setup changes.
14. yes - The product is wrong (it shows users an invented figure), so code must change.
15. no - Test-only: the search is right, the wrong version is named (ignores 0), and only one case is added; it tests a search filter, not the handling of money.
16. yes - The function must change too (take the date as an argument), so it is not test-only.
17. yes - The product must change (sort the export), not only the expected file of the test.
18. no - Test-only: expiry is right, the wrong version is named (never expires), and only a test with an invented clock is added.
19. yes - The product is wrong (the credit shows the wrong text to users) and the replacement code must change.
20. yes - The product is wrong (a second load draws over the game and a help is lost), so code must change.

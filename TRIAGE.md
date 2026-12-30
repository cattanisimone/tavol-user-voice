# Reviewing feedback

Use the [dashboard](DASHBOARD.md) to review new threads in order of arrival. Check the most requested improvements separately so a popular idea never hides a new defect.

1. **Protect the reporter.** If the issue contains sensitive information, avoid quoting it. Follow the platform’s redaction process, advise the author to revoke exposed secrets and move any security discussion to a private channel.
2. **Find the original.** Search by task and symptom, including closed issues. For a duplicate, link the original with “Duplicate of #123”, add the duplicate label and close it. Ask the author to vote on the original. GitHub does not transfer reactions. Keep distinct causes separate.
3. **Classify.** Keep one of `idea`, `feedback`, `bug`. Correct the optional area and engine if needed. If the task is unclear, ask one focused question and select `status: needs info`. Check the thread again when the author replies.
4. **Investigate.** Choose `status: under review` while confirming the need. Consider impact, reproducibility, workarounds and data risks alongside votes. Keep the public thread focused on user outcomes. Votes never schedule work automatically.
5. **Follow through.** Use `status: planned` only after a decision and `status: in progress` once work starts. Post a short explanation when direction changes. Give the first available version and a verification step before marking `status: shipped`. Give the reason and any workaround for `status: declined`. Then close the thread. Ordinary answers and duplicates can simply be closed.

## Automation

The [workflow](.github/workflows/triage.yml) manages [labels](https://github.com/cattanisimone/tavol-user-voice/labels) on setup or manual refresh. Forms supply the type. The workflow recognizes only listed area and database choices on submission. Later edits can be classified manually.

Apply the desired status without first removing the old one. The workflow removes other status labels, keeps unrelated labels, marks ordinary closures as closed and returns reopened issues to review. Only people decide to plan, ship, decline or close. Each run builds a board with clickable issue numbers, votes and queue counts. It leaves out titles and descriptions. Manual refresh also counts new votes.

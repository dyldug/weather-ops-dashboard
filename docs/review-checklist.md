# Release review checklist

- [ ] Review and merge security/reliability follow-ups into the baseline branch before its main merge.
- [ ] Publishing restricted to main; no scanner automation added in this checkpoint.
- [ ] Current images built, tested and identified by digest/tag; residual vulnerabilities documented.
- [ ] No real credentials in tracked files, history, logs or screenshots.
- [ ] Fresh database migration and all integration tests pass.
- [ ] Browser search, favorite CRUD, failure message/retry and preserved last result verified.
- [ ] Database Pod replacement preserves favorites; backup restore remains explicitly unverified.
- [ ] Readiness and Prometheus target verified; dashboard provisioned from Git.
- [ ] Select/mix UI drafts before promoting them as the final portfolio appearance.
- [ ] Replace README with the approved documentation draft and add final screenshots.
- [ ] CI passes for each PR; no PR merged without Dylan's review.

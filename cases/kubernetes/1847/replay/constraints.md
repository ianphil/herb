# Constraints

Known at replay start (2020-06-06) unless marked as an event.

1. **Default unchanged.** Existing StatefulSets behave exactly as before unless a user opts in. (T08, T07)
2. **Explicit opt-in per workload.** Turning on a feature gate alone must not delete data. (T08)
3. **API conventions.** New behavior is an alpha API field following the Kubernetes unstable-feature process and API conventions, not annotations. (T04)
4. **Enhancement process.** Changes need a KEP with a test plan, graduation criteria and production readiness review, and must meet release freeze deadlines. (T12)
5. **Data safety on non-removal restarts.** Crashes, manual pod deletion, rolling updates and node drains must not delete claims. (T11)
6. **Compatibility.** Upgrade, downgrade and feature-gate disable/enable must not cause unexpected data loss.

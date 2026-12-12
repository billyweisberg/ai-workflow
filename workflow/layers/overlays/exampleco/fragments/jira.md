### ExampleCo Jira

- **Site:** https://exampleco.atlassian.net; link an issue as `https://exampleco.atlassian.net/browse/<KEY>`. Read
  and update it with the session's Jira connector; its write tools still need {{OWNER}}'s yes (step 3 of the routine on the [status page](README.md)).
- **The EX project** has only Backlog, In Progress and **Done**: no "Won't Do". Close dropped work as Done with
  "closed as superseded (won't do)" and why.
- **Where the Friday status note goes** (this note only; every other note goes wherever it belongs): {{OWNER}} posts
  it as a reply in the weekly status thread in #exampleco-platform, and their manager reads it, matching bullets to Jira by
  key alone. Put both in the status page's Settings table unless {{OWNER}} says otherwise.
- **The note is posted in Slack**, so write it in Slack's format: `*bold*` title and section names, `•` bullets, as in
  the example on the [status page](README.md). A reader may match bullets to Jira by key alone, which is why every bullet needs its key.

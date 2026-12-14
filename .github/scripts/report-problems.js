// Called from the workflow by actions/github-script.
// Opens one issue per broken source (label "scraper-broken") and closes it when the source recovers.
const fs = require("fs");

module.exports = async ({ github, context }) => {
  const { owner, repo } = context.repo;
  const label = "scraper-broken";
  const problems = JSON.parse(fs.readFileSync("state/problems.json", "utf8"));
  const broken = new Map(problems.map((p) => [p.source_id, p]));

  try {
    await github.rest.issues.createLabel({ owner, repo, name: label, color: "d93f0b", description: "A Whyshut scraper needs fixing" });
  } catch (e) { /* already exists */ }

  const open = await github.paginate(github.rest.issues.listForRepo, { owner, repo, labels: label, state: "open" });
  const titleFor = (id) => `Scraper broken: ${id}`;
  const runUrl = `${process.env.GITHUB_SERVER_URL}/${owner}/${repo}/actions/runs/${process.env.GITHUB_RUN_ID}`;

  // Close issues for sources that work again.
  for (const issue of open) {
    const id = issue.title.replace("Scraper broken: ", "");
    if (!broken.has(id)) {
      await github.rest.issues.createComment({ owner, repo, issue_number: issue.number, body: `Fixed: the source worked again in [this run](${runUrl}).` });
      await github.rest.issues.update({ owner, repo, issue_number: issue.number, state: "closed", state_reason: "completed" });
    }
  }

  // Open an issue for each newly broken source (one per source, never duplicated).
  const have = new Set(open.map((i) => i.title));
  for (const p of problems) {
    if (have.has(titleFor(p.source_id))) continue;
    const issue = {
      owner, repo, labels: [label], title: titleFor(p.source_id),
      body: [
        `**${p.org}** (\`${p.source_id}\`) ${p.kind === "failing" ? "keeps failing" : "stopped finding openings"}.`,
        "",
        `- Problem: ${p.detail}`,
        `- Page: ${p.url}`,
        `- Last good run: ${p.last_ok || "never"}`,
        `- Run: ${runUrl}`,
        "",
        "To check locally: `python -m whyshut --only " + p.source_id + " --dry-run`",
        "",
        "Listings from this source are kept as they are (not closed) until it works again.",
        "This issue closes by itself once the source works.",
        p.owner ? `\nLooked after by @${p.owner}.` : "",
      ].join("\n"),
    };
    try {
      await github.rest.issues.create({ ...issue, assignees: p.owner ? [p.owner] : [] });
    } catch (e) {
      // the owner may not be a collaborator yet: open it unassigned
      await github.rest.issues.create(issue);
    }
  }
};

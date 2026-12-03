---
name: sync-all
description: Sync Substack + Solfird blog links + YouTube + podcast players + GitHub repo stats + HF dataset count, build, commit, push, and deploy in one go
---

Run a full content sync: fetch new Substack posts, YouTube videos, GitHub repo stats, and Hugging Face dataset count, build the site, commit, push, and monitor deployment.

## Steps

### Phase 1: Substack Sync

1. Dry-run first:
   ```bash
   python3 scripts/sync_substack.py --dry-run
   ```

2. If new posts are detected, run the actual sync:
   ```bash
   python3 scripts/sync_substack.py
   ```

3. Report what was synced (post titles, dates).

### Phase 1b: Solfird AI Blog (links only)

The Solfird AI lab blog (https://solfird.ai/blog/) is listed here as links to solfird.ai. Nothing is
copied: no HTML, no images. `scripts/sync_solfird.py` reads `https://solfird.ai/feed.xml`, keeps the
posts under `/blog/` (reports under `/reports/` are not listed), rewrites
`next-site/src/data/blog-listings/solfird.ts`, and keeps three counts in step (the Solfird line and
`TOTAL_ARTICLES` in `publications.ts`, and the "Technical Posts" metric in `constants.ts`). Stdlib only:

```bash
python3 scripts/sync_solfird.py --dry-run
python3 scripts/sync_solfird.py
```

Report the posts listed. A feed that cannot be read changes nothing: carry on.

### Phase 2: YouTube Sync

4. Dry-run first:
   ```bash
   python3 scripts/sync_youtube.py --dry-run
   ```

5. If new videos are detected, run the actual sync:
   ```bash
   python3 scripts/sync_youtube.py
   ```

6. Report what was synced (video titles, dates).

### Phase 2b: Podcast

The AI Realist podcast (AI-narrated audio of each Substack piece) is produced by a separate,
unattended pipeline in `../research/podcast/`. This sync shares no code with it: it only reads the
public feed, `https://podcast.julien.org/feed.xml`. Run this phase after Phase 1, so an article
synced a moment ago gets its player if its episode is already out.

6a. Add or refresh the "Listen" player on the Industry Perspectives articles that have an episode
    (stdlib only, any `python3`):
    ```bash
    python3 scripts/sync_podcast.py --dry-run
    python3 scripts/sync_podcast.py
    ```
    Report the pages it changed. A changed audio address (a re-rendered episode) updates the page
    in place. If the feed cannot be read, the script says so and changes nothing: carry on.

6b. Report where the podcast stands (read-only, answers at once even while the hourly job runs):
    ```bash
    python3 ../research/podcast/podcast.py status
    ```
    Relay its first line, and name every episode marked `NEEDS APPROVAL` or `STOPPED`: those wait
    for Julien. Never run `approve`, `release`, `hold` or `drop` from this skill; only he decides.
    If the command fails, report it and carry on; it does not block the site deploy.

6c. Podcast episodes also appear in the channel's video list. `sync_youtube.py` skips them
    (`is_podcast_episode`): each is the audio of an article that already has its page here. If
    Phase 2 printed "Skipping podcast episode", that is expected.

### Phase 3: GitHub Repo Stats Sync

7. Fetch current stars, forks, and descriptions for all repos in `PINNED_REPOSITORIES`:
   ```bash
   gh api repos/juliensimon/REPO --jq '{stars: .stargazers_count, forks: .forks_count, description: .description}'
   ```

8. If any stats changed, update `next-site/src/data/code.ts` with the new values.

9. Report what changed (or "all stats up to date").

### Phase 4: Hugging Face Dataset Count Sync

10. Fetch the current public dataset count for `juliensimon` from the Hugging Face API:
    ```bash
    python3 -c "import urllib.request, json; r = urllib.request.urlopen('https://huggingface.co/api/datasets?author=juliensimon&limit=1000'); print(len(json.loads(r.read())))"
    ```

11. If the count differs from `TOTAL_DATASETS` in `next-site/src/data/datasets.ts`, update that constant with the new value.

12. Report what changed (or "dataset count up to date").

### Phase 4b: Code Catalogue Refresh

12b. Rebuild the second brain's repo catalogue, which also re-matches repos against the transcripts
     and posts just synced:
     ```bash
     python3 ../code/scripts/sync_repos.py
     ```
     It writes `../code/REPOS.md` and `../code/repos/` **outside this repository**: never stage
     them. Report the one-line summary it prints. If it fails (e.g. `gh` not authenticated), report
     it and carry on; it does not block the site deploy.

### Phase 5: Refresh llms.txt, Build & Verify

13. Refresh the AI-facing llms files so counts match the data files (the Substack
    and YouTube sync scripts already run this automatically, but this also picks
    up repo-stat and dataset-count changes from Phases 3-4):
    ```bash
    python3 scripts/refresh_llms_txt.py
    ```

14. Build the site to catch any errors:
    ```bash
    cd next-site && npm run build
    ```

15. If the build fails, fix the issue before proceeding.

### Phase 6: Ship

16. If anything was synced in Phase 1, 2, 2b, 3, or 4:
    - Stage all sync-related files (new HTML pages, updated data files, updated index pages)
    - That includes article pages changed by `scripts/sync_podcast.py` in Phase 2b
    - Commit with a message like: `Sync N Substack posts, M Solfird blog links, K YouTube videos, repo stats, and dataset count`
   - Push to origin master
   - Monitor the deployment:
     ```bash
     gh run list --repo juliensimon/juliensimon.github.io --limit 1 --json databaseId --jq '.[0].databaseId'
     ```
     ```bash
     gh run watch <run-id> --repo juliensimon/juliensimon.github.io --exit-status
     ```

17. If nothing new was found in any source, report: "Everything is up to date. No new content to sync."

## Important

- Always dry-run before syncing
- If only one source has new content, still build and ship
- If the deployment fails, investigate with `gh run view <run-id> --log-failed`
- Never skip the build step — broken HTML in sync output can break the deploy

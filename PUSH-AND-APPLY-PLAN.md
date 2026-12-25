# Push & Apply Plan — faceless-reel-kit

Goal: honestly earn a shot at OpenAI's **Codex for Open Source** program
(6 months free ChatGPT Pro for selected maintainers). No fake stars, no
fake usage. The repo has to become genuinely useful first.

## 1. Create the repo and push (you log in yourself)

Never share your GitHub password or token in chat. Two safe routes:

**Route A — GitHub web upload (phone-friendly)**
1. github.com → New repository → name `faceless-reel-kit`, Public,
   no README/license (we already have them) → Create.
2. "uploading an existing file" → drag the whole folder contents in
   (skip `demo-reel.mp4`, `examples/assets/`, `.pytest_cache/`).
3. Commit message: `faceless-reel-kit v0.1.0 — assemble, sync-check, qc`.
4. Repo Settings → add topics: `ffmpeg`, `reels`, `faceless`,
   `video-automation`, `whisper`, `python`.
5. About box: "Assemble & QC faceless short videos: narration + images +
   big keyword typography, with narration-visual sync checks."

**Route B — git on your laptop**
```bash
cd faceless-reel-kit
git init && git add . && git commit -m "faceless-reel-kit v0.1.0"
git branch -M main
git remote add origin https://github.com/SHASHANK1019/faceless-reel-kit.git
git push -u origin main   # your own login / token, entered by you
```
Then create a Release `v0.1.0` from the tag with the CHANGELOG notes.

## 2. Profile improvements (same day, 15 minutes)

- Bio: "Digital marketer building faceless-video tools · Python + FFmpeg"
- Pin `faceless-reel-kit` first on your profile.
- Archive or unpin old practice repos so the profile reads as a maintainer,
  not a student dump. Keep the best 3-4.
- Add a profile README later once the tool has users.

## 3. Get genuine first users (weeks 1-6)

- Use it yourself for every TWO MOONS episode; fix every rough edge you hit
  and commit the fixes. Real maintenance history is the strongest signal.
- Post the build story where creators already are: r/NewTubers,
  r/InstagramMarketing, faceless-channel Discord/Telegram groups.
  Follow each community's self-promo rules; lead with the problem
  ("my narration kept running ahead of the visual, so I built a checker"),
  not with "star my repo".
- One short demo reel: config → command → finished reel. Pin it on your
  Instagram and link the repo in bio.
- Product Hunt launch once v0.2 ships (transitions + thumbnail export).
- Answer every issue within 2-3 days. Thank contributors by name in the
  CHANGELOG. Never buy stars or ask friends to star without using it —
  OpenAI reviewers can see through it and it kills trust.

## 4. Maintenance cadence

- Weekly: one small commit minimum (fix, doc, or roadmap feature).
- Monthly: a tagged release with CHANGELOG entry.
- Roadmap order: word-level keyword timing → transitions → thumbnail
  export → batch mode. Each release = a post in one community.

## 5. When to apply to Codex for Open Source

Apply only when you can truthfully say most of these:
- Repo public for 6+ weeks with regular commits and 2+ releases
- Real users: stars/downloads/issues from people you don't know
- You are the primary maintainer and can describe the maintenance work

Form: openai.com/form/codex-for-oss — first/last name, ChatGPT account
email, GitHub profile URL, repository URL, role = primary maintainer,
plus the qualification text below (max 500 characters).

### Qualification draft template (fill real numbers, delete brackets)

> I maintain faceless-reel-kit, an open-source CLI that helps faceless
> short-video creators assemble reels and verify narration-visual sync
> before posting. [N] stars, [N] downloads, used by creators in [places/
> communities]. I ship monthly releases, review issues/PRs weekly, and
> use it daily for my own channel. Codex would speed up PR review,
> release automation and the sync-check engine.

If rejected: keep maintaining, reapply after the next release with bigger
real numbers. Rolling review, no deadline — patience beats rushing.

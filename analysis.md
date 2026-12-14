# @WhyInsideFilms: content gap check (data pulled 14 Dec 2026)

Source: yt-dlp metadata only (no video downloads). Raw rows: `reference/gap_2026-12-14_shorts.csv`.
Views are a snapshot; "age" is days since upload on 14 Dec.

## Do this first (not part of the gap question)

**1. Seven published videos are missing their CC BY credits.** CC BY requires the credit, and these descriptions have
none. The lines to paste are already in each `videos/<topic>/upload.txt`.

| Video | Credit lines missing | Copy from |
|---|---|---|
| [Fever](https://youtube.com/shorts/EwgJCguYsEg) | 3 | `videos/fever/upload.txt` |
| [Sneeze](https://youtube.com/shorts/RGauEmW6M8E) | 3 | `videos/sneeze/upload.txt` |
| [Ear water](https://youtube.com/shorts/Pemw2UKvFHo) | 3 | `videos/ear_water/upload.txt` |
| [Yawn](https://youtube.com/shorts/-0MKw2A9UAs) | 6 | `videos/yawn/upload.txt` |
| [Saw](https://youtube.com/shorts/SOEQG7pwLBc) | 1 | `videos/saw_stop/upload.txt` |
| [Tornado](https://youtube.com/shorts/Yh8UVOy2ARM) | 7 | `videos/tornado/upload.txt` |
| [Bees](https://youtube.com/shorts/GBytKxpp2PA) | 6 | `videos/bee_attack/upload.txt` |

**2. "I Tested the Saw..." claims a test that never happened.** It is an animation. The title in `upload.txt` was
"The Saw That Refuses To Cut Fingers 🪚".

**3. Typo:** "What **Happened** When You Sneeze" should be "What Happens".

I changed nothing on YouTube.

## Your channel

69 Shorts: **12 explainers** (9 to 13 Dec) and **57 GTA videos** (21 Oct to 9 Dec). 2.4K subscribers.

| | n | Median views | Middle half | Best | Median length |
|---|---|---|---|---|---|
| Explainers | 12 | 1,071 | 12 – 1,148 | 1,326 | 45 s |
| GTA | 57 | 1,226 | 417 – 1,405 | 11,717 | 22 s |

Explainers by age:

| Age | n | Views of each |
|---|---|---|
| 0–2 days | 3 | saw 1,074 · bees 1,089 · tornado 1,267 |
| 2–4 days | 5 | yawn 5 · sneeze 5 · ear 15 · bruise 1,059 · fever 1,133 |
| 4–7 days | 4 | goosebumps 5 · wrinkles 1,068 · knuckles 1,195 · paper cuts 1,326 |

- **The four low videos are not new-upload noise.** Videos of the same age have 1,000+.
- The split is all or nothing: 8 videos at 1,059–1,326 and 4 at 5–15, nothing between. That looks like the four were
  never pushed into the Shorts feed, rather than viewers rejecting them. **This is an inference**; only Studio can show it.
- I found no common cause in the public data (upload hour, length and file type don't separate them).
- GTA also has 5 videos under 100 views out of 57, so this happens on the channel outside the explainers too.
- GTA videos older than 2 weeks still sit around 1.2–1.3K. A normal Short here has tended to stop there, with a few
  reaching 4–12K.

## The old claims

| Claim | Verdict |
|---|---|
| Covered: 12 topics | **Correct list, incomplete picture.** It leaves out 57 GTA Shorts, 83% of the channel's Shorts. |
| Better ones ~750–1.3K | **Roughly right.** For explainers it is 1,059–1,326. None has broken out. |
| Yawn, sneeze, goosebumps, ear: 4–15, dates unknown | **Views right (5–15). Dates known now:** goosebumps 9 Dec, the other three 11 Dec. Not too new to judge. |
| Gap: fixes / removals | **Holds.** None of the 12 shows how to fix or remove something. |
| Gap: everyday object design | **Partly wrong.** The saw is one. Still thin, and only average for the benchmark. |
| Gap: survival | **Partly wrong.** Bees and tornado are both survival topics. |
| Gap: "could it really work?" | **Holds.** None. |
| Gap: history oddities | **Holds**, but the evidence is thin (6 benchmark videos in the sample). |
| Gap: animal weirdness | **Mostly holds.** Only bees features an animal, and it is about surviving them. |

**What it missed**
- Distribution is the biggest problem right now: a third of the explainers got 5–15 views. New topics won't fix that
  if the cause is on the channel or upload side.
- 9 of the 12 explainers are body topics.
- A GTA audience and an explainer audience now share one channel. Whether that hurts is **untested**.
- "Odd fact" (strange stories and facts) is the benchmark's biggest category, 41% of its uploads. Not listed at all.
- Credits, the "I Tested" title and the typo (above).

## Benchmark: @zackdfilms (30M subscribers)

4,323 Shorts listed. I fetched 612: the newest 200 plus every 10th older one. Fetching all of them would have risked
a YouTube bot block. One more failed (age check).

| Age | n | Median views |
|---|---|---|
| 0–2 d | 10 | 2.4M |
| 2–4 d | 10 | 3.5M |
| 4–7 d | 14 | 4.0M |
| 7–14 d | 34 | 5.7M |
| 14–30 d | 78 | 6.6M |
| 30–60 d | 64 | 10.0M |

About 4.9 Shorts a day over the last 30 days, median length 35 s.

By category, uploads 14–365 days old (categories are a keyword guess from `docs/ZACK_TOPICS.md`, so treat as rough):

| Category | n | Median | 14–60 days only |
|---|---|---|---|
| History | 6 | 14.6M | 7.1M (n=2) |
| What-if | 14 | 13.0M | 9.9M |
| Animal | 40 | 10.2M | 9.5M |
| Hack / fix | 26 | 9.6M | 7.9M |
| Survival | 16 | 9.4M | 8.0M |
| How it works (objects) | 32 | 8.8M | 6.9M |
| Odd fact | 117 | 8.4M | 8.0M |
| True story | 13 | 7.5M | 7.9M |
| Body | 20 | 7.3M | 13.9M (n=7) |

The categories are close together. No category is a sure winner, and the small groups swing a lot.

Length, uploads 14–180 days old: 25–35 s median 8.2M (n=96), 35–45 s 9.8M (n=53), 45–61 s 8.3M (n=27). This does not
show that shorter does better.

## Smaller channels

| Channel | Subs | Shorts | Median views | Best | Median length | What it shows |
|---|---|---|---|---|---|---|
| [cove3D](https://youtube.com/@cove3D) | 13.1K | 10 (since 28 Nov) | 157K | 3.4M | 99 s | 3D cartoon; pet-owner problems and fixes |
| [Inside the Human Body](https://youtube.com/@InsideTheHumanBodyMed) | 1.5K | 75 | 1.8K | 888K | 30 s | 3D medical; its twins/triplets videos are the outliers |
| [The Science Bite](https://youtube.com/@TheScienceBite) | 100 | 34 (none since Dec 2025) | 1.0K | 2.4K | 34 s | 3D "what happens when you eat X"; a generic body series that stayed flat |

- cove3D is the useful one: a tiny channel reaching millions with **concrete problems and their fixes**, at 1–3 minutes.
  Ten videos is a small base.
- [Zelva](https://youtube.com/channel/UC7_wyKQW0LyoJKWlbdDTL-g) (42.7K, median 169K) also does well, but it is
  illustrated true stories, not your format.
- I judged formats from titles and thumbnails. I did not watch the videos.

## Studio export (no `studio-export.csv` found)

So swipe-away and retention are **unknown**. To add them:

1. YouTube Studio → **Analytics** → **Advanced mode**.
2. Set the date range to **Lifetime** and filter **Content type: Shorts**.
3. With the **+** on the table, add: Views, **Stayed to watch (%)** (the old "Viewed vs swiped away"), Average view
   duration, Average percentage viewed, Subscribers, Likes, Impressions if offered.
4. Download icon → CSV. Unzip and save "Table data.csv" as `D:\AI\Blender-Shorts\studio-export.csv`.
5. For yawn, sneeze, ear and goosebumps, also send a screenshot of **Reach → How viewers found this Short**, and of
   the **Restrictions** column on the Content page.

If "Stayed to watch" is not offered in the table, it is on each video's own analytics page.

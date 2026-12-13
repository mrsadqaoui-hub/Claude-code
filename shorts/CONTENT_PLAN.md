# Channel content plan: all sports and adventure

## Formats
1. **Adventure reels** (`reel_maker.py`): free Pexels stock clips edited with a hook, captions with facts or a story, a question at the end, and a generated soundtrack. Credit the filmmakers in the description.
2. **Football stories** (`football_story.py`): narrated animated retellings of great or heartbreaking matches. Real facts, generic animated players, no real footage.

## Adventure reel topics
| Status | Topic | Output |
|---|---|---|
| Posted | Skateboarding (Day 1 → Day 365) | 20-skate-journey |
| Posted | Camping (escape the city) | 21-camping-escape |
| Posted | Skydiving (would you jump?) | 22-would-you-skydive |
| Posted 6 Dec | Big-wave surfing | 23-would-you-surf-this |
| Posted 6 Dec | Snowboarding (learning be like) | 24-learning-to-snowboard |
| Posted 6 Dec | Mountain biking POV | 25-pov-mountain-biking |
| Scheduled 7 Dec | Coral reef diving | 26-coral-reef-dive |
| Scheduled 7 Dec | Rock climbing | 27-how-high-would-you-climb |
| Scheduled 7 Dec | 3am sunrise hike | 28-3am-sunrise-hike |
| Scheduled 8 Dec | Bungee jumping | 29-would-you-bungee |
| Scheduled 8 Dec | Cliff jumping | 30-would-you-jump-from-here |
| Scheduled 8 Dec | Paragliding | 31-would-you-paraglide |
| Scheduled 9 Dec | White-water rafting | 32-white-water-rafting |
| Scheduled 9 Dec | Basketball (could you dunk?) | 33-could-you-dunk |
| Scheduled 9 Dec | Motocross (send it or skip it?) | 34-send-it-or-skip-it |
| Scheduled 10 Dec | Tennis (250 km/h serve) | 35-could-you-return-this-serve |
| Scheduled 10 Dec | Boxing (90% mental) | 36-boxing-is-mental |
| Scheduled 10 Dec | Parkour | 37-parkour-is-insane |
| Queued 11 Dec | "I wanna try everything" montage | 38-i-wanna-try-everything |
| Queued 11 Dec | Go-karting POV | 39-pov-go-karting |
| Queued 11 Dec | Mid-life crisis at 42 (loop) | 40-midlife-crisis-at-42 |
| Queued 12 Dec | Zipline (don't look down) | 41-dont-look-down |
| Queued 12 Dec | How hard can it be? (meme) | 42-how-hard-can-it-be |
| Queued 12 Dec | Therapist: how do you relax? (meme) | 43-therapist-how-do-you-relax |
| Queued 13 Dec | Rate this 1-10 (meme) | 44-rate-this-1-to-10 |
| Queued 13 Dec | Friend made you go first (meme) | 45-friend-made-you-go-first |
| Queued 13 Dec | Would you do this for $1,000? (meme) | 46-would-you-do-this-for-1000 |
| Idea | Kayaking | |
| Idea | Wingsuit / BASE (if footage exists) | |
| Idea | Ice climbing / mountaineering | |
| Idea | Kitesurfing / windsurfing | |

## More sports ideas (all kinds)
Football skills, volleyball, swimming, sprinting/athletics, gymnastics, martial arts (MMA, karate, judo), cycling/BMX, golf, horse riding, rowing, ice hockey, figure skating, Formula 1/karting, rugby, cricket, table tennis, archery, weightlifting/calisthenics, yoga, sailing, horse racing.

Formats that work for any sport: "Could you do this?", "Day 1 vs Day 365", "POV:", "X is 90% mental", a surprising-fact caption, and a question at the end.

## Football story ideas
| Status | Story |
|---|---|
| Made | The Miracle of Istanbul (Liverpool 3-3 Milan, 2005) |
| Idea | Leicester City 5000-1 champions (2016) |
| Idea | Agüero 93:20 (2012) |
| Idea | A famous penalty heartbreak |
| Idea | Fastest goal in World Cup history |

## Rules
- **No subtitles or on-screen text (from 13 Dec).** Pure footage + music only (`pure.py`). Captions/hashtags go in the YouTube description, not on the video.
- **Music: original compositions only** (`shorts/music.py`, FluidSynth + FluidR3 GM soundfont, MIT). Styles: cinematic, chill (lo-fi), ambient, hype. No noise layers (crackle/wind), no third-party tracks.
- Never repost other people's clips (copyright strikes). Use stock footage, animation or the owner's own footage.
- Max 3 YouTube uploads a day through vidIQ's free plan, at 12:00, 17:00 and 21:00 Morocco time (UTC).
- Every caption ends with a question to get comments.

## What the reference reels teach (from the 4 Instagram examples)
| Reference | Why it works | Pattern to reuse |
|---|---|---|
| Canyon bungee with flips | Instant action, huge scenery, one smooth shot | **Action in the first second.** No title card; start mid-jump |
| "Me: I wanna try… / Bro: try what? → everything." | Relatable meme setup, then nonstop variety | **Meme dialogue hook + fast montage** cut on the beat |
| Real-life downhill karting | First-person immersion, chaos, crashes, nostalgia | **POV / first-person** shots make the viewer feel like they're doing it |
| Wing walking: "mid-life crisis at 42" | Shock visual + funny caption, 9 s loop | **Funny caption that reframes the danger**, short enough to loop |
| Cliffside zip-rail + night canyon swing | Vertigo, looking straight down, bucket-list place | **Fear of heights**: feet dangling over a drop |

**Formula:** shocking visual at 0:00 → one funny or relatable line of text → fast cuts on the beat (under 25 s, or a 9 s loop) → a question or "tag someone" at the end.

## New ideas built from these patterns (all can reuse footage we already have = free)
| Idea | Pattern | Clips we already have |
|---|---|---|
| "POV: you said 'how hard can it be?'" | Funny caption + montage of hard sports | snowboard fall, parkour, climb, surf, box |
| "My therapist: and what do you do to relax? / Me:" | Meme dialogue + extreme cuts | bungee, cliff, moto, sky |
| "Things you should do before 30" | Bucket-list montage, numbered | sky, dive, para, hike, raft, camp |
| "Rate this from 1 to 10 😳" | Short scary clip + comment bait | zip, bungee, cliff, climb |
| "Me after watching one YouTube tutorial" | Funny caption over a pro doing it | parkour, skate kickflip, dunk |
| "Pick one: A or B?" (2 sports side by side) | Choice = comments | surf vs snow, bungee vs sky, bike vs moto |
| "POV: your friend convinced you to go first" | Relatable, vertigo | cliff edge, bungee top-down, zip POV |
| "Mid-life crisis at 42" Part 2 / 3 | Series of the loop format | moto, surf, raft, climb |
| "Mom said be home by 9pm" | Funny caption over a sunset adventure | cliff sunset jump, hike sunrise, para |
| "This is my version of meditation" | Calm/extreme contrast | dive, para, camp, hike |
| "Day 1 vs Day 365" series | Progress story | skate, snow, box, bball |
| "Would you do this for $1,000?" | Money hook + comments | bungee, zip, cliff, sky |
| "Sports that look easy but aren't" | Surprising list | tennis serve, climb, box, snow |
| "How fast is this?" speed facts | Fact hook + numbers | tennis 250 km/h, cliff 85 km/h, kart 100 km/h |
| "Rich people hobbies vs normal people hobbies" | Comparison meme | para/sky/dive vs skate/bball/hike |

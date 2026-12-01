# You're gonna die

Slug: `gonna-die` · Target: ~65 s · 200 spoken words · Format: 9:16 monochrome motion graphics · Style: tough-love roast, memento mori ("remember you will die")

---

## Narration (paste into ElevenLabs)

```
You're gonna fucking die.

Not today, probably. But it's coming, and it doesn't give a shit about your plans.

If you make it to eighty, you get about four thousand weeks. If you're twenty, a thousand of them are already gone.

And what are you doing with the rest?

You're saving your dream for someday. Someday isn't on the calendar.
You won't text her back because you're scared. You're scared of a text message, and you're gonna die.
You won't start the business because people might laugh. Those people are gonna die too.
You're waiting to feel ready. Nobody on a deathbed ever said, I'm glad I waited.

Psychologists who studied regret found something brutal. In the short run, people regret the dumb shit they did. But over a lifetime, they regret what they never did.

Nobody's gonna remember your embarrassing attempt. You'll remember never trying.

So here's the truth. Dying isn't the tragedy. Dying with your dream still folded up in your pocket, that's the tragedy.

Send the text. Book the flight. Make the call. Start the damn thing badly.

Because the clock doesn't pause while you think about it.

You're gonna fucking die. Make sure you lived first.
```

---

## Voice direction

- **Voice:** a calm, blunt truth-teller, not a screaming coach. The power is in how matter-of-fact it sounds. (Adam or Jessica both work; Adam's deeper tone suits the gravity.)
- **Pace:** medium, about 180 words per minute, with real pauses.
- **Hook:** "You're gonna fucking die." Flat, almost casual. Then a long beat.
- **The four-thousand-weeks line:** slow and precise, like reading a bill.
- **Contrast lines:** setup, then a dry punchline. "You're scared of a text message…" *(beat)* "…and you're gonna die."
- **"Dying isn't the tragedy.":** drop the volume. Let "folded up in your pocket" land softly.
- **"Send the text. Book the flight. Make the call.":** speed up, like a checklist being fired off.
- **Close:** "You're gonna fucking die." Pause. "Make sure you lived first," quiet and final.
- ElevenLabs: Stability ~45, Similarity ~75, Style ~20.

---

## Scene plan

Caption markup: `^word` = BIG CAPS, `*word*` = italic serif.

| # | Beat | ~Time | Caption emphasis | Visual |
|---|---|---|---|---|
| 1 | Hook | 0–3 s | You're gonna ^die. | A single person standing on the ground line. A heartbeat line (ECG) runs across the screen behind them and beeps. |
| 2 | Not today | 3–8 s | Not *today* / doesn't give a ^shit about your plans | An hourglass appears beside them, sand running. A to-do list labeled "PLANS" floats up and gets ignored by the sand. |
| 3 | 4,000 weeks | 8–16 s | about ^four thousand weeks / a ^thousand of them are already *gone* | A grid of ~4,000 tiny squares (80 rows of 52 weeks) fills the screen. The first quarter fills in solid ("GONE"). A counter reads "4,000 WEEKS · AGE 20: ~1,000 USED". Footer: "ILLUSTRATIVE (80-YEAR LIFE)". |
| 4 | The question | 16–18 s | what are you *doing* with the rest? | Camera pushes into the empty squares. A cursor blinks inside one. |
| 5 | Contrast engine (×4) | 18–33 s | *someday* / scared of a ^text / they're gonna die ^too / *ready* / glad I ^waited | Four quick cards. A calendar with no "SOMEDAY" column. A phone with an unsent draft ("hey…") under a "SEND" button nobody presses. A "BUSINESS" door with laughing speech bubbles that fade like ghosts. A "READY: 12%" loading bar that never finishes. |
| 6 | Why it hits | 33–43 s | ^regret / short run: what you *did* / lifetime: what you ^never did | A timeline chart with two lines: "REGRET: THINGS I DID" starts high and drops, while "REGRET: THINGS I NEVER DID" starts low and climbs past it. Source label: *Gilovich & Medvec, JPSP 1994*. |
| 7 | Nobody remembers | 43–48 s | embarrassing *attempt* / never ^trying | A crowd laughing briefly, then fading. The person stays alone, haunted by a "NEVER TRIED" tag. |
| 8 | The twist | 48–55 s | Dying isn't the ^tragedy / *folded up in your pocket* | A folded paper slips out of the person's pocket: it unfolds to show "THE DREAM". Spotlight on it. |
| 9 | Command | 55–61 s | ^Send / ^Book / ^Call / ^Start the damn thing *badly* | Rapid checklist: a SEND button pressed, a plane ticket, a phone call, an ugly first draft. Each one fills a week square in the grid. |
| 10 | Clock | 61–63 s | the clock doesn't ^pause | A stopwatch keeps ticking. The pause button doesn't work. |
| 11 | Close | 63–65 s | gonna ^die / lived ^first | The heartbeat line from the opening keeps going as the week grid lights up behind the person. Fade to black on the last beep. |

Labels: show "ILLUSTRATIVE (80-YEAR LIFE)" on the weeks grid and the source label on the regret chart.

---

## Claims table

| Claim in script | Source | Status |
|---|---|---|
| Live to 80 and you get about four thousand weeks; at twenty, about a thousand are gone | Arithmetic: 80 × 52.18 ≈ 4,170 weeks; 20 × 52.18 ≈ 1,040. (The "4,000 weeks" framing is popularized by Oliver Burkeman, *Four Thousand Weeks*, 2021.) | Accurate as rounded math. It's an illustration, not a life-expectancy claim. |
| In the short run people regret what they did; over a lifetime, what they never did | Gilovich, T. & Medvec, V. H. (1994). *The temporal pattern to the experience of regret.* Journal of Personality and Social Psychology, 67(3), 357–365. Expanded in Gilovich & Medvec (1995), *Psychological Review*, 102, 379–395. | Verified from the PubMed abstract: "Actions cause more pain in the short-term, but inactions are regretted more in the long run." Kahneman (1998) argued that many long-term inaction regrets are "wistful" rather than painful, and the authors partly agreed. The script's simple framing matches the main finding. |
| "Nobody on a deathbed ever said, I'm glad I waited" | Rhetorical line | Not a study claim. |

Sources checked: [PubMed 7965599 (Gilovich & Medvec 1994)](https://pubmed.ncbi.nlm.nih.gov/7965599/), [Kellogg: The experience of regret (1995)](https://www.kellogg.northwestern.edu/academics-research/research/detail/1995/the-experience-of-regret-what-where-when-and-why/?p=1), [Kellogg: Varieties of regret, debate with Kahneman (1998)](https://www.kellogg.northwestern.edu/academics-research/research/detail/1998/varieties-of-regret-a-debate-and-partial-resolution/?p=1).

Ethics check: the death theme is used as a reason to live fully and take healthy risks (texting, travelling, starting a business). There's nothing about self-harm, and nothing that glamorizes dying. If a platform flags the hook, the rest of the script makes the "live more" message clear.

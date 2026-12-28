# Video coloring

Code: `video_validation.py`. It shows the verse and colors each letter and harakah, from right to left,
while its sound is recited. Input: the mp3, the CSV and the Uthmani text of a track.
Output: `videos/<reciter>_<track>_<mode>.mp4` (not in git, replaced each time it is generated).

To change a behavior, edit this file or name the decision number (D1, D2...). Names in capitals are
constants in the Constants column of the notebook.

```
verse --> 1. phonetic text that remembers its positions --+
                                                          +--> 3. match --> 4. draw --> 5. video
CSV ----> 2. sounds, each with a start and an end --------+
```

## Step 1: verse to phonetic, with positions

The CSV describes what is heard and the video colors what is written, so the two must be linked.
`validate.py` already converts the verse to a phonetic text. Here the same functions are run, but on a
special string (`TrackedText`) where each character remembers which verse positions it comes from.

1. Number the characters of the verse: 0, 1, 2...
2. Run `uthmani_to_imlaei`, then `imlaei_to_phonetic_transcript`, on the numbered text.
3. When a rule replaces some characters, choose the origin of the new ones:

| Situation | Origin | Example |
| --- | --- | --- |
| Character on both sides | Keeps its origin | |
| Two identical letters merge | The **second** one, which is the one pronounced | مِن نِّعۡمَة: the first ن is silent |
| Same number of characters | One to one | أ becomes ء |
| Several signs become one | All of them | ـٔ becomes ئ |
| One sign becomes several | That sign, for all of them | ــٌ becomes ــُ + نْ |
| Character added from nothing | The character before it, ignoring a shaddah | the long "a" of ٱللَّهِ goes to the fathah |

4. Check that the result is exactly the text produced by `validate.py`. If not, stop with an error.

Example, ٱللَّهِ. Positions 0 and 1 never appear on the right, so they are silent:

| Phonetic | Position in the word | CSV row (alkawthar) |
| --- | --- | --- |
| ل | 2 (second ل) | 5 |
| ــَ | 3 | 6 |
| ــّ | 4 | 5 |
| ا | 3 (borrowed from the fathah) | 6 |
| ه | 5 | 7 |
| ــِ | 6 | 8 |

## Step 2: CSV rows to sounds, with times

Each row becomes one or more sounds (letter, vowel, long vowel, sukun, shaddah), and each sound knows its
row. The resulting text must be identical to the one made by `phonemes_to_phonetic_transcript`, otherwise
the notebook stops with an error. Then each sound gets a time:

| Row | Time of each sound |
| --- | --- |
| Letter alone, or vowel alone | The whole row |
| Letter + sukun | Both during the whole row |
| `sokon (shaddah)` (held) | The letter and the shaddah together, during the whole row. The vowel comes with the next row |
| `silence (shaddah)` | **The shaddah alone.** The letter starts at the next row |
| Letter + vowel | Shared in proportion to the typical durations of a consonant and of a vowel |
| `madd` | The short harakah first, for the duration of a typical vowel (at most `MAX_SHORT_PART_OF_MADD` of the row), then the long letter |
| Sound without a row ("missed sound" in `validate.py`) | Placed at the beginning of the row where it was noticed |

Typical durations are the medians, in the same track, of the consonants and vowels that have separate rows.
`DEFAULT_CONSONANT_DURATION` and `DEFAULT_VOWEL_DURATION` are used if there are none.

**Syllable modes.** A syllable is a consonant followed by its vowel (a harakah or a madd). The table above gives
the times of `one_by_one`. The other modes change them, and all the combinations with `SPLIT_TANWIN` are explained
with examples in the Constants column of the notebook:

| Mode | How a syllable is colored |
| --- | --- |
| `one_by_one` | The consonant, then the harakah, then the madd letter |
| `together` | All its signs start and finish together, each with its own moving edge |
| `madd_apart` (default) | The consonant and its harakah together during the consonant, then the madd letter during the long vowel |
| `sweep` | A single edge crosses the whole syllable from right to left, at constant speed |

In all of them:

- A letter with a sukun is not part of a syllable. In بِسۡمِ, بِ comes first, then سۡ.
- A held shaddah (نّ) belongs to the syllable that follows it.
- During `silence (shaddah)`, the shaddah is colored alone. The letter and its harakah come after.
- The "n" of a tanwin comes after the syllable.

In `madd_apart`, if the madd has no letter of its own (ٱللَّهِ), the harakah is colored during the long vowel.

**Between two rows:** a gap of at most `MAX_SHORT_GAP` is given to the next sound, which starts earlier. In
a longer gap, nothing moves. Small overlaps are removed by starting the second row later.

## Step 3: match

1. Compare the phonetic text of the verse with the sounds of the CSV (Levenshtein, like `validate.py`).
2. **Equal:** the written character receives the time of the sound, through the positions of step 1.
3. **Replaced:** the written character is colored during the sound that was recited instead.
   Example: the final kasrah of ٱلرَّحِيمِ is colored during the sukun of waqf.
4. **Written but without a sound in the CSV:** grey. Example: the last alif of أَنَا۠.
5. **In the CSV but not written:** ignored. The time of the row still goes to its other sounds.
6. Cases 3 to 5 are listed in the Conflicts table of the notebook.
7. **Iqlab** (مِنۢ بُطُونِ): the "m" sound is moved from the ن to the small mim, so the ن becomes grey.
8. **Signs dropped by the conversion but still part of a sound** (`SIGNS_COLORED_WITH_THEIR_LETTER`): they
   take the time of their letter. Example: the shaddah of مِّنۢ.
9. **Every character still without a time is silent**: grey from the first frame, and skipped.

A character with several times (the fathah of ٱللَّهِ) is filled once, across all of them.

## Step 4: draw

1. HarfBuzz joins the letters of each word and says which character each shape belongs to. If the font
   merges two signs (shaddah + kasrah), the merge is disabled for these two signs only.
2. Words are placed on lines of similar lengths. If there are more than `MAX_LINES_PER_PAGE` lines, they are
   divided evenly between pages. A page is replaced `PAGE_HOLD` seconds after its last sound, or
   earlier if the next page has to start.
3. **Tanwin**, if `SPLIT_TANWIN` is `True`: ــً and ــٍ are made of two strokes. The upper one is colored
   during the vowel, the lower one during the "n". ــٌ is a single shape, so its right half is used for the
   vowel and its left half for the "n". If the "n" is not pronounced (idgham), the second part is grey.
   If `SPLIT_TANWIN` is `False`, the whole sign is filled during both sounds.
4. Colors: `UPCOMING_COLOR`, `RECITED_COLOR` (it stays after the sound), `SILENT_COLOR`.

## Step 5: video

For each frame, a shape is filled from its right edge up to `elapsed time / duration` of its width. In `sweep`, the
edge crosses the whole syllable instead of each shape. The
frames are sent directly to ffmpeg, which adds the audio of the mp3.

## Design decisions

| # | Decision | Reason |
| --- | --- | --- |
| D1 | Run the functions of `validate.py` on a tracked text, instead of reversing or copying them | They lose information, so they cannot be reversed. A copy would become different over time |
| D2 | `validate.py` is not modified: the notebook runs it and takes its functions | Requested |
| D3 | Conflicts never stop the video, they are reported | The video is meant to show labeling errors |
| D4 | Silent characters are grey from the start | Requested |
| D5 | Iqlab colors the small mim, not the ن | Requested |
| D6 | `silence (shaddah)` colors the shaddah alone | Requested |
| D7 | Tanwin split in two, with a switch | Requested |
| D8 | The next sound takes the short gaps | Many come before ك, ط, ت or ب, where the mouth is closed just before the sound |
| D9 | Letter + vowel rows are shared using the medians of the track | An estimate: the CSV does not say when the vowel starts |
| D10 | A madd is split into short harakah, then long letter | It is one continuous sound, so any split is a visual choice |
| D11 | Font: Noto Naskh Arabic | It keeps لأ and ٱللَّهِ as separate letters. AlQalamQuran merges them, and Scheherazade merges the hamzah or the shaddah with the harakah |
| D12 | 60 frames per second | The shortest segment lasts 26 ms, less than one frame at 30 per second |
| D13 | uharfbuzz + pycairo + ffmpeg | Subtitles, Pillow and HTML do not give control over a single harakah |
| D14 | A syllable is a consonant and its vowel, without the sukun letter that follows | Requested |
| D15 | Four syllable modes, chosen in the notebook. `madd_apart` is the default (`DEFAULT_SYLLABLE_MODE`). Each one has its own video file | Requested. The videos can be compared |
| D16 | In `madd_apart`, the short harakah before the madd letter goes with the consonant | The madd letter then lasts exactly as long as the long vowel |
| D17 | In `sweep`, the edge follows the width of the letters, not the boundary between the sounds | A single movement at constant speed |

## Known limits

- **Rows with both a letter and a vowel** have an estimated boundary (D9). Do not use the video to judge it.
- **annahl78, row 55:** the ع is missing from the segments, so it is colored during a row labeled م.
- **Gaps of the conversion:** the ones listed in [phonetic_pipeline.md](phonetic_pipeline.md) apply here
  too. Example: in بِٱللَّهِ, the ٱ and the first ل are not recognized as silent by the conversion. They
  end up grey, but as reported conflicts.
- **Repeated phrases:** a phrase recited twice must also be written twice in the text, as in annahl78.
- **Open tanwin** (ـٗ, U+0657 and similar, used in some Quran texts) is not known by the conversion, so it
  is grey, as a reported conflict.
- **The font path is a Windows path** (`FONT_PATH`).

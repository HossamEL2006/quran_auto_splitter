# Phonetic pipeline

Code: `validate.py`. Labels are validated by building the same
phonetic transcript from two independent sources and comparing them:

```
Uthmani verse -> uthmani_to_imlaei -> imlaei_to_phonetic_transcript -> "true" transcript ---+
                                                                                            +-> diff
CSV labels ---> phonemes_to_phonetic_transcript ------------> "reconstructed" transcript ---+
```

A phonetic transcript is Arabic text without spaces, spelled as pronounced: silent letters dropped,
hamzah always written ء, tanwin written as a vowel + نْ, and some tajweed rules applied.

## Verse side

**`uthmani_to_imlaei(text, add_omitted_sukun=True, keep_alif_wasla=False)`** converts Quranic
spelling to standard spelling: removes stop signs, resolves the dagger alif and hamzah forms, and adds
the sukun that Uthmani script omits on ن and م because of tajweed rules (idgham, iqlab, ikhfa).
`keep_alif_wasla=True` is needed for the next step to drop a silent ٱ that is not part of "ال", as in
وَٱنۡحَرۡ. `validate.py` uses it.

**`imlaei_to_phonetic_transcript(text, include_non_sakina_rules=True)`** applies, in this order:

1. Drop alif wasla, except before lam, where it becomes ا for the "ال" rules
2. Write out the long alif in الله
3. "ال" before sun letters: drop both letters. Before moon letters: drop only the alif
4. ة becomes ت, and every hamzah form becomes ء
5. Expand tanwin
6. آ becomes ء + ا at the start of a word, otherwise ا
7. Remove spaces, so that the next rules work across words
8. نْ is dropped before ي ر م ل و ن (idgham) and becomes مْ before ب (iqlab). In ikhfa it stays نْ,
   like the `non` + `sokon` of the labels

The order matters: steps 1, 3 and 6 need word boundaries, step 8 needs them gone, and step 8 also
relies on the نْ produced by step 5.

## CSV side

**`phonemes_to_phonetic_transcript(csv_path)`** reads the rows in order and keeps some state:

- `sokon (shaddah)` is held back, then written with the vowel or madd of the following row
- `silence (shaddah)` adds no sound; the shaddah is written after the next vowel or madd
- a `madd` row writes the short vowel followed by the long letter
- mismatched neighboring sounds trigger a warning, and the missed sound is inserted

## Comparison

Apply `normalize_arabic` to both sides first. Then use `print_readable_diff(reconstructed, true)` for
text output, or `compare_transcripts(..., style="simple" | "ide")` for colored HTML in a notebook.
Pass `dark_mode=True` to the display functions if the editor uses a dark theme.

## Known gaps

The rules cover the two verses labeled so far. Expect to extend them for each new track.

Listed as open in `data/alhussary/alkawthar/notes.md`:

- **Waqf**: stopping on a word turns its last vowel into a sukun. The verse side ignores this, so
  each stop gives one expected difference.

Observed by running the converter on other words (not present in the current tracks):

| Input | Problem |
| --- | --- |
| ٱلسَّمَٰوَٰتِ, وَٰحِدٌ | A pronounced و followed by a dagger alif is replaced by ا. The rule is meant for ٱلصَّلَوٰةَ, where the و has no vowel. Likely related to the `[TODO]` in `uthmani_to_imlaei` |
| رَحۡمَةً, هُدًى | Fathatan is expanded only when followed by ا, so here it stays as is |
| مُوسَىٰ | ى is not converted to a long ا |
| بِٱلۡحَقِّ, بِٱللَّهِ | "ال" is handled after و and ف only, so after other prefixes the ا (and, for sun letters, the ل) remains |
| لِلَّهِ | The long alif of الله is not added in this form |
| فِي ٱلۡأَرۡضِ | A long vowel before a silent alif wasla is not shortened |
| مَن يَقُولُ | The ن is dropped, but nothing marks the merged letter as lengthened (no shaddah) |

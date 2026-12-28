1. The sukun of waqf still causes a conflict at every waqf.

2. [FIXED] ~~Alif madda is not handled correctly by the parsers. It should become (in the phonetic transcription) a hamzah followed by alif if it's at the beginning of the word; otherwise, it should become a regular alif.~~

3. [IMPLEMENTED] ~~When some letters have a shaddah on them, the segmentation process faces a problem where a segment must be reserved for full silence. For example, in the word "لِرَبِّكَ", the shaddah on the baa is not pronounced by making the sound "bbbbb" for a long duration (it's impossible; even if you try, the sound only comes out at the end). For the letter baa, the shaddah is instead emphasised by a little moment of silence before pronouncing the "b" sound (where you typically hold your breath).~~

    ~~On the contrary, when pronouncing the shaddah on the lam letter in the word "ٱللَّهِ" for example, there's a small duration where you make the sound "lllll", and that's what emphasises the shaddah.~~

    ~~So far, we only encountered the shaddah of the second case, and so in the segmentation and labeling process, we were reserving a row just for the "lllll" sound, that we label with a "sokon (shaddah)" harakah, and then segment the actual harakah into its own row. We can no longer do that with this example since the "sokon (shaddah)" part is total silence. A solution might be to add a "silence (shaddah)" option to the CSV to label these moments of silence due to shaddah.~~

    ~~These are all the letters that face the same issue: ء، ب، ت، د، ض، ط، ك، ق.~~

4. [FIXED] ~~The alif wasla in the word "وَٱنۡحَرۡ" was not omitted by the imlaei_to_phonetic_transcript function.~~

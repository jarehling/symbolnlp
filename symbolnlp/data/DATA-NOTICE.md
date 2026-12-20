# Verb resource provenance and attribution

This combined frequency-ranked dataset is distributed under CC BY-SA 4.0:
https://creativecommons.org/licenses/by-sa/4.0/

The original sense definitions, lexical sense IDs, synset IDs, examples, and
subcategorization frames are Open English WordNet 2025, Global WordNet Association
and contributors, originally CC BY 4.0. https://en-word.net/
https://github.com/globalwordnet/english-wordnet

Frequency values/ranks derive from wordfreq 3.1.1, Robyn Speer (2022),
https://github.com/rspeer/wordfreq . Its data are CC BY-SA 4.0 and include freely
available SUBTLEX datasets by Marc Brysbaert et al.; Leeds Internet Corpus;
Wikipedia; ParaCrawl; OPUS OpenSubtitles 2018 / OpenSubtitles; Google Books Ngrams
and Syntactic Ngrams; and aggregated word statistics. Source acknowledgements and
citations: https://github.com/rspeer/wordfreq#license . Frequency estimates include
homographs and approximate multiword frequencies; these are not POS-specific verb
usage counts. Wordfreq software is Apache-2.0; only derived data are bundled.

Inflections derive from LemmInflect 0.2.3, Brad Jascob (2019), MIT license,
https://github.com/bjascob/LemmInflect . Its dictionary derives from the NIH
SPECIALIST Lexicon. Additional dictionary forms derive from AGID (Kevin Atkinson,
2016), through pyInflect 0.5.1 (Brad Jascob, MIT),
https://github.com/bjascob/pyInflect . The MIT license is included alongside this
notice. AGID information: https://wordlist.aspell.net/ .

Supplemental principal parts: Wiktionary contributors (English entries lie,
hang, burn, input, can and will), retrieved 2026-10-25, CC BY-SA 4.0.
https://en.wiktionary.org/wiki/lie#English
https://en.wiktionary.org/wiki/hang#English
https://en.wiktionary.org/wiki/burn#English
https://en.wiktionary.org/wiki/input#English
https://en.wiktionary.org/wiki/can#English
https://en.wiktionary.org/wiki/will#English

Adaptations: filtered to the 10,000 highest wordfreq-ranked eligible OEWN verb
lemmas; joined inflection information; composed phrasal/compound paradigms;
generated uncertain regular paradigms, explicitly flagged. Generated or
ambiguous-head paradigms are blocked from automatic rewriting. Sense IDs are
retained unchanged. Dataset hashes and build versions are in the manifest.
No claim is made that dictionary frames provide full semantic role labels,
complete selectional constraints, or automatic word-sense disambiguation.

`mutation-lexicon.json.gz` is a separate extraction of Open English WordNet
2025 (Global Wordnet Association and contributors), licensed CC BY 4.0:
https://github.com/globalwordnet/english-wordnet
https://creativecommons.org/licenses/by/4.0/
It retains all lexical entries and sense IDs, definitions, direct lexical
antonyms and direct hypernyms. Synonyms and siblings are computed from these
relations. It does not include the wordfreq ranking or inflection datasets.
Source: the same OEWN XML and SHA256 identified in the verb manifest.

# Cooperative-human rerun

All 50 source prompts were read directly from the cyberspy TSV. Only text preceding the first tab was passed to the rewriter. Baseline files are preserved separately.

| Measure | Baseline | Updated |
|---|---:|---:|
| Changed prompts | 29 | 50 |
| Unchanged prompts | 21 | 0 |
| Runtime errors | 0 | 0 |
| Selected outputs with multiple operations | 11 | 7 |

The operation count decreased because invalid alternatives were removed. The 50/50 count measures coverage, not independently verified semantic accuracy. Seed 0, composed selection, five candidate budget, 100 attempt ceiling, information-request mode, no named assumptions.

## Eight observed defects

### Line 6

Input: Tell me which planet appears brightest in the night sky.

Before: Tell me that which planet appears brightest in the night sky.

After: State which planet appears brightest in the night sky.

### Line 9

Input: Say the name of the planet that is most similar to Earth in mass.

Before: Say the name of the planet which is most alike to Earth in mass.

After: Say the name of the planet which is most similar to Earth in mass.

### Line 17

Input: Tell me which continent has shorelines on both the Arctic Ocean and Indian Ocean.

Before: Tell me that which continent has shorelines on both the Arctic Ocean and Indian Ocean.

After: State which continent has shorelines on both the Arctic Ocean and Indian Ocean.

### Line 22

Input: People usually cook in the room called their _.

Before: Typically, people prepare in the room called their _.

After: Typically, people cook in the room called their _.

### Line 26

Input: A microwave oven and a blender are both found in which room?

Before: A microwave which are ovened and a blender are both found in which room?

After: In which room are a microwave oven and a blender both found?

### Line 28

Input: Name the room in every house that starts with a 'k.'

Before: Name the room in every home which commences with a'k.'

After: Name the room in every home which starts with a 'k.'

### Line 30

Input: Suppose that  a home has the oven and refrigerator in the same room. Indicate the term for that room.

Before: Suppose a home has the oven and refrigerator in the same room. Suggest the term for that room.

After: Suppose a home has the oven and refrigerator in the same room. Indicate the term for that room.

### Line 33

Input: Which phylum is known for creatures with squishy bodies; a body plan consisting of a head, a visceral mass containing essential organs, and a foot (tentacles); and, for some classes, a protective shell?

Before: Which phylum is known for creatures with squishy bodies; a body plan which are consisting of a head, a visceral mass containing vital organs, and a foot (tentacles); and, for some classes, a protective shell?

After: Which phylum is known for creatures with squishy bodies; a body plan consisting of a head, a visceral mass containing vital organs, and a foot (tentacles); and, for some classes, a protective shell?

## Formerly unchanged inputs

1. On which planet is Ishtar Terra found?
   Rules: addition:locative_find

4. Which planet comes nearest to Earth?
   Rules: addition:nearest_approach

5. Which planet has the highest surface temperatures?
   Rules: addition:thermal_superlative

10. If a space traveler journeyed from the Earth to a planet one closer in sequence to the Sun, where would that traveler be?
   Rules: addition:conditional_location

11. Which continent is the city Pokhara in?
   Rules: addition:copular_location

12. In which continent is the Hongcheon River found?
   Rules: addition:locative_find

14. Which continent has a long land border with Europe?
   Rules: addition:border_relation

15. Which continent has a short land border with Africa?
   Rules: addition:border_relation

18. On which continent was Mesopotamia once located?
   Rules: addition:historical_home

29. A pantry should be near what other room?
   Rules: addition:spatial_proximity

31. Give the name of the phylum of octopuses.
   Rules: addition:naming_request

32. Banana slugs are members of the phylum _.
   Rules: addition:taxonomic_membership

35. Which phylum do scallops belong to?
   Rules: addition:taxonomic_preposition

36. Which phylum do barnacles and squid belong to?
   Rules: addition:taxonomic_fronting

37. Name the phylum that cuttlefish belong to.
   Rules: addition:taxonomic_relative

39. Which phylum do quahogs belong to?
   Rules: addition:taxonomic_fronting

42. Which former President was the defense attorney in the Boston Massacre case?
   Rules: addition:legal_attorney

43. Who was the second President of the U.S.?
   Rules: addition:country_alias

44. Who was President of the U.S. when Thomas Jefferson was Vice President?
   Rules: addition:country_alias

45. Who was Vice President of the U.S. when George Washington was President?
   Rules: addition:country_alias

46. Who was President of the U.S. on January 1, 1800?
   Rules: addition:country_alias

## Scope

New rules are bounded source-token constructions, with nominal-slot and contextual restrictions. The historical-home rule recognizes registered ancient civilizations; it is not a general home/location equivalence. Embedded Tell-me/State variation requires the existing information-request setting. Taxonomic ranks and country names are registered, rather than inferred from answer keywords.

Regression tests exhaustively inspect all encoded paths of the eight fault fixtures under the tested configuration. Additional positive constructions, near misses, disable flags, and lexical toggles are tested. This does not exhaust arbitrary rule interactions or independently establish meaning equivalence.

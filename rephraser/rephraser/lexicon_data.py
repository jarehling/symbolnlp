"""Curated lexical resources.

Synonym rules are written in a small DSL, one rule per line:

    source{cond,cond} > alt, alt*0.3        one-directional (source -> alts)
    a ~ b ~ c*0.2                            symmetric group (each -> the others)

``*cost`` is a naturalness/meaning-drift penalty (default 0.1).  ``{...}``
lists conditions that must hold for the *source* occurrence (see
``Builder._cond_ok`` for their meaning): trans, intrans, xcomp, noxcomp, ccomp,
comp, noiobj, nooprd, prep:X, noprep:X, pred, attr, num, head=a|b, !a|b, nochild.

Entries are deliberately conservative: a synonym is listed only when it is
interchangeable in the stated context, because meaning preservation matters
more than variety.
"""

VERBS = r"""
buy ~ purchase
begin > start, commence*0.3
start{intrans} > begin, commence*0.3
start{xcomp} > begin
commence > begin, start
end{intrans} > finish*0.15, conclude*0.3
finish{trans,noxcomp} > complete
complete > finish
try{xcomp} > attempt*0.15
attempt > try
help{noxcomp} > assist*0.15
assist > help
need{noxcomp} > require*0.15
require{noxcomp} > need
want{xcomp} > wish*0.3
think{ccomp} > believe*0.15
believe{ccomp} > think
say{ccomp} > state*0.25
reply ~ respond
choose ~ select*0.15
pick{noprt} > choose, select*0.15
allow ~ permit*0.15
prevent > stop*0.2
use{noxcomp} > utilize*0.3, employ*0.3
utilize > use
employ{noxcomp,!worker|staff|people|person} > use*0.2
create > make*0.2, generate*0.25
build ~ construct*0.15
fix{trans} > repair*0.15
repair > fix
increase{intrans} > rise*0.15, grow*0.2
increase{trans} > raise*0.2, boost*0.25
rise > increase
decrease{intrans} > fall*0.15, drop*0.15, decline*0.15
decline{intrans,noxcomp} > decrease*0.15, fall*0.15, drop*0.15
drop{intrans} > fall*0.15
reduce > cut*0.2, lower*0.2, decrease*0.15
improve{trans} > enhance*0.2
enhance > improve
change{trans} > alter*0.2, modify*0.25
alter > change
modify > change, alter
stop{xcomp} > cease*0.3, quit*0.3
leave{intrans} > depart*0.3
discover > find*0.2
discover{ccomp} > find out*0.2, learn*0.25
understand > comprehend*0.3, grasp*0.35
notice > observe*0.2, see*0.2
seem{comp} > appear*0.15
appear{comp} > seem
happen{noxcomp,noprep:to} > occur*0.15
occur{noprep:to} > happen
cause > lead to*0.2, bring about*0.25, result in*0.25
result{prep:in} > lead*0.2
provide > supply*0.2
suggest{subjhuman} > propose*0.2
suggest{subjnonhuman,ccomp} > indicate*0.2
propose > suggest
request > ask for*0.2
enjoy > like*0.3
expect{noxcomp} > anticipate*0.3
assume{ccomp} > suppose*0.3, presume*0.3
realize{ccomp} > recognize*0.3
reject > turn down*0.2, refuse*0.3, decline*0.3
refuse{xcomp} > decline*0.2
approve > accept*0.3
cancel > call off*0.2
postpone > put off*0.2, delay*0.2
achieve ~ accomplish ~ attain*0.3
obtain > get*0.2, acquire*0.25
acquire > obtain*0.25
receive > get*0.25
own ~ possess*0.2
talk ~ speak*0.15
shout ~ yell*0.2
mention > note*0.3
announce > declare*0.3
claim{ccomp} > assert*0.3
argue{ccomp} > contend*0.3, maintain*0.3
admit{ccomp} > acknowledge*0.25, concede*0.3
confirm > verify*0.3
investigate > examine*0.2, look into*0.25, probe*0.35
examine > inspect*0.25, study*0.3
analyze > examine*0.25, study*0.3
analyse > examine*0.25, study*0.3
evaluate ~ assess*0.15
calculate ~ compute*0.2
ignore > disregard*0.2, overlook*0.3
remember{noxcomp} > recall*0.2
recall > remember
organize > arrange*0.3
arrange > organize*0.3
protect > safeguard*0.3, shield*0.3
die > pass away*0.3
live{intrans,noprep:with} > reside*0.35
stay > remain*0.2
remain > stay*0.2
hurry ~ rush*0.2
shut > close
enter > go into*0.3
exit > leave
depart > leave
place > put*0.2
put{noprt} > place*0.25
throw > toss*0.3
hit > strike*0.25
cook > prepare*0.3
eat > consume*0.35
cry{intrans} > weep*0.3
quit{trans} > leave*0.3
connect > link*0.2
divide > split*0.2
solve > resolve*0.2
resolve{noxcomp} > solve*0.25
handle > deal with*0.2, manage*0.3
depend{prep:on} > rely*0.15
rely{prep:on} > depend
discuss > talk about*0.2
consider{trans,noxcomp,nooprd} > think about*0.25
seek > look for*0.2
await > wait for*0.2
tolerate > put up with*0.3
conduct > carry out*0.15, perform*0.25
perform{trans} > carry out*0.2
omit > leave out*0.2
submit > hand in*0.3
return{intrans} > come back*0.25
continue{intrans} > go on*0.3
discard > throw away*0.2
test > try out*0.3
abandon > give up*0.3
extinguish > put out*0.2
establish > set up*0.3
resemble > look like*0.2
show{noiobj} > demonstrate*0.25
demonstrate > show
illustrate > show*0.25
indicate > show*0.25, suggest*0.3
reveal > show*0.25, disclose*0.3
disclose > reveal
inform > tell*0.25, notify*0.25
notify > inform
encourage > urge*0.3
assist > help, aid*0.2
gather ~ collect*0.15
collect > gather
locate > find*0.2
purchase > buy
earn{trans} > make*0.3
"""

# phrasal verb (verb + particle) -> single verb; used when the particle is a
# separate dependent in the parse
PHRASAL = r"""
carry out > conduct*0.15, perform*0.2
find out > discover*0.15, learn*0.2
put off > postpone*0.15, delay*0.2
call off > cancel*0.15
point out > note*0.25, indicate*0.3
figure out > determine*0.25, work out*0.2
give up{trans} > abandon*0.3
give up{intrans} > quit*0.25
go on{intrans} > continue*0.15
come back > return*0.15
go back > return*0.2
bring about > cause*0.15
leave out > omit*0.15
throw away > discard*0.2
show up > appear*0.25, arrive*0.3
try out > test*0.25
think over > consider*0.2
pass away > die*0.25
hand in > submit*0.2
look up{trans} > search for*0.35
set up{trans} > establish*0.3
turn down{trans,!volume|music|heat|radio|sound|light|lights|tv|television} > reject*0.25, decline*0.3
put out{trans,head=fire|flame|flames|blaze} > extinguish*0.2
"""

# verb + preposition -> single transitive verb (prep object becomes dobj)
PREP_VERBS = r"""
deal with > handle*0.15, address*0.3
look for > seek*0.25, search for*0.2
look into > investigate*0.15, examine*0.25
think about > consider*0.2
talk about > discuss*0.15
ask for > request*0.2
wait for > await*0.25
account for > explain*0.3
"""

NOUNS = r"""
car ~ automobile*0.25
job > position*0.3
house > home*0.2
child > kid*0.3
kid > child
problem > issue*0.15, difficulty*0.3
difficulty > problem
mistake ~ error*0.15
reply ~ response*0.15
question > query*0.3
idea > notion*0.3
goal ~ aim*0.15 ~ objective*0.2
result ~ outcome*0.15
effect > impact*0.2
impact > effect
method ~ technique*0.25 ~ approach*0.25
example > instance*0.3
part{!speech} > portion*0.3
region > area*0.15
country ~ nation*0.2
company ~ firm*0.15
worker ~ employee*0.15
doctor ~ physician*0.2
teacher > instructor*0.3
student > pupil*0.3
customer ~ client*0.2
buyer ~ purchaser*0.2
trip ~ journey*0.2
gift > present*0.2
shop ~ store*0.15
photo ~ photograph*0.1
picture > image*0.2
image > picture
film ~ movie*0.15
price > cost*0.2
salary > pay*0.3
chance{!50|percent|%} > opportunity*0.25
opportunity > chance
choice ~ option*0.15
benefit ~ advantage*0.15
drawback ~ disadvantage*0.15
duty > responsibility*0.25
rule > regulation*0.3
start > beginning*0.15
beginning > start
illness ~ sickness*0.2
ability > capability*0.25
understanding > comprehension*0.3
opinion > view*0.2
purpose > aim*0.25
amount > quantity*0.25
rise > increase*0.15
increase > rise*0.15, growth*0.3
decrease ~ decline*0.15 ~ drop*0.15 ~ reduction*0.2
growth > expansion*0.3
change > alteration*0.3
talk > discussion*0.3, conversation*0.3
author ~ writer*0.2
assistance ~ help*0.15
aid > help*0.15
error > mistake
town > city*0.35
road > route*0.35
aim > goal
objective > goal, aim
"""

ADJS = r"""
big{!brother|sister|deal|name|shot|day|fan|mistake|surprise|news|moment|hit|smile|heart|time|success|chance|question|decision|step|game|break|apple|bang|screen|data|picture} > large*0.15
large > big*0.15
huge ~ enormous*0.15 ~ massive*0.2 ~ immense*0.25
fast{!food|lane|track|friend|asleep} > quick*0.15, rapid*0.15
quick > fast*0.15, rapid*0.15
rapid > fast*0.15, quick*0.15
happy{pred} > glad*0.2, pleased*0.2
glad > happy
pleased{pred} > happy*0.15, glad*0.2
sad > unhappy*0.2
unhappy > sad*0.2
afraid ~ scared*0.15 ~ frightened*0.2
important > significant*0.2
significant{!difference|correlation|effect|result|results} > important*0.2
necessary > required*0.2
difficult > hard*0.15, challenging*0.25
hard{pred} > difficult
easy > simple*0.15, straightforward*0.25
beautiful > lovely*0.2, attractive*0.3
smart{!card|phone|watch|home|device|grid|contract|meter|tv|speaker} > intelligent*0.15, clever*0.2
intelligent > smart*0.15, clever*0.2
clever > smart*0.15, intelligent*0.15
stupid > foolish*0.25
rich{!food|dessert|sauce|soil|history|culture|flavor|flavour|color|colour|source|content|text|media} > wealthy*0.15
wealthy > rich
modern > contemporary*0.3
strange ~ odd*0.15 ~ unusual*0.25 ~ peculiar*0.3
rare{!steak|meat|beef} > uncommon*0.2
correct > right*0.2, accurate*0.25
accurate > correct*0.2
precise ~ exact*0.15
wrong{attr} > incorrect*0.15
incorrect > wrong*0.15
certain{pred} > sure*0.1
sure{pred} > certain*0.1
likely{pred,noxcomp} > probable*0.3
obvious ~ evident*0.2
evident > clear*0.2
apparent > evident*0.2, obvious*0.2
whole{attr} > entire*0.1
entire > whole*0.1
main{attr} > primary*0.2, principal*0.25, chief*0.3
primary{attr} > main*0.15
principal{attr} > main*0.15
chief{attr} > main*0.15
major{!league|general|key|chord|scale|version|road|city|cities} > significant*0.25, considerable*0.3
minor{!chord|key|league|scale|character|role|injury|injuries} > slight*0.3
serious{!person|man|woman|face|look|tone|student|relationship|artist|voice} > severe*0.25
severe > serious*0.2
previous > prior*0.2, preceding*0.3
numerous > many*0.1
many{attr} > numerous*0.2
enough{attr} > sufficient*0.2
sufficient > enough*0.2
ready{pred} > prepared*0.2
dangerous > hazardous*0.3, risky*0.3
careful > cautious*0.25
cautious > careful
polite ~ courteous*0.2
rude ~ impolite*0.15
honest > truthful*0.25
famous ~ well-known*0.15
expensive ~ costly*0.15
cheap > inexpensive*0.2
inexpensive > cheap*0.2
boring > dull*0.2, tedious*0.3
funny{!smell|feeling|taste|noise|sound|look} > amusing*0.25
terrible ~ awful*0.15 ~ dreadful*0.3
wonderful > marvelous*0.3, fantastic*0.3
excellent > outstanding*0.25, superb*0.3
nice > pleasant*0.2
pleasant > nice*0.2
sick{pred} > ill*0.15
ill{pred} > sick*0.15
crucial ~ vital*0.15 ~ critical*0.3
vital > crucial*0.15, essential*0.25
essential > vital*0.25
complicated ~ complex*0.15
simple{pred} > easy*0.25
tiny > minuscule*0.35
quiet{pred} > silent*0.35
angry > annoyed*0.35
initial > first*0.2
final{!exam|exams|answer|score|whistle|four} > last*0.25
current{attr} > present*0.3
various > different*0.3
similar{pred} > alike*0.3
unclear > uncertain*0.3
"""

ADVS = r"""
quickly ~ rapidly*0.15 ~ swiftly*0.25
carefully > cautiously*0.3
completely ~ entirely*0.1 ~ totally*0.2 ~ fully*0.2
immediately > instantly*0.25, at once*0.3, right away*0.3
suddenly > abruptly*0.3, all of a sudden*0.3
usually ~ normally*0.15 ~ typically*0.15 ~ generally*0.25
often ~ frequently*0.1
sometimes > at times*0.25, occasionally*0.3
rarely ~ seldom*0.15
currently > at present*0.25, presently*0.3
eventually > ultimately*0.25, in the end*0.25
probably > most likely*0.25
perhaps ~ maybe*0.15 ~ possibly*0.25
certainly > definitely*0.2, undoubtedly*0.3
definitely > certainly*0.2
obviously > clearly*0.2
especially ~ particularly*0.1
mainly ~ mostly*0.15 ~ primarily*0.15 ~ largely*0.25 ~ chiefly*0.3
nearly ~ almost*0.1
approximately > about*0.1, roughly*0.15, around*0.15
about{num} > approximately*0.1, roughly*0.15, around*0.15
roughly{num} > about*0.1, approximately*0.1
around{num} > about*0.1, approximately*0.1
however > nevertheless*0.3
therefore ~ thus*0.15 ~ consequently*0.25 ~ hence*0.3
moreover ~ furthermore*0.1 ~ additionally*0.2
again > once more*0.3
soon > shortly*0.25
later{nochild} > subsequently*0.3
greatly ~ considerably*0.2 ~ significantly*0.25
significantly > considerably*0.2, substantially*0.25
sharply{head=rise|fall|increase|decrease|drop|decline|climb|grow} > steeply*0.3
slightly > a little*0.25, somewhat*0.3
easily > readily*0.3
initially > at first*0.2, originally*0.3
previously > formerly*0.3
unfortunately ~ regrettably*0.3 ~ sadly*0.2
fortunately ~ luckily*0.15
surprisingly > unexpectedly*0.3
apparently > seemingly*0.3
basically > essentially*0.25
finally{head=arrive|come|leave|agree|decide|manage|succeed|finish|realize|understand} > at last*0.25, eventually*0.3
recently > lately*0.35
quietly > silently*0.35
rapidly > quickly
"""

# multiword expressions; matched on lower-cased token sequences inside spans.
# Conditions: next:NNS (next token plural noun), notnext:WORD, notnextpos:VERB
PHRASES = r"""
in order to > so as to*0.2, to*0.15
so as to > in order to*0.15
because of > due to*0.2, owing to*0.3, on account of*0.35
due to{notnextpos:VERB} > because of*0.2, owing to*0.3
owing to > because of*0.15, due to*0.2
in spite of > despite*0.1
despite > in spite of*0.15
prior to > before*0.15
for example ~ for instance*0.1
as a result > consequently*0.2
in addition{notnext:to} > additionally*0.2, furthermore*0.25
in general > generally*0.15
at first > initially*0.2
at last > finally*0.2
at once > immediately*0.15
right away > immediately*0.15
all of a sudden > suddenly*0.15
on purpose > deliberately*0.15, intentionally*0.15
by accident > accidentally*0.15
in the end > eventually*0.2, ultimately*0.25
these days > nowadays*0.15
nowadays > these days*0.15
at present > currently*0.15
at the moment > currently*0.2, right now*0.2
a lot of{next:NNS} > lots of*0.25, many*0.15
lots of{next:NNS} > a lot of*0.15, many*0.15
a lot of > lots of*0.25
a large number of > many*0.15, numerous*0.2
a number of > several*0.25
as soon as > once*0.3
as long as > provided that*0.25, so long as*0.25
provided that > as long as*0.2
with regard to > regarding*0.15, concerning*0.2, with respect to*0.2
regarding > concerning*0.2, with regard to*0.2
in the meantime > meanwhile*0.15
meanwhile > in the meantime*0.15
for the most part > mostly*0.15, largely*0.2
once again > again*0.15, once more*0.2
as a consequence > consequently*0.15
in conclusion > to conclude*0.2
first of all > firstly*0.2, first*0.15
in contrast > by contrast*0.1
in fact > indeed*0.3
as well{notnext:as} > too*0.2
a little{nextpos:ADJ} > slightly*0.25, somewhat*0.3
"""

# subordinating conjunctions (mark subtree, lower-cased)
MARKS = r"""
because > since*0.15, as*0.3
although ~ though*0.1 ~ even though*0.15
whereas > while*0.2
so that > in order that*0.3
until > till*0.3
once > as soon as*0.25
as soon as > once*0.25
in order that > so that*0.15
given that > since*0.25
"""

COORDS = r"""
but > yet*0.25
"""

# --------------------------------------------------------------- word classes
NON_PASSIVE = set("""
be have become seem appear look sound feel remain stay resemble lack cost weigh fit suit
equal get go come let last total number involve deserve enter reach leave fail mean want
need like enjoy hate prefer belong happen exist contain include hold marry meet join
""".split())

# direct objects that form idioms with the verb (no passive / no dative etc.)
IDIOM_OBJECTS = {("take", "place"), ("take", "part"), ("make", "sense"), ("take", "care"),
                 ("have", "fun"), ("make", "way"), ("pay", "attention"), ("take", "turns"),
                 ("lose", "weight"), ("gain", "weight"), ("make", "progress"),
                 ("take", "time"), ("do", "harm"), ("catch", "fire"), ("lose", "track"),
                 ("keep", "track"), ("make", "friends"), ("take", "advantage")}

DATIVE_TO = set("""
give send show offer hand lend teach tell sell pay owe promise write award grant throw
pass mail email loan bring read serve take feed assign leave
""".split())
DATIVE_FOR = set("""
buy make cook find get build bake book order reserve save fetch pour sing draw paint
""".split())

THAT_VERBS = set("""
say think believe know hope feel realize realise suppose guess claim report assume expect
wish notice learn understand admit decide promise insist discover see hear predict
estimate agree tell fear worry doubt
""".split()) - {"doubt"}

ASPECTUAL = set("begin start continue like love hate prefer cease intend".split())

# contradictory adjective pairs: "not X" == "Y"
NEG_ANTONYMS = r"""
possible impossible; likely unlikely; able unable; aware unaware; necessary unnecessary;
clear unclear; certain uncertain; legal illegal; correct incorrect; complete incomplete;
common uncommon; usual unusual; fair unfair; visible invisible; available unavailable;
valid invalid; accurate inaccurate; appropriate inappropriate; relevant irrelevant;
sufficient insufficient; adequate inadequate; consistent inconsistent; effective ineffective;
efficient inefficient; present absent; alive dead; awake asleep; safe unsafe; known unknown;
finished unfinished; lawful unlawful; logical illogical; mature immature; polite impolite;
patient impatient; friendly unfriendly; successful unsuccessful; willing unwilling;
wise unwise; equal unequal; true false; real unreal; comfortable uncomfortable;
healthy unhealthy; pleasant unpleasant; important unimportant; interested uninterested;
kind unkind; happy unhappy; reliable unreliable; stable unstable; acceptable unacceptable;
fortunate unfortunate; familiar unfamiliar; capable incapable; competent incompetent;
reasonable unreasonable; responsive unresponsive; convenient inconvenient
"""

# gradable antonyms usable for comparative converses: A is taller than B == B is shorter than A
COMPARATIVE_ANTONYMS = r"""
tall short; old young; big small; large small; heavy light; fast slow; quick slow;
high low; long short; wide narrow; thick thin; strong weak; rich poor; early late;
expensive cheap; hot cold; warm cool; deep shallow; loud quiet; good bad; easy difficult;
near far; safe dangerous; wealthy poor; bright dim; costly cheap; soft hard
"""

# argument-structure converses.  Fields: verb, new verb, type
#   3: subj A, dobj B, prep P C  ->  subj C, dobj B, prep Q A
#   2: subj A, dobj B            ->  subj B, prep Q A      (or dobj A when Q == '-')
CONVERSES = r"""
sell     buy      3 to   from
buy      sell     3 from to
lend     borrow   3 to   from
borrow   lend     3 from to
give     receive  3 to   from
receive  give     3 from to
own      belong   2 -    to
employ   work     2 -    for
precede  follow   2 -    -
defeat   lose     2 -    to
marry    marry    2 -    -
meet     meet     2 -    -
resemble resemble 2 -    -
"""

# prepositional converses: "B belongs to A" -> "A owns B"
PREP_CONVERSES = {("belong", "to"): "own", ("work", "for"): "employ", ("lose", "to"): "defeat"}

# light-verb constructions: verb -> (light verbs, noun phrase, how the object is introduced)
#   obj: '-' intransitive / keep complements;  'of', 'into', 'to', 'about', 'on' ...
#   keep: complement types that may follow (xcomp, ccomp, prep:on ...)
LIGHT_VERBS = r"""
decide     | make, reach*0.1      | a decision        | -     | xcomp prep:on prep:about intrans
attempt    | make                 | an attempt        | -     | xcomp
try        | make                 | an attempt        | -     | xcomp
analyze    | conduct, perform, carry out | an analysis | of   | trans
analyse    | conduct, perform, carry out | an analysis | of   | trans
investigate| conduct, carry out   | an investigation  | into  | trans
review     | conduct, carry out   | a review          | of    | trans
examine    | conduct, carry out   | an examination    | of    | trans
survey     | conduct, carry out   | a survey          | of    | trans
discuss    | have                 | a discussion      | about | trans
visit      | pay                  | a visit           | to    | trans
promise    | make                 | a promise         | -     | xcomp intrans
contribute | make                 | a contribution    | -     | prep:to
describe   | give, provide        | a description     | of    | trans
explain    | give, provide        | an explanation    | of    | trans
conclude   | come to, reach       | the conclusion    | -     | ccomp-that
assume     | make                 | the assumption    | -     | ccomp-that
walk       | take, go for         | a walk            | -     | intrans
nap        | take                 | a nap             | -     | intrans
shower     | take                 | a shower          | -     | intrans
rest       | take                 | a rest            | -     | intrans
comment    | make                 | a comment         | -     | prep:on
complain   | make                 | a complaint       | -     | prep:about intrans
improve    | make                 | improvements      | to    | trans
change     | make                 | changes           | to    | trans
search     | conduct, carry out   | a search          | -     | prep:for
recommend  | make                 | a recommendation  | -     | ccomp-that
"""

# adjectives that may become manner adverbs when a light-verb noun is verbalised
ADJ_TO_ADV_OK = set("""
careful thorough quick brief sudden rapid comprehensive extensive independent formal
informal close swift hasty cautious systematic rigorous detailed final careful brief
""".split())

PERSON_NOUNS = set("""
person man woman child boy girl people friend mother father parent brother sister son
daughter husband wife teacher student doctor nurse patient customer client manager boss
employee worker colleague neighbor neighbour lawyer engineer scientist researcher author
writer artist player coach president director officer official minister king queen user
member leader guest visitor owner buyer seller partner baby kid uncle aunt cousin
grandmother grandfather citizen resident driver passenger soldier chef farmer journalist
reporter judge candidate voter volunteer chairman chairwoman ceo professor pupil assistant
secretary expert specialist individual victim suspect witness tourist athlete actor actress
singer musician designer programmer developer analyst consultant investor employer
politician senator governor mayor police officer surgeon dentist pilot teenager adult
lady gentleman someone somebody anyone anybody everyone everybody nobody
""".split())

ORG_NOUNS = set("""
company firm team committee board government council organization organisation agency
department university school bank club group family administration ministry court
union party corporation business institute association authority panel jury staff
""".split())

TIME_NOUNS = set("""
morning afternoon evening night day week month year decade century weekend hour minute
moment monday tuesday wednesday thursday friday saturday sunday january february march
april may june july august september october november december spring summer autumn
winter today tonight tomorrow yesterday past future meantime holiday holidays period season
era semester quarter dawn dusk noon midnight time years months weeks days hours minutes
""".split())

# prepositions heading adjunct PPs that may be fronted regardless of object
ADJUNCT_PREPS = set("""
during after before since until till despite throughout following amid amidst according
because regardless prior unlike besides
""".split())
# prepositions that head adjuncts only when the object is a time/place expression
TIME_PREPS = set("in on at for by within over around".split())
PLACE_PREPS = set("in at".split())
LOCATIVE_PREPS = set("""
in on at under near behind inside outside beside between above below among across around
over beneath next
""".split())
# verbs whose locative PP is an argument, so it must not move
LOCATIVE_VERBS = set("""
live stay remain reside be put place go come move arrive travel return sit stand lie hang
keep leave set lay store hide get fall drive walk run fly send bring take throw
""".split())

# adverb mobility classes: zones each may occupy
ADV_MOBILITY = {}
for _w in """yesterday today tomorrow tonight recently eventually later nowadays lately
              afterwards afterward earlier initially previously currently now""".split():
    ADV_MOBILITY[_w] = {"front", "end"}
for _w in """carefully quickly slowly quietly gently rapidly gradually thoroughly
              successfully efficiently effectively correctly properly silently calmly angrily
              eagerly patiently steadily deliberately accidentally secretly openly publicly
              privately briefly regularly frequently often already easily completely
              immediately suddenly finally""".split():
    ADV_MOBILITY[_w] = {"mid", "end"}
for _w in """immediately suddenly eventually gradually recently""".split():
    ADV_MOBILITY[_w] = {"front", "mid", "end"}
ADV_MOBILITY["finally"] = {"front", "mid"}
for _w in """unfortunately fortunately surprisingly interestingly obviously apparently
              perhaps luckily sadly ironically hopefully presumably
              undoubtedly evidently usually generally typically normally""".split():
    ADV_MOBILITY[_w] = {"front", "mid"}
for _w in "sometimes occasionally".split():
    ADV_MOBILITY[_w] = {"front", "mid", "end"}

FRONTABLE_MARKS = {"because", "although", "though", "even though", "if", "unless", "when",
                   "whenever", "while", "before", "after", "since", "until", "till",
                   "as soon as", "once", "whereas", "even if", "as long as", "provided that",
                   "given that", "in order to", "so as to"}
COMMA_MARKS = {"although", "though", "even though", "whereas"}
CAUSAL_MARKS = {"because"}
CONCESSIVE_MARKS = {"although", "though", "even though"}
SAY_VERBS = {"say", "state", "report", "claim"}
PARTITIVE_NOUNS = set("""
rest part most some number lot lots kind type sort cup piece majority half end top bottom
side middle front back city state university state edge amount bit couple pair group
series set range variety total percent percentage
""".split())

import fs from 'node:fs/promises';
import {Workbook, SpreadsheetFile} from '@oai/artifact-tool';
const {manifest,records}=JSON.parse(await fs.readFile('data/verbs-workbook.json','utf8'));
const out='outputs/verbs-10000';
await fs.mkdir(out,{recursive:true});
const wb=Workbook.create();
const verbs=wb.worksheets.add('Verbs');
const senses=wb.worksheets.add('Senses');
const lastVerb=records.length+7;
const senseRows=records.flatMap(r=>r.senses.map(s=>[
  r.rank,r.lemma,s.id,s.synset_id,s.definition,s.frames.join('\n'),s.examples.join('\n')
]));
const lastSense=senseRows.length+7;
const rows=records.map(r=>[r.rank,r.lemma,r.zipf_frequency,...['VB','VBZ','VBD','VBN','VBG'].map(tag=>r.principal_parts[tag].join(' / ')),r.senses.length,r.morphology_status]);
verbs.getRange(`A8:J${lastVerb}`).values=rows;
senses.getRange(`A8:G${lastSense}`).values=senseRows;
verbs.getRange('A7:J7').values=[['Rank','Verb lemma','Zipf proxy','Base','3rd singular','Past','Past participle','Present participle','Senses','Morphology basis']];
senses.getRange('A7:G7').values=[['Rank','Verb lemma','Lexical sense ID','Synset ID','Definition','Source frames','Source examples']];
verbs.tables.add(`A7:J${lastVerb}`,true,'VerbLexicon');
senses.tables.add(`A7:G${lastSense}`,true,'VerbSenses');
for (const [sheet,last,cols] of [[verbs,lastVerb,'J'],[senses,lastSense,'G']]) {
  sheet.showGridLines=false;
  sheet.getRange(`A1:${cols}${last}`).format.font={name:'Arial',size:10,color:'#17212F'};
  sheet.getRange(`A7:${cols}7`).format={fill:'#203B58',font:{name:'Arial',size:10,bold:true,color:'#FFFFFF'},rowHeight:30,wrapText:true,horizontalAlignment:'center',verticalAlignment:'center'};
  sheet.freezePanes.freezeRows(7);
  sheet.freezePanes.freezeColumns(2);
  sheet.getRange(`A8:A${last}`).setNumberFormat('#,##0');
  sheet.getRange(`A8:A${last}`).format.horizontalAlignment='right';
  sheet.getRange(`A8:${cols}${last}`).format.verticalAlignment='center';
  sheet.getRange(`B8:${cols}${last}`).format.wrapText=true;
  sheet.getRange(`A1:A${last}`).format.columnWidth=9;
  sheet.getRange(`B1:B${last}`).format.columnWidth=28;
}
verbs.getRange(`C1:C${lastVerb}`).format.columnWidth=12;
verbs.getRange(`D1:H${lastVerb}`).format.columnWidth=26;
verbs.getRange(`I1:I${lastVerb}`).format.columnWidth=9;
verbs.getRange(`J1:J${lastVerb}`).format.columnWidth=34;
verbs.getRange(`A8:J${lastVerb}`).format.rowHeight=42;
verbs.getRange(`C8:C${lastVerb}`).setNumberFormat('0.00');
verbs.getRange(`I8:I${lastVerb}`).setNumberFormat('0');
verbs.getRange(`J8:J${lastVerb}`).conditionalFormats.add('containsText',{text:'unverified',format:{fill:'#FFF1C9',font:{color:'#744D00'}}});
senses.getRange(`C1:C${lastSense}`).format.columnWidth=43;
senses.getRange(`D1:D${lastSense}`).format.columnWidth=26;
senses.getRange(`E1:E${lastSense}`).format.columnWidth=80;
senses.getRange(`F1:F${lastSense}`).format.columnWidth=70;
senses.getRange(`G1:G${lastSense}`).format.columnWidth=76;
let runStart=8, lastHeight=null;
for (let i=0;i<senseRows.length;i++) {
  const row=senseRows[i];
  const lines=Math.max(1,Math.ceil(row[1].length/28),Math.ceil(row[2].length/43),Math.ceil(row[4].length/80),row[5].split('\n').length,Math.ceil(row[6].length/76));
  const height=Math.max(26,lines*14+10);
  if (lastHeight!==null && height!==lastHeight) {
    senses.getRange(`A${runStart}:G${i+7}`).format.rowHeight=lastHeight;
    runStart=i+8;
  }
  lastHeight=height;
}
senses.getRange(`A${runStart}:G${lastSense}`).format.rowHeight=lastHeight;
senses.getRange(`C8:G${lastSense}`).format.verticalAlignment='top';
verbs.getRange('B2').values=[['Verb principal parts']];
senses.getRange('B2').values=[['Word senses and frames']];
for (const sheet of [verbs,senses]) sheet.getRange('B2').format.font={name:'Arial',size:14,bold:true};
verbs.getRange('B3').values=[['Frequency proxy; see notes.']];
verbs.getRange('D3').values=[['Not verb-specific counts.']];
senses.getRange('B3').values=[['OEWN 2025 senses and frames.']];
senses.getRange('D3').values=[['No first-sense guessing.']];
verbs.getRange('A4').values=[['Entries']];
verbs.getRange('B4').formulas=[[`=COUNTA(B8:B${lastVerb})`]];
verbs.getRange('D4').values=[['Senses']];
verbs.getRange('E4').formulas=[[`=COUNTA(Senses!C8:C${lastSense})`]];
verbs.getRange('G4').values=[['Unverified paradigms']];
verbs.getRange('H4').formulas=[[`=COUNTIFS(J8:J${lastVerb},"regular_rule_unverified")+COUNTIFS(J8:J${lastVerb},"ambiguous_head_rule_unverified")`]];
verbs.getRange('A3:J3').format.font={name:'Arial',size:10,italic:true,color:'#536175'};
senses.getRange('A3:G3').format.font={name:'Arial',size:10,italic:true,color:'#536175'};
verbs.getRange('L2:M13').values=[
 ['Sources and interpretation',null],
 ['Senses and frames','Open English WordNet 2025. https://en-word.net/'],
 ['Frequency proxy','Robyn Speer, wordfreq 3.1.1. https://github.com/rspeer/wordfreq'],
 ['Inflection dictionary','Brad Jascob, LemmInflect 0.2.3; NIH SPECIALIST. https://github.com/bjascob/LemmInflect'],
 ['AGID dictionary','Kevin Atkinson / Brad Jascob, pyInflect 0.5.1. https://github.com/bjascob/pyInflect'],
 ['Supplemental variants','Wiktionary contributors: lie, hang, burn, input, can and will. https://en.wiktionary.org/'],
 ['Dataset licenses','Combined frequency table: CC BY-SA 4.0. Original OEWN senses: CC BY 4.0.'],
 ['Frequency attribution','SUBTLEX (Brysbaert et al.; freely available), Wikipedia, Leeds, ParaCrawl, OPUS OpenSubtitles, Google Books Ngrams.'],
 ['Dictionary basis','Dictionary parts are sourced. Head/compound rules are composed, not independently attested.'],
 ['Amber morphology','Unverified paradigms are not used for automatic rewriting. Review before opting in.'],
 ['Ranking universe',`${manifest.eligible_entries} eligible OEWN verb lemmas, including phrasal verbs. Alphabetical tie-break.`],
 ['Sense interpretation','Principal-part variants are lemma-wide; some require sense-specific selection (for example lie).']
];
verbs.getRange('L2:L13').format.columnWidth=28;
verbs.getRange('M2:M13').format.columnWidth=135;
verbs.getRange('L2:M13').format.font={name:'Arial',size:10,color:'#536175'};
verbs.getRange('L2:M13').format.wrapText=false;
for (const sheet of [verbs,senses]) { sheet.getRange('A2:J2').format.rowHeight=30; sheet.getRange('A3:J4').format.rowHeight=24; }
verbs.getRange('L2').format.font={name:'Arial',size:10,bold:true,color:'#203B58'};
for(const cell of ['B4','E4','H4']) verbs.getRange(cell).setNumberFormat('#,##0');
wb.recalculate();
console.log((await wb.inspect({kind:'table',range:'Verbs!A4:J10',tableMaxRows:7,tableMaxCols:10,maxChars:1800})).ndjson);
console.log((await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!',options:{useRegex:true,maxResults:20},maxChars:1000})).ndjson);
for (const [name,range] of [['Verbs','A1:J12'],['Senses','A1:F10']]) {
  const preview=await wb.render({sheetName:name,range,scale:1,format:'png'});
  await fs.writeFile(`${out}/${name.toLowerCase()}-preview.png`,new Uint8Array(await preview.arrayBuffer()));
}
await (await SpreadsheetFile.exportXlsx(wb)).save(`${out}/verbs-10000.xlsx`);
console.log(JSON.stringify({exported:`${out}/verbs-10000.xlsx`,verbs:rows.length,senses:senseRows.length}));

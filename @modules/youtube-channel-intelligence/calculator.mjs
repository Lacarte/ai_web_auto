import { Workbook, SpreadsheetFile } from '@oai/artifact-tool';
import fs from 'node:fs';
import path from 'node:path';
const dest=process.argv[2];
const data=JSON.parse(fs.readFileSync(path.join(dest,'channel-analytics.json'),'utf8'));
const wb=Workbook.create(),s=wb.worksheets.add('Runway');
s.showGridLines=false;
const r=a=>s.getRange(a);
const put=(a,vals)=>r(a).values=[vals],formula=(a,vals)=>r(a).formulas=[vals];
function bar(a,title,fill='#16334A'){
 r(a).merge(); put(a.split(':')[0],[title]);r(a).format={fill,font:{bold:true,color:'#FFFFFF',size:12},rowHeight:26};
}
function labels(a,vals){put(a,vals);r(a).format={fill:'#13756F',font:{bold:true,color:'#FFFFFF'},rowHeight:24};}
r('A1:K40').format.columnWidth=16;r('A1:A40').format.columnWidth=23;r('A1:K40').format.rowHeight=21;
bar('A1:K1',data.name+'    /    Partner Program runway     •     '+data.as_of);
labels('A3:K3',['Public subs','Earn hours','Uploads 90d','Early subs','Early hours','Early videos','Ad subs','Ad hours','Subs short','Hours short','Uploads short']);
put('A4:H4',[data.subs,data.earn?.hours??null,data.earn?.uploads??null,500,3000,3,1000,4000]);
formula('I4:K4',['=IF(ISNUMBER(A4),MAX(0,G4-A4),"n.a.")','=IF(ISNUMBER(B4),MAX(0,H4-B4),"n.a.")','=IF(ISNUMBER(C4),MAX(0,F4-C4),"n.a.")']);
bar('A6:K6','01    /    Editable assumptions in blue     •     One public upload every seven days starting on day 10');
labels('A7:G7',['Case','30-day views','Minutes/view','Sub rate','Loss / 30d','RPM USD','Cap / video']);
s.getRange('A8:G10').values=data.cases.map(row=>[...row,10]);
r('D8:D10').setNumberFormat('0.00%');
for(const a of ['A4:H4','B8:G10']){r(a).format.fill='#E5F3FC';r(a).format.font.color='#125998';}
bar('A12:K12','02    /    Stress tests     •     New long-form uploads only     •     No legacy watch hours carried into these rows');
labels('A13:K13',['Case','Day','Uploads','30d equivalents','Views','Hours','End subs','Subs short','Cash cap $','Ad ceiling $','Views needed*']);
let n=14;
for(let j=8;j<=10;j++){
 for(const d of [30,60,90,180,365]){
  const i=n++;put('B'+i,[d]);formula('A'+i,['=A'+j]);
  formula('C'+i+':K'+i,['=INT((B'+i+'-3)/7)','=SUM(Exposure!B'+(2+[30,60,90,180,365].indexOf(d))+':AZ'+(2+[30,60,90,180,365].indexOf(d))+')/30','=ROUND(D'+i+'*$B$'+j+',0)','=E'+i+'*$C$'+j+'/60','=IF(ISNUMBER($A$4),MAX(0,ROUND($A$4+E'+i+'*$D$'+j+'-B'+i+'*$E$'+j+'/30,0)),"n.a.")','=IF(ISNUMBER(G'+i+'),MAX(0,$G$4-G'+i+'),"n.a.")','=C'+i+'*$G$'+j,'=E'+i+'*$F$'+j+'/1000','=IF(AND(ISNUMBER($A$4),$D$'+j+'>0,$C$'+j+'>0),ROUNDUP(MAX($H$4*60/$C$'+j+',($G$4-$A$4+B'+i+'*$E$'+j+'/30)/$D$'+j+'),0),"n.a.")']);
  if(i%2===0)r('A'+i+':K'+i).format.fill='#EDF6F3';
 }
}
r('D14:D28').setNumberFormat('0.00');r('F14:F28').setNumberFormat('#,##0.0');r('J14:J28').setNumberFormat('$#,##0.00');
bar('A30:K30','03    /    Interpretation     •     Thresholds do not guarantee approval');
['* Views needed from new releases to replace all ad hours and reach the ad subscriber threshold, including modeled losses.',
'Ad ceiling assumes every modeled view occurs after approval at the illustrative RPM. Budget zero until approved. Cash excludes labor.',
'30d equivalents sum each release’s first 30 days of exposure. The model gives no credit for views after day 30.',
'The early route also needs its subscriber and watch thresholds. Current gaps above use ad subs, ad hours and early uploads respectively.',
'Source   '+data.source,'Studio   '+(data.earn?.url??'No verified Earn figures')+'   '+(data.earn?.date??''),
'Policy   https://support.google.com/youtube/answer/13429240?hl=en   •   https://support.google.com/youtube/answer/72851?hl=en'].forEach((txt,k)=>{r('A'+(31+k)+':K'+(31+k)).merge();put('A'+(31+k),[txt]);});
const e=wb.worksheets.add('Exposure');e.showGridLines=false;
e.getRange('A1:AZ1').values=[['Day / release',...Array.from({length:51},(_,i)=>10+7*i)]];
e.getRange('A1:AZ1').format={fill:'#16334A',font:{color:'#FFFFFF',bold:true}};
e.getRange('A2:A6').values=[30,60,90,180,365].map(d=>[d]);
for(let j=2;j<=6;j++){
 e.getRange('B'+j+':AZ'+j).formulas=[Array.from({length:51},(_,i)=>'=MIN(30,MAX(0,$A'+j+'-'+(i<25?'':'A')+String.fromCharCode(65+(i+1)%26)+'$1+1))')];
}
e.getRange('A1:A6').format.columnWidth=20;
const x=await SpreadsheetFile.exportXlsx(wb);await x.save(path.join(dest,'monetization-calculator.xlsx'));

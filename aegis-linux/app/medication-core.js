(function (root) {
 'use strict';
 const sources = typeof module === 'object' && module.exports
  ? require('./medication-sources.js') : root.AegisSources;
 function number(value, label, zero=false) {
  const s=String(value ?? '').trim();
  if(!/^(?:\d+(?:[.,]\d+)?|[.,]\d+)$/.test(s)) throw Error('Informe '+label+' com número válido, sem separador de milhar.');
  const n=Number(s.replace(',','.'));
  if(!Number.isFinite(n)||(zero?n<0:n<=0)) throw Error(label+' deve ser '+(zero?'zero ou maior.':'maior que zero.'));
  return n;
 }
 function calculate(p) {
  const frequency=number(p.frequency,'tomadas em 24 horas');
  if(!Number.isInteger(frequency)||frequency>24) throw Error('Informe de 1 a 24 tomadas inteiras em 24 horas.');
  const dose=number(p.dose,'dose prescrita');
  const units=['mg-dose','mg-day','mg-kg-dose','mg-kg-day'];
  if(!units.includes(p.unit)) throw Error('Unidade de dose inválida.');
  const weight=p.unit.startsWith('mg-kg-')?number(p.weight,'peso em kg'):null;
  const mg=dose*(weight??1)/(p.unit.endsWith('-day')?frequency:1);
  const daily=mg*frequency;
  if(!Number.isFinite(daily)||daily<=0) throw Error('Resultado fora do intervalo numérico.');
  let concentration=null,ml=null;
  if(String(p.strength??'').trim()||String(p.volume??'').trim()) {
   concentration=number(p.strength,'quantidade do rótulo em mg')/number(p.volume,'volume do rótulo em mL');
   ml=mg/concentration;
   if(!Number.isFinite(concentration)||concentration<=0||!Number.isFinite(ml)||ml<=0) throw Error('Concentração ou volume fora do intervalo numérico.');
  }
  return {mg,daily,ml,concentration,frequency,weight};
 }
 function reference(id, ageMonths, weight, choice, frequency, special) {
  if(typeof id!=='string'||!Object.prototype.hasOwnProperty.call(sources,id)) throw Error('Escolha um medicamento cadastrado.');
  if(special) throw Error('Condições especiais: esta referência não fornece ajuste individualizado. Solicite revisão clínica da prescrição.');
  const age=number(ageMonths,'idade em meses',true), w=number(weight,'peso em kg');
  if(age>1440) throw Error('Confira a idade informada.');
  let dose,unit,freq,maxDose,maxDay;
  if(id!=='cetirizine') freq=number(frequency,'tomadas em 24 horas');
  if(id==='paracetamol') {
   if(age<1) throw Error('Neonatos estão fora do escopo desta versão.');
   if(age>=216&&w<50) throw Error('Adultos abaixo de 50 kg exigem prescrição individualizada fora desta referência.');
   dose=age>=216?1000:15; unit=age>=216?'mg-dose':'mg-kg-dose';
   maxDose=1000; maxDay=age>=216?4000:Math.min(60*w,4000);
   if(![3,4].includes(freq)) throw Error('A referência permite 3 ou 4 tomadas em 24 horas.');
  } else if(id==='ibuprofen') {
   if(age<=3) throw Error('Esta referência abrange somente crianças acima de 3 meses.');
   const older=age>=144;
   dose=number(choice,'dose selecionada'); unit=older?'mg-dose':'mg-kg-dose';
   if(!(older?[200,400]:[5,10]).includes(dose)) throw Error('Selecione uma das doses cadastradas para a idade.');
   maxDose=400; maxDay=older?1200:Math.min(30*w,1200);
   if(![3,4].includes(freq)) throw Error('A referência permite 3 ou 4 tomadas em 24 horas.');
  } else if(id==='cetirizine') {
   if(age<24) throw Error('Cetirizina: menores de 2 anos estão fora deste módulo.');
   dose=age<72?2.5:age<144?5:10;unit='mg-dose';freq=age<144?2:1;
   maxDose=dose;maxDay=dose*freq;
  } else throw Error('Referência sem regra de cálculo.');
  const result=calculate({dose,unit,weight:w,frequency:freq});
  if(result.mg>maxDose+1e-9||result.daily>maxDay+1e-9) throw Error('Esquema excede o limite desta referência ('+maxDose+' mg/dose; '+maxDay+' mg/24 h). Revise dose/frequência. Nenhuma dose foi reduzida automaticamente.');
  return {dose,unit,frequency:freq,maxDose,maxDay,source:sources[id]};
 }
 function format(value) {
  if (!Number.isFinite(value) || (value > 0 && value < 0.000001)) {
   throw Error('Resultado fora da precisão de exibição. Confira valores e unidades.');
  }
  return value.toLocaleString('pt-BR', {maximumFractionDigits: 6});
 }
 const api={sources,number,calculate,reference,format};
 if(typeof module==='object'&&module.exports) module.exports=api;
 else root.AegisMedication=api;
})(globalThis);

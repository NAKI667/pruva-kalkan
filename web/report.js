// One-page A4 export. Embedded TrueType subsets keep Turkish text searchable offline.
window.casePDF = function casePDF(data) {
  const faces = window.reportFaces, tr = data.lang === 'tr';
  const pick = (a,b) => tr ? a : b;
  const ink='0.065 0.09 0.17', muted='0.29 0.34 0.43', violet='0.427 0.157 0.851';
  const hex = n => n.toString(16).padStart(4,'0');
  const objects = [null], commands = [];
  function add(s){ objects.push(s);return objects.length-1; }
  const stream=(body,info='') => '<< /Length '+body.length+' '+info+' >>\nstream\n'+body+'\nendstream';
  const refs=faces.map(face=>{
    const bytes=atob(face.data);
    const file=add(stream(bytes,'/Length1 '+bytes.length));
    const descriptor=add(`<< /Type /FontDescriptor /FontName /${face.name} /Flags 32 /FontBBox [-220 -330 1300 1200] /ItalicAngle 0 /Ascent 1025 /Descent -275 /CapHeight 698 /StemV 90 /FontFile2 ${file} 0 R >>`);
    const widths=[], codes=[];
    for(const [ch,[gid,w]] of Object.entries(face.glyphs)){
      widths.push(gid+' ['+w+']'); codes.push('<'+hex(gid)+'> <'+hex(ch.charCodeAt(0))+'>');
    }
    const cid=add(`<< /Type /Font /Subtype /CIDFontType2 /BaseFont /${face.name} /CIDSystemInfo << /Registry (Adobe) /Ordering (Identity) /Supplement 0 >> /FontDescriptor ${descriptor} 0 R /CIDToGIDMap /Identity /W [${widths.join(' ')}] >>`);
    let cmap='/CIDInit /ProcSet findresource begin 12 dict begin begincmap\n/CIDSystemInfo << /Registry (Adobe) /Ordering (UCS) /Supplement 0 >> def\n/CMapName /Pruva def /CMapType 2 def\n1 begincodespacerange\n<0000> <FFFF>\nendcodespacerange\n';
    while(codes.length){let group=codes.splice(0,80);cmap+=group.length+' beginbfchar\n'+group.join('\n')+'\nendbfchar\n'}
    const map=add(stream(cmap+'endcmap CMapName currentdict /CMap defineresource pop end end'));
    return add(`<< /Type /Font /Subtype /Type0 /BaseFont /${face.name} /Encoding /Identity-H /DescendantFonts [${cid} 0 R] /ToUnicode ${map} 0 R >>`);
  });
  const rect=(x,y,w,h,color)=>commands.push(`${color} rg ${x} ${842-y-h} ${w} ${h} re f`);
  const glyph=(ch,b)=>faces[b].glyphs[ch]||faces[b].glyphs['?'];
  const width=(s,pt,b)=>Array.from(s).reduce((n,c)=>n+glyph(c,b)[1]*pt/1000,0);
  function text(s,x,y,pt,b=0,color=ink,max=515){
    const lines=[];let line='';
    for(const word of s.split(' ')){
      const test=line?line+' '+word:word;
      if(line && width(test,pt,b)>max){lines.push(line);line=word}else line=test;
    }
    lines.push(line);
    for(const l of lines){
      commands.push(`BT /F${b} ${pt} Tf ${color} rg ${x} ${842-y} Td <${Array.from(l,c=>hex(glyph(c,b)[0])).join('')}> Tj ET`);
      y+=pt*1.25;
    }
    return y;
  }
  rect(0,0,595,7,violet);
  rect(0,7,595,137,ink);
  text('PRUVAKALKAN     /     '+pick('OLAY RAPORU','INCIDENT REPORT'),40,40,11,1,'0.81 0.74 1');
  text(data.id,454,40,11,1,'1 1 1');
  text(data.vessel,40,84,29,1,'1 1 1');
  text(data.location+'   ·   '+pick('14 Aralık 2026','14 December 2026'),40,116,11,0,'0.89 0.9 0.97');
  text(data.risk,40,174,15,1,violet);
  text(data.mode,330,174,10,1,muted,220);
  text(data.reason,40,198,11,0,ink,515);
  const line=y=>rect(40,y,515,.7,'0.82 0.84 0.9');
  text(pick('01    Olay akışı','01    Timeline')+'   /   UTC',40,248,15,1,violet);
  let y=262;
  for(const [time,system,risk,description] of data.events){
    line(y);text(time,40,y+17,10,1);text(system,105,y+17,10,1);
    text(risk,105,y+30,8.5,0,muted);text(description,185,y+17,10,0,ink,368);
    y+=43;
  }
  y+=26;
  text(pick('02    Müdahale kararları','02    Response decisions'),40,y,15,1,violet);y+=14;
  data.reports.forEach(([role,title,detail],i)=>{
    line(y);text('0'+(i+1),40,y+19,10,1,violet);
    text(role,65,y+19,10.5,1,muted,107);text(title,183,y+19,11,1,ink,370);
    const bottom=text(detail,183,y+34,10,0,muted,370);
    y=Math.max(y+59,bottom+7);
  });
  line(758);text(pick('Eğitim simülasyonu. Seyir kararları kaptana aittir.','Training simulation. Navigation decisions remain with the captain.'),40,777,10,1);
  text(pick('İç inceleme adımları yasal bildirim veya süre belirlemez.','Internal reviews do not establish legal notice requirements or deadlines.'),40,793,9.5,0,muted);
  text('NAKI    /    1',502,809,9,1,violet);
  const content=add(stream(commands.join('\n')));
  const page=objects.length;
  add(`<< /Type /Page /Parent ${page+1} 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F0 ${refs[0]} 0 R /F1 ${refs[1]} 0 R >> >> /Contents ${content} 0 R >>`);
  add(`<< /Type /Pages /Kids [${page} 0 R] /Count 1 >>`);
  const catalog=add(`<< /Type /Catalog /Pages ${page+1} 0 R /Lang (${tr?'tr-TR':'en-US'}) >>`);
  let pdf='%PDF-1.5\n%\xf0\xf1\xf2\xf3\n',entries='0000000000 65535 f \n';
  for(let i=1;i<objects.length;i++){
    entries+=String(pdf.length).padStart(10,'0')+' 00000 n \n';
    pdf+=i+' 0 obj\n'+objects[i]+'\nendobj\n';
  }
  const offset=pdf.length;
  pdf+='xref\n0 '+objects.length+'\n'+entries+'trailer\n<< /Size '+objects.length+' /Root '+catalog+' 0 R >>\nstartxref\n'+offset+'\n%%EOF\n';
  return new Blob([Uint8Array.from(pdf,c=>c.charCodeAt(0))],{type:'application/pdf'});
};

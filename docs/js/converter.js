(() => {
"use strict";
const $ = id => document.getElementById(id);
let output = null;
let pdfBlob = null;
let pdfObjectUrl = null;
const escapeLatex = value => String(value).replace(/\\/g,"\\textbackslash{}").replace(/([&%$#_{}])/g,"\\$1").replace(/~/g,"\\textasciitilde{}").replace(/\^/g,"\\textasciicircum{}");
const strip = s => (s || "").replace(/\s+/g," ").trim();
// Switch fonts only for Tamil Unicode runs. Keep Latin text in the main font.
function mixedText(value){
 return String(value).split(/([\u0B80-\u0BFF]+)/u).map(part=>{
  if(!part)return "";
  return /^[\u0B80-\u0BFF]+$/u.test(part)?"\\texttamil{"+escapeLatex(part)+"}":escapeLatex(part);
 }).join("");
}
function latexInline(node) {
 if(node.nodeType===Node.TEXT_NODE)return mixedText(node.nodeValue);
 if(node.nodeType!==Node.ELEMENT_NODE)return "";
 const tag=node.tagName.toLowerCase();
 if(tag==="img")return "";
 let inner=[...node.childNodes].map(latexInline).join("");
 if(tag==="strong"||tag==="b")return "\\textbf{"+inner+"}";
 if(tag==="em"||tag==="i")return "\\textit{"+inner+"}";
 if(tag==="u")return "\\underline{"+inner+"}";
 if(tag==="sup")return "\\textsuperscript{"+inner+"}";
 if(tag==="sub")return "\\textsubscript{"+inner+"}";
 if(tag==="br")return "\\\\";
 return inner;
}
function makePreamble(template){
 const common=["\\usepackage{fontspec}","\\usepackage{polyglossia}","\\setdefaultlanguage{english}","\\setotherlanguage{tamil}","\\setmainfont{TeX Gyre Termes}","\\newfontfamily\\tamilfont[Script=Tamil]{Noto Serif Tamil}","\\usepackage{graphicx}"];
 if(template==="llncs")return ["% !TeX program = xelatex","\\documentclass[runningheads]{llncs}",...common,"\\usepackage{booktabs}","\\usepackage{url}","\\providecommand{\\keywords}[1]{\\par\\smallskip\\noindent\\textbf{Keywords: }#1}","\\begin{document}",""].join("\n");
 return ["% !TeX program = xelatex","\\documentclass[12pt]{article}",...common,"\\usepackage{geometry,longtable,array}","\\geometry{margin=1in}","\\providecommand{\\keywords}[1]{\\par\\noindent\\textbf{Keywords: }#1}","\\begin{document}",""].join("\n");
}
function headingLevel(tag,raw){
 const numbered=strip(raw).match(/^(\d+(?:\.\d+){0,2})[.)]?\s+/);
 if(numbered){
  const depth=numbered[1].split(".").length;
  return depth===1?"section":depth===2?"subsection":"subsubsection";
 }
 return tag==="h1"?"section":tag==="h2"?"subsection":"subsubsection";
}
function isDecoration(text){return /^[*•_=·\s-]{3,}$/u.test(strip(text));}
function proofHtml(root,blind){
 const clone=root.cloneNode(true);
 if(blind){
  let reachedAbstract=false;
  [...clone.children].forEach(node=>{
   if(reachedAbstract)return;
   const t=strip(node.textContent);
   if(/^(abstract|ஆய்வுச்சுருக்கம்|சுருக்கம்)\s*:?\s*$/i.test(t))reachedAbstract=true;
   else node.remove();
  });
 }
 return clone.innerHTML;
}
function collectBlocks(root,assets,options={}){
 const out=[];let abstractOpen=false,awaitingKeywords=false;
 const isAbstract=t=>/^(abstract|ஆய்வுச்சுருக்கம்|சுருக்கம்)\s*:?\s*$/i.test(strip(t));
 const isKeywords=t=>/^(keywords?|திறவுச் சொற்கள்|முக்கியச் சொற்கள்)\s*:?\s*$/i.test(strip(t));
 const closeAbstract=()=>{if(abstractOpen){out.push("\\end{abstract}\n");abstractOpen=false;}};
 function walk(el){
  for(const n of el.children){
   const tag=n.tagName.toLowerCase();
   if(tag==="p"||/^h[1-6]$/.test(tag)){
    const raw=strip(n.textContent);
    if(isDecoration(raw))continue;
    const imgs=[...n.querySelectorAll("img")];
    const text=[...n.childNodes].map(latexInline).join("").trim();
    if(options.blind&&options.dropFrontMatter&& !options.frontMatterEnded){
      if(isAbstract(raw)){options.frontMatterEnded=true;out.push("\\begin{abstract}\n");abstractOpen=true;continue;}
      if(/^(introduction|முன்னுரை)\s*:?\s*$/i.test(raw)){options.frontMatterEnded=true;}
      else {continue;}
    }
    if(isAbstract(raw)){closeAbstract();out.push("\\begin{abstract}\n");abstractOpen=true;continue;}
    if(isKeywords(raw)||/^(keywords?|திறவுச் சொற்கள்|முக்கியச் சொற்கள்)(?:\s*\([^)]*\))?\s*:?$/i.test(raw)){closeAbstract();awaitingKeywords=true;continue;}
    if(awaitingKeywords&&text){out.push("\\keywords{"+text+"}\n\n");awaitingKeywords=false;continue;}
    if(/^h[1-6]$/.test(tag)&&text){closeAbstract();const level=headingLevel(tag,raw);const command=level==="section"?"\\section":level==="subsection"?"\\subsection":"\\subsubsection";out.push(command+"{"+text+"}\\n");}
    else if(text){out.push(text+"\n\n");}
    imgs.forEach(img=>{
     const data=img.getAttribute("src")||"";
     const m=data.match(/^data:image\/([a-zA-Z0-9.+-]+);base64,(.+)$/);
     if(m){const ext=m[1].toLowerCase().replace("jpeg","jpg");const safe=["png","jpg","gif","bmp","tiff"].includes(ext)?ext:"png";const name="image_"+String(assets.length+1).padStart(2,"0")+"."+safe;assets.push({name,base64:m[2]});out.push("\\begin{figure}[htbp]\n\\centering\n\\includegraphics[width=0.85\\linewidth]{images/"+name+"}\n\\end{figure}\n");}
    });
   }else if(tag==="ul"||tag==="ol"){
    closeAbstract();const env=tag==="ol"?"enumerate":"itemize";out.push("\\begin{"+env+"}\n");
    [...n.children].filter(x=>x.tagName.toLowerCase()==="li").forEach(li=>out.push("\\item "+[...li.childNodes].map(latexInline).join("")+"\n"));
    out.push("\\end{"+env+"}\n");
   }else if(tag==="table"){
    closeAbstract();const rows=[...n.querySelectorAll("tr")];const count=Math.max(1,...rows.map(r=>r.querySelectorAll("th,td").length));
    out.push("\\begin{table}[htbp]\n\\centering\n\\begin{tabular}{"+Array(count).fill("l").join("")+"}\n\\hline\n");
    rows.forEach((row,i)=>{const cells=[...row.querySelectorAll("th,td")].map(c=>[...c.childNodes].map(latexInline).join(""));out.push(cells.join(" & ")+" \\\\\n");if(i===0)out.push("\\hline\n");});
    out.push("\\hline\n\\end{tabular}\n\\end{table}\n");
   }else if(tag==="div"||tag==="section"||tag==="blockquote")walk(n);
   else{const text=strip(n.textContent);if(text)out.push(mixedText(text)+"\n\n");}
  }
 }
 walk(root);closeAbstract();return out.join("");
}
function findReferences(root){
 const all=[...root.querySelectorAll("p,h1,h2,h3,h4,h5,h6,li")];let active=false;const refs=[];
 for(const el of all){const t=strip(el.textContent);if(/^(references|bibliography|works cited|மேற்கோள் நூல்கள்|நூற்பட்டியல்|துணைநின்றவை)\s*:?$/i.test(t)){active=true;el.remove();continue;}
  if(active&&t){const m=t.match(/^\s*(\d+)[.)]\s*(.+)$/s);if(m){refs.push({key:"ref"+m[1],text:m[2]});el.remove();}else if(el.tagName.toLowerCase()==="li"){refs.push({key:"ref"+(refs.length+1),text:t});const parent=el.parentElement;el.remove();if(parent&&!parent.querySelector("li"))parent.remove();}}}
 return refs;
}
function citationTransform(source,refs,style){
 if(!refs.length||style!=="numeric")return source;
 const keys=new Set(refs.map(x=>x.key));
 return source.replace(/\[(\d+(?:\s*[,;]\s*\d+)*)\]/g,(whole,nums)=>{const ks=nums.split(/\s*[,;]\s*/).map(n=>"ref"+n);return ks.every(k=>keys.has(k))?"\\cite{"+ks.join(",")+"}":whole;});
}
function wrapTamil(value){return /[\u0B80-\u0BFF]/.test(value)?"\\texttamil{"+value+"}":value;}
function makeBib(refs){
 return refs.map(r=>{const yr=(r.text.match(/\b(?:18|19|20)\d{2}[a-z]?\b/)||[])[0];return "@misc{"+r.key+",\n  title = {"+r.text.replace(/[{}]/g,"")+"}"+(yr?",\n  year = {"+yr+"}":"")+"\n}";}).join("\n\n")+(refs.length?"\n":"");
}
async function convert(){
 const file=$("docxFile").files[0];if(!file)return;
 if(!window.mammoth||!window.JSZip){setStatus("தேவையான JavaScript நூலகங்கள் ஏற்றப்படவில்லை. இணைய இணைப்பைச் சரிபார்த்து மீண்டும் முயற்சிக்கவும்.","err");return;}
 setStatus("Word ஆவணம் வாசிக்கப்படுகிறது…");
 try{
  const array=await file.arrayBuffer();
  const result=await mammoth.convertToHtml({arrayBuffer:array},{convertImage:mammoth.images.inline(img=>img.read("base64").then(data=>"data:"+img.contentType+";base64,"+data))});
  const parsed=new DOMParser().parseFromString(result.value,"text/html");const refs=findReferences(parsed.body);let title=strip($("title").value);if(!title){const h=parsed.body.querySelector("h1,h2,h3");title=h?strip(h.textContent):"Research Paper";}const firstHeading=parsed.body.querySelector("h1,h2,h3");if(firstHeading&&strip(firstHeading.textContent)===title)firstHeading.remove();const assets=[];const blockOptions={blind:$("blind").checked,dropFrontMatter:$("blind").checked,frontMatterEnded:false};let body=collectBlocks(parsed.body,assets,blockOptions);body=citationTransform(body,refs,$("citation").value);
  const blind=$("blind").checked;const author=blind?"":strip($("author").value);const affiliation=blind?"":strip($("affiliation")?.value||"");
  let metadata="\\title{"+mixedText(title)+"}\n";if(author)metadata+="\\author{"+mixedText(author)+"}\n";if(affiliation&&$("template").value==="llncs")metadata+="\\institute{"+mixedText(affiliation)+"}\n";metadata+="\\date{}\n\\maketitle\n\n";
  const bibliography=refs.length?"\n\\begin{thebibliography}{99}\n"+refs.map(r=>"\\bibitem{"+r.key+"}"+mixedText(r.text)+"\n").join("")+"\\end{thebibliography}\n":"";
  const source=makePreamble($("template").value)+metadata+body+bibliography+"\n\\end{document}\n";const bib=makeBib(refs);
  output={source,bib,assets,previewHtml:proofHtml(parsed.body,blind),filename:file.name.replace(/\.docx$/i,"")};
  $("preview").textContent=source;$("summary").textContent="படங்கள்: "+assets.length+" · அடையாளம் காணப்பட்ட எண் மேற்கோள்கள்: "+refs.length+" · "+(blind?"Double-blind mode":"Author details included");
  $("result").hidden=false;$("bibDownload").hidden=!bib;
  const warns=["இது ஆரம்பகட்ட மாற்றி; Word layout முழுமையாகப் பாதுகாக்கப்படாது.","படங்கள் paragraph வரிசையில் figure ஆக சேர்க்கப்படும்; துல்லியமான Word anchoring / captions கைமுறையாகச் சரிபார்க்கப்பட வேண்டும்.","APA / MLA / Harvard தேர்வுகள் தற்போது citation syntax-ஐ முழுமையாக மாற்றுவதில்லை; references மற்றும் in-text citations-ஐச் சரிபார்க்கவும்.","Springer CCIS வெளியீட்டிற்கு அதிகாரப்பூர்வ llncs.cls மற்றும் Springer author-kit கோப்புகள் தேவை."];
  $("warnings").replaceChildren(...warns.map(w=>{const p=document.createElement("p");p.className="note";p.textContent=w;return p;}));
  setStatus("மாற்றம் முடிந்தது. வெளியீட்டைப் பரிசோதித்து பதிவிறக்கவும்.","ok");
 }catch(err){console.error(err);setStatus("மாற்றும்போது பிழை ஏற்பட்டது: "+(err&&err.message?err.message:"Unknown error"),"err");}
}
function setStatus(msg,type=""){const el=$("status");el.textContent=msg;el.className=type;}
function download(blob,name){const url=URL.createObjectURL(blob);const a=document.createElement("a");a.href=url;a.download=name;document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1500);}
$("docxFile").addEventListener("change",()=>{$("convert").disabled=!$("docxFile").files.length;setStatus($("docxFile").files.length?"கோப்பு தேர்ந்தெடுக்கப்பட்டது: "+$("docxFile").files[0].name:"DOCX கோப்பைத் தேர்ந்தெடுக்கவும்.");});
$("convert").addEventListener("click",convert);
$("reset").addEventListener("click",()=>{$("docxFile").value="";$("convert").disabled=true;$("result").hidden=true;output=null;pdfBlob=null;if(pdfObjectUrl)URL.revokeObjectURL(pdfObjectUrl);pdfObjectUrl=null;$("pdfFrame").style.display="none";$("downloadPdf").disabled=true;$("pdfStatus").textContent="PDF உருவாக்கப்படவில்லை." ;setStatus("DOCX கோப்பைத் தேர்ந்தெடுக்கவும்.");});
$("texDownload").addEventListener("click",()=>{if(output)download(new Blob([output.source],{type:"text/x-tex;charset=utf-8"}),output.filename+".tex");});
$("bibDownload").addEventListener("click",()=>{if(output&&output.bib)download(new Blob([output.bib],{type:"application/x-bibtex;charset=utf-8"}),"references.bib");});
$("zipDownload").addEventListener("click",async()=>{if(!output)return;const zip=new JSZip();zip.file(output.filename+".tex",output.source);if(output.bib)zip.file("references.bib",output.bib);for(const a of output.assets)zip.file("images/"+a.name,a.base64,{base64:true});zip.file("README.txt","Compile with XeLaTeX. For Springer CCIS, add official llncs.cls and Springer author-kit files. Review all formatting and citations before submission.\n");const blob=await zip.generateAsync({type:"blob"});download(blob,output.filename+"_latex_project.zip");});

$("makePdf").addEventListener("click",async()=>{
 if(!output)return;
 if(!window.html2pdf){$("pdfStatus").textContent="PDF library ஏற்றப்படவில்லை. இணைய இணைப்பைச் சரிபார்க்கவும்.";return;}
 const btn=$("makePdf");btn.disabled=true;$("pdfStatus").textContent="PDF உருவாக்கப்படுகிறது…";
 const proof=document.createElement("div");
 proof.setAttribute("lang","ta");
 proof.style.cssText="box-sizing:border-box;font-family:'Noto Sans Tamil',Arial,sans-serif;color:#111;background:#fff;padding:0;margin:0;font-size:11pt;line-height:1.55;width:680px;max-width:680px;overflow-wrap:anywhere";
 const body=document.createElement("div");
 body.innerHTML=output.previewHtml;
 // Remove Word-generated blank paragraphs, page-break markers and hidden spacer nodes.
 body.querySelectorAll("[style],[class]").forEach(el=>{
   const st=(el.getAttribute("style")||"").toLowerCase();
   const cls=(el.getAttribute("class")||"").toLowerCase();
   if(/page-break|break-before|break-after/.test(st)||/page[-_ ]?break|last-rendered-page-break/.test(cls)){
     if(el.tagName.toLowerCase()==="br"||el.tagName.toLowerCase()==="hr")el.remove();
     else {el.removeAttribute("style");el.removeAttribute("class");}
   }else{
     el.removeAttribute("style");
     el.removeAttribute("class");
   }
 });
 body.querySelectorAll("p,div").forEach(el=>{
   const text=(el.textContent||"").replace(/[\\s\\u00a0\\u200b\\ufeff]/g,"");
   const hasMedia=el.querySelector("img,table,svg,canvas");
   if(!text&&!hasMedia)el.remove();
 });
 // Remove leading whitespace and empty nodes left by Word before the title.
 while(body.firstChild && (
   (body.firstChild.nodeType===Node.TEXT_NODE && !body.firstChild.nodeValue.trim()) ||
   (body.firstChild.nodeType===Node.ELEMENT_NODE && !body.firstChild.textContent.replace(/[\\s\\u00a0\\u200b\\ufeff]/g,"") && !body.firstChild.querySelector("img,table"))
 )) body.firstChild.remove();
 // Avoid printing the title twice when it already exists as the first Word heading.
 const requestedTitle=strip($("title").value)||output.filename;
 const firstHeading=body.querySelector("h1,h2,h3");
 if(firstHeading&&strip(firstHeading.textContent)===requestedTitle)firstHeading.remove();
 const heading=document.createElement("h1");
 heading.textContent=requestedTitle;
 heading.style.cssText="font-size:18pt;line-height:1.3;text-align:center;margin:0 0 18pt;page-break-after:avoid;break-after:avoid";
 proof.appendChild(heading);
 body.querySelectorAll("h1,h2,h3,h4").forEach(h=>{h.style.cssText+=";page-break-after:avoid;break-after:avoid";});
 body.querySelectorAll("p,li").forEach(p=>{p.style.cssText+=";orphans:3;widows:3";});
 proof.appendChild(body);
 document.body.appendChild(proof);
 try{
  const worker=html2pdf().set({
   margin:[12,15,14,15],
   filename:output.filename+"_proof.pdf",
   image:{type:"jpeg",quality:0.96},
   html2canvas:{scale:1.5,useCORS:true,backgroundColor:"#ffffff",logging:false},
   jsPDF:{unit:"mm",format:"a4",orientation:"portrait"},
   pagebreak:{mode:["css"],avoid:["figure","table"]}
  });
  pdfBlob=await worker.from(proof).toPdf().output("blob");
  if(pdfObjectUrl)URL.revokeObjectURL(pdfObjectUrl);
  pdfObjectUrl=URL.createObjectURL(pdfBlob);
  $("pdfFrame").src=pdfObjectUrl;$("pdfFrame").style.display="block";$("downloadPdf").disabled=false;
  $("pdfStatus").textContent="PDF Proof தயாராகிவிட்டது. வெற்றுப் பக்கம் மற்றும் தலைப்பு மீளுருவாக்கம் நீக்கப்பட்டிருக்க வேண்டும். இது browser-rendered proof; இறுதி XeLaTeX PDF அல்ல.";
 }catch(err){console.error(err);$("pdfStatus").textContent="PDF உருவாக்க முடியவில்லை: "+(err.message||"Unknown error");}
 finally{proof.remove();btn.disabled=false;}
});
$("downloadPdf").addEventListener("click",()=>{if(!pdfBlob)return;download(pdfBlob,output.filename+"_proof.pdf");});
})();